"""Local-only Windows development database and isolated test runner."""

import os
import secrets
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / ".runtime"
BIN = BASE / "pgsql" / "bin"
RUNTIME = BASE / "private"
DATA = RUNTIME / "data"
PORT = 55432
HOST = "127.0.0.1"
ADMIN = RUNTIME / "admin.pass"
PASS = RUNTIME / "pgpass.conf"


def pg(tool, *args, check=True):
    return subprocess.run([BIN / (tool + ".exe"), *args], check=check, cwd=HERE)


def init():
    if not DATA.exists():
        if not ADMIN.exists():
            ADMIN.write_text(secrets.token_hex(32) + "\n", encoding="ascii")
        pg(
            "initdb",
            "-D",
            DATA,
            "-U",
            "sila_admin",
            "--pwfile",
            ADMIN,
            "--auth=scram-sha-256",
            "--locale=C",
            "--encoding=UTF8",
        )
        with (DATA / "postgresql.conf").open("a", encoding="ascii") as config:
            config.write(f"\nlisten_addresses = '{HOST}'\nport = {PORT}\n")
    start()
    import psycopg
    from psycopg import sql

    if not PASS.exists():
        PASS.write_text(
            "".join(
                f"{HOST}:{PORT}:{name}:{name}:{secrets.token_hex(32)}\n"
                for name in ("sila_dev", "sila_test")
            ),
            encoding="ascii",
        )
    with psycopg.connect(
        host=HOST,
        port=PORT,
        user="sila_admin",
        dbname="postgres",
        password=ADMIN.read_text().strip(),
        autocommit=True,
    ) as db:
        for record in PASS.read_text().splitlines():
            _, _, name, role, password = record.split(":")
            if not db.execute(
                "SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)
            ).fetchone():
                db.execute(
                    sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                        sql.Identifier(role), sql.Literal(password)
                    )
                )
            if not db.execute(
                "SELECT 1 FROM pg_database WHERE datname=%s", (name,)
            ).fetchone():
                db.execute(
                    sql.SQL("CREATE DATABASE {} OWNER {}").format(
                        sql.Identifier(name), sql.Identifier(role)
                    )
                )
            db.execute(
                sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(
                    sql.Identifier(name)
                )
            )
    verify()


def start():
    if pg("pg_ctl", "status", "-D", DATA, check=False).returncode:
        pg("pg_ctl", "start", "-w", "-D", DATA, "-l", RUNTIME / "postgres.log")


def environment():
    os.environ["PGPASSFILE"] = str(PASS)
    for key, name in (("DATABASE_URL", "sila_dev"), ("TEST_DATABASE_URL", "sila_test")):
        os.environ[key] = f"postgresql+psycopg://{name}@{HOST}:{PORT}/{name}"
    os.environ.setdefault(
        "CHROMIUM_PATH", r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    )


def verify():
    import asyncio

    import httpx
    from fastapi import FastAPI
    from sqlalchemy import create_engine
    from sqlalchemy.exc import OperationalError

    environment()
    for key in ("DATABASE_URL", "TEST_DATABASE_URL"):
        engine = create_engine(os.environ[key])
        with engine.connect() as conn:
            row = conn.exec_driver_sql(
                "SELECT current_database(), current_user, current_setting('server_version')"
            ).one()
            if row[0] != row[1] or row[0] != engine.url.database:
                raise RuntimeError("Unexpected database")
            print(*row)
        other = "sila_dev" if row[0] == "sila_test" else "sila_test"
        password = next(
            x.split(":")[-1]
            for x in PASS.read_text().splitlines()
            if x.split(":")[2] == row[0]
        )
        try:
            with create_engine(
                engine.url.set(database=other, password=password)
            ).connect():
                raise RuntimeError("Unexpected cross-database access")
        except OperationalError as error:
            if error.orig.sqlstate != "42501" and "permission denied" not in str(error):
                raise
    app = FastAPI()

    @app.get("/health")
    def health():
        return {"ready": True}

    async def probe():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/health")
            if response.json() != {"ready": True}:
                raise RuntimeError("API check failed")

    asyncio.run(probe())
    print("FastAPI OK")


def test():
    start()
    verify()
    folder = HERE.parents[2] / "05-recette"
    sys.exit(
        subprocess.call(
            [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                str(folder),
            ],
            cwd=HERE,
        )
    )


if __name__ == "__main__":
    actions = {
        "init": init,
        "start": start,
        "check": verify,
        "test": test,
        "stop": lambda: pg("pg_ctl", "stop", "-w", "-D", DATA, "-m", "fast"),
    }
    actions[sys.argv[1]]()

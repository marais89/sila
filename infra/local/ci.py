"""Run local checks from a clean Git clone with an isolated PostgreSQL cluster."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import local

ROOT = local.HERE.parents[1]
PYTHON = sys.executable


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def migration_check(archive):
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    local.environment()
    engine = sa.create_engine(os.environ["TEST_DATABASE_URL"])
    source, target = ("probe_" + uuid4().hex for _ in range(2))
    rows = [{"id": 101, "price": 2350}, {"id": 102, "price": 2400}]
    with engine.connect() as conn:
        with conn.begin() as tx:
            identity = conn.exec_driver_sql(
                "select current_database(), current_user"
            ).one()
            require(
                tuple(identity) == ("sila_test", "sila_test"), "Unexpected database"
            )
            ops = Operations(MigrationContext.configure(conn))

            def upgrade(schema):
                return ops.create_table(
                    "probe",
                    sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("price", sa.Integer, nullable=False),
                    schema=schema,
                )

            for schema in (source, target):
                conn.execute(sa.schema.CreateSchema(schema))
            upgrade(source)
            ops.drop_table("probe", schema=source)
            require(
                not sa.inspect(conn).has_table("probe", schema=source),
                "Downgrade failed",
            )
            table = upgrade(source)
            conn.execute(table.insert(), rows)

            def read(table):
                return [
                    dict(row)
                    for row in conn.execute(
                        sa.select(table).order_by(table.c.id)
                    ).mappings()
                ]

            with tempfile.TemporaryDirectory(dir=archive) as tmp:
                dump = Path(tmp) / "witness.json"
                dump.write_text(json.dumps(read(table)), encoding="utf-8")
                digest = hashlib.sha256(dump.read_bytes()).hexdigest()
                content = dump.read_bytes()
                require(hashlib.sha256(content).hexdigest() == digest, "Backup changed")
                restored = upgrade(target)
                conn.execute(restored.insert(), json.loads(content))
                require(read(restored) == rows, "Restore mismatch")
            tx.rollback()
        require(
            not any(sa.inspect(conn).has_schema(s) for s in (source, target)),
            "Cleanup failed",
        )
    print("Alembic up/down/up · restored 2 rows · rollback verified · SHA256", digest)


def secret_check():
    names = (
        subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        .decode()
        .split("\0")
    )
    pattern = re.compile(
        rb"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{36}|postgres(?:ql)?(?:\+psycopg)?://[^:@\s]+:[^@\s]+@|AKIA[A-Z0-9]{16}"
    )
    for name in filter(None, names):
        path = ROOT / name
        require(
            not (
                {".env", ".runtime", "pgpass.conf", "admin.pass"}
                & set(Path(name).parts)
            ),
            name,
        )
        require(not pattern.search(path.read_bytes()), "Potential secret in " + name)
    print("Secret patterns checked on", len(names) - 1, "tracked files")


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def checks(archive):
    secret_check()
    run(PYTHON, "-m", "pip", "check")
    run(PYTHON, "-m", "ruff", "check", "infra/local", "--no-cache")
    run(
        PYTHON,
        "-m",
        "pip_audit",
        "--disable-pip",
        "--no-deps",
        "-r",
        "infra/local/requirements.txt",
        "-f",
        "json",
        "-o",
        archive / "audit.json",
        "--progress-spinner",
        "off",
    )
    report = json.loads((archive / "audit.json").read_text())
    pins = (local.HERE / "requirements.txt").read_text().splitlines()
    require(
        len(report["dependencies"]) == len(pins)
        and all(
            d.get("vulns") == [] and not d.get("skip_reason")
            for d in report["dependencies"]
        ),
        "Incomplete audit",
    )
    print("Audited packages", len(pins))
    try:
        local.init()
        migration_check(archive)
        run(
            PYTHON,
            "-B",
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            Path(os.environ["SILA_REFERENCE"]) / "05-recette",
        )
    finally:
        if (local.DATA / "postmaster.pid").exists():
            local.pg("pg_ctl", "stop", "-w", "-D", local.DATA, "-m", "fast")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", type=Path, default=ROOT.parent)
    parser.add_argument("--port", type=int, default=55439)
    args = parser.parse_args()
    require(
        (args.reference / "05-recette" / "recette.csv").is_file(),
        "Reference directory required",
    )
    require(1024 <= args.port <= 65535 and args.port != 55432, "Invalid CI port")
    rev = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    require(
        not subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT),
        "Commit changes first",
    )
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    archive = local.RUNTIME / "reports" / (stamp + "-" + rev[:8])
    archive.mkdir(parents=True)
    print("Report", archive, flush=True)
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=local.RUNTIME) as tmp:
        clone = Path(tmp) / "repo"
        run("git", "clone", "-q", "--no-local", ROOT, clone)
        run("git", "-C", clone, "checkout", "-q", "--detach", rev)
        env = dict(
            os.environ,
            SILA_CI_ROOT=str(Path(tmp) / "cluster"),
            SILA_CI_BIN=str(local.BIN),
            SILA_CI_PORT=str(args.port),
            SILA_REFERENCE=str(args.reference.resolve()),
            PYTHONUTF8="1",
            PYTHONDONTWRITEBYTECODE="1",
        )
        with (archive / "checks.log").open("w", encoding="utf-8") as log:
            print(stamp, rev, sys.version, flush=True, file=log)
            result = subprocess.run(
                [PYTHON, "-u", "ci.py", "--worker", archive],
                check=False,
                cwd=clone / "infra/local",
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            print(
                "Exit",
                result.returncode,
                "seconds",
                round(time.monotonic() - start, 1),
                file=log,
            )
        result.check_returncode()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        local.RUNTIME = Path(os.environ["SILA_CI_ROOT"])
        local.RUNTIME.mkdir(exist_ok=False)
        local.BIN = Path(os.environ["SILA_CI_BIN"])
        local.PORT = int(os.environ["SILA_CI_PORT"])
        local.DATA = local.RUNTIME / "data"
        local.PASS = local.RUNTIME / "pgpass.conf"
        local.ADMIN = local.RUNTIME / "admin.pass"
        checks(Path(sys.argv[2]))
    else:
        main()

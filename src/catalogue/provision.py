"""One-time local provisioning. The web service never reads the admin file."""

import psycopg

from infra.local import local

ROLE = "sila_pilot_reader"


def main():
    with psycopg.connect(
        host=local.HOST,
        port=local.PORT,
        user="sila_admin",
        dbname="sila_test",
        password=local.ADMIN.read_text().strip(),
    ) as conn:
        if not conn.execute(
            "SELECT 1 FROM pg_roles WHERE rolname=%s", (ROLE,)
        ).fetchone():
            conn.execute("CREATE ROLE sila_pilot_reader NOLOGIN NOINHERIT")
            conn.execute(
                "GRANT sila_pilot_reader TO sila_test WITH INHERIT FALSE, SET TRUE"
            )
        ok = conn.execute(
            """SELECT NOT (rolsuper OR rolcreaterole OR rolcreatedb OR rolcanlogin OR rolbypassrls)
            AND pg_has_role('sila_test',oid,'SET') AND NOT EXISTS
            (SELECT 1 FROM pg_auth_members WHERE member=pg_roles.oid)
            FROM pg_roles WHERE rolname=%s""",
            (ROLE,),
        ).fetchone()
        if ok != (True,):
            raise RuntimeError("Unexpected reader privileges or membership")
    print("Local reader role ready")


if __name__ == "__main__":
    main()

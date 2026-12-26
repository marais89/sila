"""Append-only approved editions in the caller's isolated PostgreSQL transaction."""

from dataclasses import asdict

import sqlalchemy as sa

from db.catalogue.pilot import _guard
from db.transport import Edition, Grid, Rate, validate


def install(conn):
    _guard(conn)
    conn.exec_driver_sql("""
        CREATE TABLE transport_grid (
            version integer PRIMARY KEY CHECK (version >= 3),
            effective timestamptz NOT NULL UNIQUE,
            author text NOT NULL CHECK (btrim(author) <> ''),
            proposed timestamptz NOT NULL,
            approver text NOT NULL CHECK (btrim(approver) <> ''),
            approved timestamptz NOT NULL,
            rates jsonb NOT NULL CHECK (jsonb_array_length(rates) > 0),
            CHECK (lower(btrim(author)) <> lower(btrim(approver))),
            CHECK (proposed <= approved AND approved < effective)
        )
    """)
    conn.exec_driver_sql("""
        CREATE FUNCTION check_transport_grid() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP <> 'INSERT' THEN
                RAISE EXCEPTION 'Immutable transport grid';
            END IF;
            IF NEW.version > 3 AND NOT EXISTS (
                SELECT FROM transport_grid
                WHERE version = NEW.version - 1 AND effective < NEW.effective
                  AND approved <= NEW.proposed
            ) THEN
                RAISE EXCEPTION 'Missing predecessor' USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END $$;
        CREATE TRIGGER protect_grid BEFORE INSERT OR DELETE OR UPDATE ON transport_grid
        FOR EACH ROW EXECUTE FUNCTION check_transport_grid()
    """)


def uninstall(conn):
    _guard(conn)
    conn.exec_driver_sql("DROP TABLE transport_grid")
    conn.exec_driver_sql("DROP FUNCTION check_transport_grid()")


def append(conn, edition):
    _guard(conn)
    coverage = validate(edition.rows)
    if edition.version > 3 and coverage != validate(load(conn).versions[-1].rows):
        raise ValueError("Coverage changed")
    values = asdict(edition)
    values["rates"] = values.pop("rows")
    stmt = sa.text("""
        INSERT INTO transport_grid(version, effective, author, proposed, approver, approved, rates)
        VALUES (:version, :effective, :author, :proposed, :approver, :approved, :rates)
    """).bindparams(sa.bindparam("rates", type_=sa.JSON))
    conn.execute(stmt, values)


def load(conn):
    _guard(conn)
    grid = None
    for row in conn.exec_driver_sql(
        "SELECT * FROM transport_grid ORDER BY version"
    ).mappings():
        values = dict(row)
        rates = tuple(Rate(**item) for item in values.pop("rates"))
        edition = Edition(rows=rates, **values)
        if grid is None:
            grid = Grid(edition)
        else:
            key = grid.propose(
                rates, edition.effective, edition.author, edition.proposed
            )
            published = grid.approve(key, edition.approver, edition.approved)
            if published != edition:
                raise ValueError("Invalid history")
    if grid is None:
        raise ValueError("Empty transport history")
    return grid

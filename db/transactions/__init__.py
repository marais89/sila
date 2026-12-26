"""Disposable, multi-connection transaction workspace for local simulation."""

import os
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import sqlalchemy as sa

from infra.local import local


def _check(conn):
    if tuple(conn.exec_driver_sql("SELECT current_database(), current_user").one()) != (
        "sila_test",
        "sila_test",
    ):
        raise RuntimeError("Only sila_test is allowed")


class _Database:
    def __init__(self, engine):
        self._engine = engine
        self._schema = "sila_tx_" + uuid4().hex

    @contextmanager
    def begin(self):
        with self._engine.begin() as conn:
            _check(conn)
            conn.exec_driver_sql(f"SET LOCAL search_path TO {self._schema}")
            if conn.exec_driver_sql("SELECT current_schema()").scalar() != self._schema:
                raise RuntimeError("Missing test schema")
            conn.exec_driver_sql("SET LOCAL lock_timeout = '10s'")
            yield conn

    def migrate(self, revision):
        file = {"001": "001_up.sql", "base": "001_down.sql"}[revision]
        with self.begin() as conn:
            conn.exec_driver_sql(
                Path(__file__).with_name(file).read_text(encoding="utf-8")
            )


@contextmanager
def sandbox():
    local.environment()
    engine = sa.create_engine(
        os.environ["TEST_DATABASE_URL"], pool_size=2, pool_use_lifo=True
    )
    db = _Database(engine)
    try:
        with engine.begin() as conn:
            _check(conn)
            conn.execute(sa.schema.CreateSchema(db._schema))
        try:
            db.migrate("001")
            yield db
        finally:
            with engine.begin() as conn:
                _check(conn)
                conn.execute(sa.schema.DropSchema(db._schema, cascade=True))
                if sa.inspect(conn).has_schema(db._schema):
                    raise RuntimeError("Test schema cleanup failed")
    finally:
        engine.dispose()

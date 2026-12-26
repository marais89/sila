import os
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa

from db.catalogue.pilot import isolated
from db.transport import demo_grid, storage
from infra.local import local


def test_transport_archive():
    local.environment()
    engine = sa.create_engine(os.environ["TEST_DATABASE_URL"])
    try:
        with isolated(engine) as conn:
            storage.install(conn)
            grid = demo_grid()
            now = datetime(2026, 12, 26, tzinfo=UTC)
            future = now + timedelta(hours=1)
            base = grid.versions[-1]
            storage.append(conn, base)
            rows = list(base.rows)
            rows[0] = replace(rows[0], price=19000)
            key = grid.propose(rows, future, "a", now)
            current = grid.approve(key, "b", now)
            with pytest.raises(sa.exc.IntegrityError), conn.begin_nested():
                storage.append(conn, replace(current, approver="a"))
            assert storage.load(conn).versions == (base,)
            storage.append(conn, current)
            with pytest.raises(sa.exc.IntegrityError), conn.begin_nested():
                storage.append(conn, current)
            with pytest.raises(sa.exc.DBAPIError), conn.begin_nested():
                conn.exec_driver_sql("DELETE FROM transport_grid")
            recovered = storage.load(conn)
            assert recovered.versions == grid.versions
            assert (
                recovered.quote("Korba", "La Marsa", "Standard", 100, future).outbound
                == 19000
            )
            storage.uninstall(conn)
            assert not sa.inspect(conn).has_table(
                "transport_grid", schema=conn.info["pilot_schema"]
            )
    finally:
        engine.dispose()

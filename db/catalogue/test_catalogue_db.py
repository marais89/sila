"""Integration checks against a disposable schema in sila_test."""

import os
import sys
from datetime import timedelta
from pathlib import Path

import pytest
import sqlalchemy as sa

from . import pilot

TABLES = {
    "001": {"compte", "acteur", "habilitation", "adresse", "fichier_prive"},
    "002": {"famille", "produit", "autorisation"},
    "003": {"lot", "media"},
    "004": {"offre", "palier", "indice"},
}


@pytest.fixture(scope="module")
def engine():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "infra/local"))
    try:
        import local

        local.environment()
    finally:
        sys.path.pop(0)
    pool = sa.create_engine(os.environ["TEST_DATABASE_URL"])
    try:
        yield pool
    finally:
        pool.dispose()


def tables(conn):
    return set(sa.inspect(conn).get_table_names(schema=conn.info["pilot_schema"])) - {
        "alembic_version"
    }


def test_migrations(engine):
    with pilot.isolated(engine) as conn:
        assert not tables(conn)
        pilot.migrate(conn, "head")
        expected = set().union(*TABLES.values())
        assert tables(conn) == expected
        pilot.seed(conn)
        assert pilot.visible_ids(conn, pilot.NOW) == [101, 102, 103, 104]
        for rev, previous in [
            ("004", "003"),
            ("003", "002"),
            ("002", "001"),
            ("001", "base"),
        ]:
            pilot.migrate(conn, previous)
            expected -= TABLES[rev]
            assert tables(conn) == expected
        pilot.migrate(conn, "head")
        pilot.seed(conn)
        assert pilot.visible_ids(conn, pilot.NOW) == [101, 102, 103, 104]
        assert pilot.visible_ids(conn, pilot.NOW + timedelta(days=1)) == []
        assert conn.exec_driver_sql("SELECT count(*) FROM famille").scalar_one() == 2
        assert conn.exec_driver_sql("SELECT count(*) FROM lot").scalar_one() == 10
        assert (
            conn.exec_driver_sql(
                "SELECT count(*) FROM media WHERE etat_scan='QUARANTAINE'"
            ).scalar_one()
            == 1
        )
        assert conn.exec_driver_sql(
            "SELECT id FROM lot WHERE id > 104 ORDER BY id"
        ).scalars().all() == list(pilot.HIDDEN_IDS.values())
        assert conn.exec_driver_sql(
            "SELECT pas, disponible, poids_brut_g, base FROM lot JOIN offre ON lot.id=lot_id WHERE lot.id=103"
        ).one() == (5, 40, 4800, 12000)
        assert conn.exec_driver_sql(
            "SELECT seuil,points_base FROM palier ORDER BY seuil"
        ).all() == [(50, 400), (100, 800)]


def test_rejections(engine):
    with pilot.isolated(engine) as conn:
        pilot.migrate(conn, "head")
        pilot.seed(conn)
        for sql in [
            "UPDATE lot SET disponible=-1 WHERE id=101",
            "UPDATE lot SET disponible=210 WHERE id=101",
            "UPDATE lot SET disponible=13 WHERE id=101",
            "UPDATE lot SET depart_id=2 WHERE id=101",
            "UPDATE lot SET etat='INVALID' WHERE id=101",
            "UPDATE offre SET plancher=2700 WHERE lot_id=101",
            "INSERT INTO offre(lot_id,version,base,active) VALUES(101,2,2500,true)",
            "INSERT INTO palier VALUES(101,150,500)",
            "INSERT INTO palier VALUES(101,50,900)",
            "UPDATE produit SET pas=11 WHERE id=501",
        ]:
            with pytest.raises(sa.exc.IntegrityError), conn.begin_nested():
                conn.exec_driver_sql(sql)
        assert pilot.visible_ids(conn, pilot.NOW) == [101, 102, 103, 104]
        conn.exec_driver_sql("UPDATE habilitation SET suspendue=true WHERE acteur_id=1")
        assert 101 not in pilot.visible_ids(conn, pilot.NOW)
        assert 102 in pilot.visible_ids(conn, pilot.NOW)


def test_cleanup_after_failure(engine):
    with pytest.raises(ValueError, match="intentional"), pilot.isolated(engine) as conn:
        schema = conn.info["pilot_schema"]
        raise ValueError("intentional")
    assert not sa.inspect(engine).has_schema(schema)


def test_refuse_unscoped_connection(engine):
    with engine.connect() as conn:
        with pytest.raises(RuntimeError, match="isolated"):
            pilot.migrate(conn, "head")
        with pytest.raises(RuntimeError, match="isolated"):
            pilot.seed(conn)


def test_prices_from_persisted_offers(engine):
    from src.pricing import InvalidQuantity, quote

    with pilot.isolated(engine) as conn:
        pilot.migrate(conn, "head")
        pilot.seed(conn)
        offers = {}
        for lot in pilot.visible_ids(conn, pilot.NOW):
            row = conn.execute(
                sa.text("""
                SELECT o.id, o.base, o.plancher, l.disponible, l.pas
                FROM offre o JOIN lot l ON l.id=o.lot_id WHERE o.active AND l.id=:lot
            """),
                {"lot": lot},
            ).one()
            tiers = conn.execute(
                sa.text("""
                SELECT seuil,points_base FROM palier WHERE offre_id=:id ORDER BY seuil
            """),
                {"id": row.id},
            )
            offers[lot] = {
                "base_millimes": row.base,
                "floor_millimes": row.plancher,
                "available": row.disponible,
                "step": row.pas,
                "tiers": tuple(tuple(tier) for tier in tiers),
            }
        assert offers[102]["floor_millimes"] == 2250
        assert (
            conn.exec_driver_sql(
                "SELECT nextval(pg_get_serial_sequence('lot','id'))"
            ).scalar_one()
            == 207
        )
        assert quote(50, **offers[101]) == (2400, 120000)
        assert quote(100, **offers[101]) == (2350, 235000)
        assert quote(150, **offers[102]) == (2400, 360000)
        assert quote(5, **offers[103]) == (12000, 60000)
        for amount in (0, 13, 210):
            with pytest.raises(InvalidQuantity):
                quote(amount, **offers[101])
        assert (
            conn.exec_driver_sql("SELECT disponible FROM lot WHERE id=101").scalar_one()
            == 200
        )

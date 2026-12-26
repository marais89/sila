"""Ticket 27: disposable PostgreSQL contract tests."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
import sqlalchemy as sa

from db.transactions import sandbox


@pytest.fixture(scope="module")
def db():
    with sandbox() as instance:
        yield instance


def test_reversible():
    with sandbox() as instance:
        instance.migrate("base")
        with instance.begin() as conn:
            assert conn.exec_driver_sql("SELECT to_regclass('stock')").scalar() is None
        instance.migrate("001")
        with instance.begin() as conn:
            assert conn.exec_driver_sql("SELECT count(*) FROM stock").scalar() == 0


def reject(db, sql):
    with pytest.raises(sa.exc.IntegrityError), db.begin() as conn:
        conn.exec_driver_sql(sql)


def test_quote_consent(db):
    reject(db, "INSERT INTO execution VALUES ('orphan','buyer','bypass','payload')")
    with db.begin() as conn:
        conn.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1),('B',150,1)")
        conn.exec_driver_sql("""
            INSERT INTO quote VALUES ('q',1,'buyer',now()+interval '5 min',
            '[{"lot":"A","qty":200,"amount":494000},{"lot":"B","qty":50,"amount":127500}]')
        """)
        assert conn.exec_driver_sql("SELECT count(*) FROM consent").scalar() == 0
    reject(db, "INSERT INTO consent SELECT id,version,'other',lines,now() FROM quote")
    reject(db, "INSERT INTO consent SELECT id,version,buyer,lines,expires FROM quote")
    reject(db, "INSERT INTO consent SELECT id,version,buyer,lines - 1,now() FROM quote")
    reject(db, "INSERT INTO execution VALUES ('e','buyer','key','payload','q',1)")
    with db.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO consent SELECT id,version,buyer,lines,now() FROM quote"
        )
    reject(db, "INSERT INTO execution VALUES ('e','buyer','key','payload','q',2)")
    reject(db, "INSERT INTO execution VALUES ('e','other','key','payload','q',1)")
    reject(db, "UPDATE quote SET lines = lines - 1")
    reject(
        db,
        """
        INSERT INTO execution VALUES ('e','buyer','key','payload','q',1);
        INSERT INTO reservation VALUES ('a','e','A',200,494000)
    """,
    )
    with db.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO execution VALUES ('e','buyer','key','payload','q',1)"
        )
        conn.exec_driver_sql("""
            INSERT INTO reservation VALUES ('a','e','A',200,494000),('b','e','B',50,127500)
        """)
    reject(db, "INSERT INTO reservation VALUES ('c','bad','B',50,127500)")
    reject(db, "INSERT INTO execution VALUES ('e2','buyer','key','other')")
    reject(db, "UPDATE reservation SET amount=1 WHERE id='b'")


def test_balanced_recharge(db):
    with db.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO transfer VALUES ('r','partner','buyer',1000000,NULL)"
        )
        assert conn.exec_driver_sql("SELECT count(*),sum(delta) FROM ledger").one() == (
            2,
            0,
        )
    reject(db, "INSERT INTO transfer VALUES ('r','partner','buyer',1000000,NULL)")
    reject(db, "INSERT INTO transfer VALUES ('s','buyer','buyer',1,NULL)")
    reject(db, "INSERT INTO transfer VALUES ('s','buyer','partner',-1,NULL)")


def test_concurrent_last_unit(db):
    with db.begin() as conn:
        conn.exec_driver_sql("INSERT INTO stock VALUES ('last',1,1)")
    ready = Barrier(2, timeout=15)

    def take(_):
        with db.begin() as conn:
            ready.wait()
            return conn.exec_driver_sql(
                "UPDATE stock SET qty=qty-1 WHERE lot_id='last' AND qty>0"
            ).rowcount

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(take, range(2))) == [0, 1]
    with db.begin() as conn:
        assert (
            conn.exec_driver_sql("SELECT qty FROM stock WHERE lot_id='last'").scalar()
            == 0
        )

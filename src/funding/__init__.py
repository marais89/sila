"""Trusted local payment events. Only disposable sila_test databases are supported."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import text


def install(db):
    with db.begin() as c:
        c.exec_driver_sql("""
        CREATE TABLE IF NOT EXISTS funding_intent(
          ref text primary key, account text not null, channel text not null,
          amount bigint not null check(amount>0), operation text unique);
        CREATE TABLE IF NOT EXISTS funding_event(
          id text primary key, operation text not null,ref text not null,
          account text not null,channel text not null,amount bigint not null,
          currency text not null, status text not null, at_time timestamptz not null);
        CREATE TABLE IF NOT EXISTS funding_review(
          id bigint generated always as identity primary key,
          event_id text,reason text not null,created timestamptz default now());
        """)


def balance(conn, account):
    return int(
        conn.execute(
            text("SELECT coalesce(sum(delta),0) FROM ledger WHERE account=:a"),
            {"a": account},
        ).scalar_one()
    )


def move(conn, key, debit, credit, amount, execution_id=None):
    if (
        not key
        or not debit
        or not credit
        or debit == credit
        or type(amount) is not int
        or not 0 < amount < 2**63
    ):
        raise ValueError("invalid transfer")
    conn.exec_driver_sql("SELECT pg_advisory_xact_lock(33001)")
    args = {"k": key, "d": debit, "c": credit, "n": amount, "e": execution_id}
    old = conn.execute(
        text("SELECT debit,credit,amount,execution_id FROM transfer WHERE id=:k"), args
    ).first()
    if old:
        if tuple(old) != (debit, credit, amount, execution_id):
            raise ValueError("conflicting transfer")
        return False
    if debit != "demo:source" and balance(conn, debit) < amount:
        raise ValueError("insufficient funds")
    conn.execute(
        text(
            "INSERT INTO transfer(id,debit,credit,amount,execution_id) VALUES (:k,:d,:c,:n,:e)"
        ),
        args,
    )
    return True


@dataclass(frozen=True)
class Event:
    id: str
    operation: str
    ref: str
    account: str
    channel: str
    amount: int
    at: datetime
    currency: str = "TND"
    status: str = "confirmed"


def _valid(ref, account, channel, amount):
    return (
        isinstance(ref, str)
        and bool(ref.strip())
        and account in ("buyer", "A", "B")
        and channel in ("wire", "card")
        and type(amount) is int
        and 0 < amount < 2**63
    )


class Funding:
    def __init__(self, db, source, clock):
        if source is None:
            raise ValueError("missing source")
        self.db = db
        self._source = source
        self.clock = clock
        install(db)

    def expect(self, ref, account, channel, amount):
        if not _valid(ref, account, channel, amount):
            raise ValueError("invalid intent")
        with self.db.begin() as c:
            c.execute(
                text(
                    "INSERT INTO funding_intent(ref,account,channel,amount) VALUES (:r,:a,:ch,:n)"
                ),
                {"r": ref, "a": account, "ch": channel, "n": amount},
            )

    def receive(self, event, source):
        if source is not self._source:
            return "untrusted"
        e = event
        with self.db.begin() as c:
            c.exec_driver_sql("SELECT pg_advisory_xact_lock(33001)")

            def review(reason):
                c.execute(
                    text(
                        "INSERT INTO funding_review(event_id,reason) VALUES (:id,:reason)"
                    ),
                    {"id": e.id if isinstance(e.id, str) else None, "reason": reason},
                )
                return "review"

            if (
                not _valid(e.ref, e.account, e.channel, e.amount)
                or e.currency != "TND"
                or e.status != "confirmed"
                or not all(
                    isinstance(s, str) and s.strip() for s in (e.id, e.operation)
                )
                or not isinstance(e.at, datetime)
                or e.at.utcoffset() is None
            ):
                return review("invalid")
            args = vars(e)
            old = c.execute(
                text(
                    "SELECT operation,ref,account,channel,amount,currency,status,at_time FROM funding_event WHERE id=:id"
                ),
                args,
            ).first()
            if old:
                return (
                    "duplicate"
                    if tuple(old)
                    == (
                        e.operation,
                        e.ref,
                        e.account,
                        e.channel,
                        e.amount,
                        e.currency,
                        e.status,
                        e.at,
                    )
                    else review("event conflict")
                )
            c.execute(
                text(
                    "INSERT INTO funding_event VALUES (:id,:operation,:ref,:account,:channel,:amount,:currency,:status,:at)"
                ),
                args,
            )
            if not timedelta() <= self.clock() - e.at <= timedelta(minutes=5):
                return review("stale")
            rows = c.execute(
                text(
                    "SELECT ref,account,channel,amount,operation FROM funding_intent WHERE ref=:ref OR operation=:operation FOR UPDATE"
                ),
                args,
            ).all()
            if len(rows) != 1 or tuple(rows[0][:4]) != (
                e.ref,
                e.account,
                e.channel,
                e.amount,
            ):
                return review("mismatch")
            if rows[0].operation is not None:
                return (
                    "duplicate"
                    if rows[0].operation == e.operation
                    else review("operation conflict")
                )
            c.execute(
                text("UPDATE funding_intent SET operation=:operation WHERE ref=:ref"),
                args,
            )
            move(c, "fund:" + e.ref, "demo:source", e.account, e.amount)
            return "credited"


def credit_demo(db, account, amount, ref):
    """Fixture for downstream tests, never exposed by an HTTP handler."""
    install(db)
    if not _valid(ref, account, "wire", amount):
        raise ValueError("invalid fixture")
    with db.begin() as c:
        return move(c, "fixture:" + ref, "demo:source", account, amount)

"""Atomic execution of trusted server-side plans in the Sila sandbox."""

import json
from dataclasses import asdict
from datetime import datetime
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def _validate(buyer, key, plan, now):
    if not all(
        isinstance(s, str) and s.strip() and "\0" not in s
        for s in (buyer, key, plan.id)
    ):
        raise ValueError("Invalid reference")
    if plan.buyer != buyer or plan.approved is not True:
        raise ValueError("Consent required")
    if now.utcoffset() is None or plan.expires.utcoffset() is None:
        raise ValueError("Timezone required")
    if not 1 <= len(plan.lines) <= 2 or len({line.lot for line in plan.lines}) != len(
        plan.lines
    ):
        raise ValueError("Invalid line count")
    for line in plan.lines:
        if not isinstance(line.lot, str) or not line.lot or "\0" in line.lot:
            raise ValueError("Invalid lot")
        for value in (line.qty, line.total, line.version):
            if type(value) is not int or not 0 <= value < 2**63:
                raise ValueError("Invalid line")
        if not line.qty or not line.total:
            raise ValueError("Positive amounts required")
    if (
        type(plan.total) is not int
        or sum(line.total for line in plan.lines) != plan.total
    ):
        raise ValueError("Invalid total")


def _reserve(conn, execution_id, line):
    # Each conditional UPDATE takes a row lock and rechecks after waiting.
    params = {
        "lot": line.lot,
        "qty": line.qty,
        "version": line.version,
        "amount": line.total,
        "reservation": uuid4().hex,
        "execution": execution_id,
    }
    updated = conn.execute(
        text("""
        UPDATE stock SET qty = qty - :qty, version = version + 1
        WHERE lot_id = :lot AND qty >= :qty AND version = :version
    """),
        params,
    )
    if updated.rowcount != 1:
        raise ValueError("Stock or version changed")
    conn.execute(
        text("""
        INSERT INTO reservation (id,execution_id,lot_id,qty,amount)
        VALUES (:reservation,:execution,:lot,:qty,:amount)
    """),
        params,
    )


def execute(db, buyer: str, key: str, plan, now: datetime) -> str:
    """Reserve every line once, returning the same ID on identical retries.

    The caller authenticates the buyer and verifies consent on the immutable
    server plan. Amounts are millimes. The clock is explicit for simulation.
    A conflict raises ValueError without committing any partial changes.
    """
    _validate(buyer, key, plan, now)
    params = {
        "execution": uuid4().hex,
        "buyer": buyer,
        "key": key,
        "quote": plan.id,
        "version": getattr(plan, "version", 1),
        "expires": plan.expires,
        "now": now,
        "payload": json.dumps(
            asdict(plan), sort_keys=True, default=str, allow_nan=False
        ),
        "lines": json.dumps(
            [{"lot": l.lot, "qty": l.qty, "amount": l.total} for l in plan.lines]
        ),
    }
    try:
        with db.begin() as conn:
            # Cover both unique indexes on quote. Restricting the conflict
            # target can raise a duplicate error on the second index in a race.
            created = conn.execute(
                text("""
                INSERT INTO quote (id,version,buyer,expires,lines)
                VALUES (:quote,:version,:buyer,:expires,CAST(:lines AS jsonb))
                ON CONFLICT DO NOTHING RETURNING id
            """),
                params,
            ).scalar()
            if created is None:
                replay = conn.execute(
                    text("""
                    SELECT id FROM execution WHERE buyer=:buyer AND request_key=:key
                    AND payload=:payload AND quote_id=:quote AND version=:version
                """),
                    params,
                ).scalar()
                if replay is None:
                    raise ValueError("Conflicting confirmation")
                return replay
            if now >= plan.expires:
                raise ValueError("Expired quote")
            conn.execute(
                text("""
                INSERT INTO consent (quote_id,version,buyer,lines,accepted)
                VALUES (:quote,:version,:buyer,CAST(:lines AS jsonb),:now)
            """),
                params,
            )
            conn.execute(
                text("""
                INSERT INTO execution (id,buyer,request_key,payload,quote_id,version)
                VALUES (:execution,:buyer,:key,:payload,:quote,:version)
            """),
                params,
            )
            for line in sorted(plan.lines, key=lambda line: line.lot):
                _reserve(conn, params["execution"], line)
            conn.execute(
                text("""
                INSERT INTO outbox (execution_id,event) VALUES (:execution,'stock_reserved')
            """),
                params,
            )
            return params["execution"]
    except IntegrityError:
        raise ValueError("Conflicting execution") from None

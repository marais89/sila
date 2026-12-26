"""Server-side reservation of a trusted pilot quote. Amounts are TND millimes."""

from contextlib import nullcontext
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import text

from src.execution import execute
from src.funding import balance, move
from src.funding import install as install_funding
from src.orders import Plan

LOCK = "SELECT pg_advisory_xact_lock(33001)"


def install(db):
    """Install in a disposable db.transactions.sandbox schema only."""
    install_funding(db)
    with db.begin() as c:
        c.exec_driver_sql("""
        CREATE TABLE IF NOT EXISTS hold (
          execution_id text NOT NULL,
          lot_id text NOT NULL,
          buyer text NOT NULL,
          seller text NOT NULL CHECK(seller<>buyer),
          goods bigint NOT NULL CHECK(goods>0),
          outbound bigint NOT NULL CHECK(outbound>0),
          inbound bigint NOT NULL CHECK(inbound>0),
          guarantee bigint NOT NULL CHECK(guarantee>0 AND guarantee*2=outbound+inbound),
          state text NOT NULL DEFAULT 'reserved',
          created_at timestamptz NOT NULL,
          cancelled_at timestamptz,
          PRIMARY KEY(execution_id,lot_id),
          FOREIGN KEY(execution_id,lot_id) REFERENCES reservation(execution_id,lot_id)
        );
        CREATE TABLE IF NOT EXISTS reserve_incident (
          buyer text NOT NULL,request_key text NOT NULL,quote_id text UNIQUE NOT NULL,
          created_at timestamptz NOT NULL,resolved_at timestamptz,
          state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','compensated','declined')),
          PRIMARY KEY(buyer,request_key)
        );
        """)


class _Transaction(NamedTuple):
    connection: object

    def begin(self):
        """Keep the caller's transaction open until the ledger entries are complete."""
        return nullcontext(self.connection)


def accounts(execution_id: str, lot_id: str) -> tuple[str, str]:
    return f"hold:{execution_id}:{lot_id}", f"guarantee:{execution_id}:{lot_id}"


def _validate(plan, now, key):
    if (
        not isinstance(plan, Plan)
        or plan.approved is not True
        or plan.status != "quoted"
    ):
        raise ValueError("Approved server quote required")
    if (
        not key.strip()
        or not plan.id.strip()
        or now.utcoffset() is None
        or plan.expires.utcoffset() is None
    ):
        raise ValueError("Invalid reference or time")
    if len(plan.lines) not in (1, 2) or len({l.lot for l in plan.lines}) != len(
        plan.lines
    ):
        raise ValueError("Invalid allocation")
    for line in plan.lines:
        if line.lot not in ("A", "B") or any(
            type(n) is not int or n <= 0
            for n in (line.unit, line.qty, line.outbound, line.inbound, line.version)
        ):
            raise ValueError("Invalid pilot line")
        if (line.outbound + line.inbound) % 2:
            raise ValueError("Odd millime requires review")
        if plan.limit is not None and line.unit > plan.limit:
            raise ValueError("Over limit")


def _block(c, eid, plan, now):
    for line in plan.lines:
        held, guaranteed = accounts(eid, line.lot)
        guarantee = (line.outbound + line.inbound) // 2
        if not move(c, held, plan.buyer, held, line.total, eid) or not move(
            c, guaranteed, line.lot, guaranteed, guarantee, eid
        ):
            raise ValueError("Duplicate hold")
        c.execute(
            text("""
          INSERT INTO hold(execution_id,lot_id,buyer,seller,goods,outbound,inbound,guarantee,created_at)
          VALUES (:eid,:lot,:buyer,:lot,:goods,:outbound,:inbound,:guarantee,:now)
        """),
            {
                "eid": eid,
                "lot": line.lot,
                "buyer": plan.buyer,
                "goods": line.qty * line.unit,
                "outbound": line.outbound,
                "inbound": line.inbound,
                "guarantee": guarantee,
                "now": now,
            },
        )


def reserve(
    db, registry, token, key: str, plan: Plan, now: datetime, *, timeout=False
) -> str:
    """Reserve every line or none. An ambiguous timeout persists only a review record."""
    _validate(plan, now, key)
    with db.begin() as c:
        c.exec_driver_sql(LOCK)
        buyer = registry.account(token, "buy")
        if buyer != plan.buyer or any(
            registry.purchase(token, l.lot) != "allowed" for l in plan.lines
        ):
            raise PermissionError
        params = {"buyer": buyer, "key": key, "id": plan.id, "now": now}
        if c.execute(
            text("""
           SELECT 1 FROM reserve_incident WHERE quote_id=:id OR (buyer=:buyer AND request_key=:key)
        """),
            params,
        ).first():
            raise ValueError("Abandoned reservation")
        old = c.execute(
            text("""
            SELECT e.id FROM execution e JOIN hold h ON e.id=h.execution_id
            WHERE e.buyer=:buyer AND e.request_key=:key
        """),
            params,
        ).first()
        if old:
            return execute(_Transaction(c), buyer, key, plan, now)
        if c.execute(
            text("""
            SELECT 1 FROM execution WHERE quote_id=:id OR (buyer=:buyer AND request_key=:key)
        """),
            params,
        ).first():
            raise ValueError("Incompatible execution")
        if plan.expires <= now or balance(c, buyer) < plan.total:
            raise ValueError("Expired quote or insufficient funds")
        for line in plan.lines:
            if balance(c, line.lot) < (line.outbound + line.inbound) // 2:
                raise ValueError("Insufficient guarantee")
        if not timeout:
            eid = execute(_Transaction(c), buyer, key, plan, now)
            _block(c, eid, plan, now)
            return eid
        c.execute(
            text("""
            INSERT INTO reserve_incident(buyer,request_key,quote_id,created_at)
            VALUES (:buyer,:key,:id,:now)
        """),
            params,
        )
    raise TimeoutError("Reservation abandoned, reconciliation required")


def reconcile(
    db, buyer: str, key: str, quote_id: str, now: datetime, *, confirmed: bool
) -> bool:
    """Record the simulated partner's single reversal or refusal without debiting a wallet."""
    if type(confirmed) is not bool or now.utcoffset() is None:
        raise ValueError("Invalid response")
    with db.begin() as c:
        c.exec_driver_sql(LOCK)
        params = {
            "buyer": buyer,
            "key": key,
            "id": quote_id,
            "now": now,
            "outcome": "compensated" if confirmed else "declined",
        }
        result = c.execute(
            text("""
            UPDATE reserve_incident SET state=:outcome,resolved_at=:now
            WHERE buyer=:buyer AND request_key=:key AND quote_id=:id AND created_at<=:now AND state='pending'
        """),
            params,
        )
        if result.rowcount:
            return True
        if not c.execute(
            text("""
            SELECT 1 FROM reserve_incident WHERE buyer=:buyer AND request_key=:key AND quote_id=:id
              AND state=:outcome AND resolved_at<=:now
        """),
            params,
        ).first():
            raise ValueError("Unmatched or inconsistent response")
        return False


def cancel(db, registry, token, execution_id: str, lot_id: str, now: datetime) -> bool:
    """Reverse both holds and restock only a line that has not been received."""
    if now.utcoffset() is None:
        raise ValueError("Timezone required")
    with db.begin() as c:
        c.exec_driver_sql(LOCK)
        buyer = registry.account(token, "buy")
        params = {"eid": execution_id, "lot": lot_id, "buyer": buyer, "now": now}
        row = c.execute(
            text("""
            SELECT h.state,h.seller,h.guarantee,r.qty,r.amount,h.created_at FROM hold h
            JOIN reservation r USING(execution_id,lot_id)
            WHERE execution_id=:eid AND lot_id=:lot AND h.buyer=:buyer FOR UPDATE OF h
        """),
            params,
        ).one_or_none()
        if not row:
            raise PermissionError
        if row.state == "cancelled":
            return False
        if row.state != "reserved" or now < row.created_at:
            raise ValueError("Cannot cancel this line")
        held, guaranteed = accounts(execution_id, lot_id)
        if not move(
            c, "cancel:" + held, held, buyer, row.amount, execution_id
        ) or not move(
            c,
            "cancel:" + guaranteed,
            guaranteed,
            row.seller,
            row.guarantee,
            execution_id,
        ):
            raise ValueError("Inconsistent reversal")
        c.execute(
            text("UPDATE stock SET qty=qty+:qty,version=version+1 WHERE lot_id=:lot"),
            {"qty": row.qty, "lot": lot_id},
        )
        c.execute(
            text(
                "UPDATE hold SET state='cancelled',cancelled_at=:now WHERE execution_id=:eid AND lot_id=:lot"
            ),
            params,
        )
        return True

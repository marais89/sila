"""Assigned pilot deliveries and evidence-backed returns in sila_test."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text

from src.funding import balance, move
from src.orders import Line
from src.reserve import LOCK, accounts
from src.settlement import install as install_settlement


@dataclass(frozen=True)
class ReturnBreakdown:
    buyer_cost: int
    seller_cost: int
    carrier: int
    refund: int


def ordinary_return(line: Line) -> ReturnBreakdown:
    if not isinstance(line, Line) or not line.lot:
        raise ValueError("Missing quote line")
    if any(
        type(n) is not int or n <= 0
        for n in (line.unit, line.qty, line.tariff, line.version)
    ):
        raise ValueError("Invalid quote line")
    if any(type(n) is not int or n < 0 for n in (line.outbound, line.inbound)):
        raise ValueError("Missing or invalid freight")
    return _breakdown(line.total, line.outbound, line.inbound)


def _breakdown(total: int, outbound: int, inbound: int) -> ReturnBreakdown:
    freight = outbound + inbound
    share, remainder = divmod(freight, 2)
    if remainder or share > total:
        raise ValueError("Manual review required")
    return ReturnBreakdown(share, share, freight, total - share)


@dataclass(frozen=True)
class Event:
    id: str
    kind: str
    at: datetime
    proof: str
    weight: int
    temperature: int


def install(db):
    install_settlement(db)
    with db.begin() as c:
        c.exec_driver_sql("""
        CREATE TABLE IF NOT EXISTS delivery (
          execution_id text NOT NULL,lot_id text NOT NULL,courier text NOT NULL,
          state text NOT NULL DEFAULT 'assigned',
          cold_min integer NOT NULL,cold_max integer NOT NULL CHECK(cold_max>=cold_min),
          PRIMARY KEY(execution_id,lot_id),
          FOREIGN KEY(execution_id,lot_id) REFERENCES hold
        );
        CREATE TABLE IF NOT EXISTS delivery_event (
          seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
          id text UNIQUE NOT NULL,execution_id text NOT NULL,lot_id text NOT NULL,
          kind text NOT NULL,at_time timestamptz NOT NULL,proof text NOT NULL,
          weight integer NOT NULL,temperature integer NOT NULL,courier text NOT NULL,
          state text NOT NULL,
          FOREIGN KEY(execution_id,lot_id) REFERENCES delivery
        );
        CREATE OR REPLACE TRIGGER delivery_append_only BEFORE UPDATE OR DELETE
          ON delivery_event FOR EACH ROW EXECUTE FUNCTION immutable_record();
        """)


def _refund(c, line):
    if line.goods % line.qty:
        raise ValueError("Non-integral unit price")
    breakdown = _breakdown(line.goods + line.outbound, line.outbound, line.inbound)
    debit, guarantee = accounts(line.execution_id, line.lot_id)
    if (
        balance(c, debit) != line.goods + line.outbound
        or balance(c, guarantee) != breakdown.seller_cost
    ):
        raise ValueError("Reconcile holds")
    for suffix, source, destination, amount in [
        ("buyer", debit, line.buyer, breakdown.refund),
        ("out", debit, "carrier", breakdown.buyer_cost),
        ("back", guarantee, "carrier", breakdown.seller_cost),
    ]:
        if amount and not move(
            c,
            f"return:{debit}:{suffix}",
            source,
            destination,
            amount,
            line.execution_id,
        ):
            raise ValueError("Duplicate return")


class Delivery:
    """Trusted dispatcher assigns couriers. Device input can only append signed-in events."""

    def __init__(self, db, registry):
        self.db = db
        self.registry = registry

    def assign(self, eid, lot, courier, cold_min, cold_max):
        if (
            not courier
            or type(cold_min) is not int
            or type(cold_max) is not int
            or cold_min > cold_max
        ):
            raise ValueError("Invalid route")
        with self.db.begin() as c:
            c.exec_driver_sql(LOCK)
            result = c.execute(
                text("""
            INSERT INTO delivery(execution_id,lot_id,courier,cold_min,cold_max)
            SELECT execution_id,lot_id,:courier,:lo,:hi FROM hold
            WHERE execution_id=:e AND lot_id=:l AND state='reserved'
              AND :courier NOT IN (buyer,seller)
            ON CONFLICT DO NOTHING
            """),
                {
                    "e": eid,
                    "l": lot,
                    "courier": courier,
                    "lo": cold_min,
                    "hi": cold_max,
                },
            )
            if not result.rowcount:
                raise ValueError("Unassignable line")

    def record(self, token, eid, lot, event):
        return self.sync(token, eid, lot, [event])

    def sync(self, token, eid, lot, events):
        """Replay a device batch in order. Never let a later error erase an earlier safety flag."""
        state = None
        for event in events:
            with self.db.begin() as c:
                c.exec_driver_sql(LOCK)
                actor = self.registry.account(token, "feed")
                state = self._append(c, eid, lot, actor, event)
        if state is None:
            raise ValueError("Empty event batch")
        return state

    def _append(self, c, eid, lot, actor, event):
        args = {"e": eid, "l": lot, "actor": actor}
        line = c.execute(
            text("""
          SELECT h.*,d.state AS route_state,d.cold_min,d.cold_max,r.qty FROM hold h
          JOIN delivery d USING(execution_id,lot_id) JOIN reservation r USING(execution_id,lot_id)
          WHERE execution_id=:e AND lot_id=:l AND d.courier=:actor FOR UPDATE OF h,d
        """),
            args,
        ).one_or_none()
        if not line:
            raise PermissionError
        if (
            not isinstance(event, Event)
            or not event.id.strip()
            or not event.proof.strip()
            or type(event.weight) is not int
            or event.weight <= 0
            or type(event.temperature) is not int
            or event.at.utcoffset() is None
            or not line.created_at <= event.at <= self.registry.clock()
        ):
            raise ValueError("Invalid delivery evidence")
        args.update(
            id=event.id,
            kind=event.kind,
            at=event.at,
            proof=event.proof,
            w=event.weight,
            t=event.temperature,
        )
        previous = c.execute(
            text("""
          SELECT execution_id,lot_id,kind,at_time,proof,weight,temperature
          FROM delivery_event WHERE id=:id
        """),
            args,
        ).first()
        if previous:
            if tuple(previous) != (
                eid,
                lot,
                event.kind,
                event.at,
                event.proof,
                event.weight,
                event.temperature,
            ):
                raise ValueError("Conflicting event")
            return line.route_state
        if line.state not in ("reserved", "received"):
            raise ValueError("Line frozen or finalized")
        last = c.execute(
            text("""
          SELECT at_time,proof FROM delivery_event WHERE execution_id=:e AND lot_id=:l
          ORDER BY seq DESC LIMIT 1
        """),
            args,
        ).first()
        if last and event.at < last.at_time:
            raise ValueError("Events out of order")
        transition = {
            ("assigned", "dispatch"): "dispatched",
            ("dispatched", "arrival"): "arrived",
            ("arrived", "absence"): "attempted",
            ("attempted", "absence"): "absent",
            ("attempted", "refusal"): "refused",
            ("arrived", "refusal"): "refused",
            ("refused", "return"): "isolated",
            ("absent", "return"): "isolated",
        }
        state = transition.get((line.route_state, event.kind))
        if (
            not state
            or (state in ("attempted", "absent") or line.route_state == "absent")
            and line.state != "reserved"
        ):
            raise ValueError("Invalid delivery transition")
        if state == "absent" and (
            event.at == last.at_time or event.proof == last.proof
        ):
            raise ValueError("Two distinct attempts required")
        hold_state = line.state
        if (
            event.weight != line.qty
            or not line.cold_min <= event.temperature <= line.cold_max
        ):
            state = hold_state = "review"
        elif state == "isolated":
            _refund(c, line)
            hold_state = "returned"
        args.update(state=state, hold_state=hold_state)
        c.execute(
            text("""
          INSERT INTO delivery_event(id,execution_id,lot_id,kind,at_time,proof,weight,temperature,courier,state)
          VALUES (:id,:e,:l,:kind,:at,:proof,:w,:t,:actor,:state)
        """),
            args,
        )
        c.execute(
            text(
                "UPDATE delivery SET state=:state WHERE execution_id=:e AND lot_id=:l"
            ),
            args,
        )
        c.execute(
            text(
                "UPDATE hold SET state=:hold_state WHERE execution_id=:e AND lot_id=:l"
            ),
            args,
        )
        return state

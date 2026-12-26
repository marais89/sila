"""Private line-level settlement for the disposable PostgreSQL simulation."""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock
from uuid import uuid4

from sqlalchemy import text

from src.funding import balance, move
from src.reserve import accounts
from src.reserve import install as install_reserve


def install(db):
    """Install the append-only state history after the hold schema."""
    install_reserve(db)
    with db.begin() as conn:
        conn.exec_driver_sql("""
            CREATE TABLE IF NOT EXISTS settlement_event(
                seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                event_id text UNIQUE NOT NULL,
                execution_id text NOT NULL,
                lot_id text NOT NULL,
                state text NOT NULL CHECK(state IN
                    ('received','compliant','requested','disputed','paid','review')),
                actor text NOT NULL,
                at_time timestamptz NOT NULL,
                UNIQUE (execution_id,lot_id,state),
                FOREIGN KEY(execution_id,lot_id) REFERENCES hold
            );
            CREATE OR REPLACE TRIGGER settlement_append_only
            BEFORE UPDATE OR DELETE ON settlement_event
            FOR EACH ROW EXECUTE FUNCTION immutable_record();
        """)


@dataclass(frozen=True)
class Document:
    """Immutable invoice or payout instruction, expressed in TND millimes."""

    id: str
    execution_id: str
    lot_id: str
    buyer: str
    seller: str
    goods: int
    outbound: int
    guarantee: int
    at: datetime

    @property
    def total(self):
        return self.goods + self.outbound


class DemoPartner:
    """Test harness only. A receipt can never be replaced with a different one."""

    def __init__(self):
        self._receipts = {}
        self._lock = Lock()

    def confirm(self, instruction: Document):
        with self._lock:
            if self._receipts.setdefault(instruction.id, instruction) != instruction:
                raise ValueError("Conflicting partner receipt")

    def lookup(self, reference):
        with self._lock:
            return self._receipts.get(reference)


def _document(conn, line, state):
    row = conn.execute(
        text("""
        SELECT event_id,at_time FROM settlement_event
        WHERE execution_id=:execution_id AND lot_id=:lot_id AND state=:state
    """),
        {**line, "state": state},
    ).first()
    if row:
        return Document(
            row.event_id,
            line.execution_id,
            line.lot_id,
            line.buyer,
            line.seller,
            line.goods,
            line.outbound,
            line.guarantee,
            row.at_time,
        )


def _transition(conn, line, state, actor, at):
    if at.utcoffset() is None:
        raise ValueError("Timezone required")
    values = {
        **line,
        "state": state,
        "actor": actor,
        "at": at.astimezone(UTC),
        "id": uuid4().hex,
    }
    conn.execute(
        text("""
        INSERT INTO settlement_event(event_id,execution_id,lot_id,state,actor,at_time)
        VALUES (:id,:execution_id,:lot_id,:state,:actor,:at)
    """),
        values,
    )
    conn.execute(
        text("""
        UPDATE hold SET state=:state WHERE execution_id=:execution_id AND lot_id=:lot_id
    """),
        values,
    )


def _check_total(line, amount):
    if type(amount) is not int or amount != line.goods + line.outbound:
        raise ValueError("Total must match the reserved line")


class Settlement:
    """All buyer operations recheck the active account and the specific line."""

    def __init__(self, db, registry, partner: DemoPartner):
        self.db = db
        self.registry = registry
        self._partner = partner

    @contextmanager
    def _line(self, token, eid, lot, right="buy"):
        with self.db.begin() as conn:
            conn.exec_driver_sql("SELECT pg_advisory_xact_lock(33001)")
            buyer = self.registry.account(token, right)
            line = (
                conn.execute(
                    text("""
                SELECT * FROM hold WHERE execution_id=:eid AND lot_id=:lot
                AND buyer=:buyer FOR UPDATE
            """),
                    {"eid": eid, "lot": lot, "buyer": buyer},
                )
                .mappings()
                .one_or_none()
            )
            if line is None:
                raise PermissionError
            yield conn, line

    def invoice(self, token, eid, lot):
        """Read the private simulation copy only after receipt."""
        with self._line(token, eid, lot, "invoice") as (conn, line):
            return _document(conn, line, "received")

    def receive(self, token, eid, lot):
        """A single receipt yields one invoice. It never authorizes payment."""
        with self._line(token, eid, lot) as (conn, line):
            if line.state == "reserved":
                _transition(conn, line, "received", line.buyer, self.registry.clock())
            invoice = _document(conn, line, "received")
            if not invoice:
                raise ValueError("Receipt unavailable")
            return invoice

    def accept(self, token, eid, lot, amount):
        """Record explicit conformity of this line and its exact gross total."""
        with self._line(token, eid, lot) as (conn, line):
            _check_total(line, amount)
            if line.state == "compliant":
                return
            if line.state != "received":
                raise ValueError("Receipt required")
            _transition(conn, line, "compliant", line.buyer, self.registry.clock())

    def authorize(self, token, eid, lot, amount):
        """Issue one stable transfer instruction. No debit before confirmation."""
        with self._line(token, eid, lot) as (conn, line):
            _check_total(line, amount)
            if line.state == "compliant":
                _transition(conn, line, "requested", line.buyer, self.registry.clock())
            elif line.state not in ("requested", "paid"):
                raise ValueError("Conformity required")
            return _document(conn, line, "requested")

    def dispute(self, token, eid, lot):
        """Freeze only the affected line, including outstanding requests."""
        with self._line(token, eid, lot) as (conn, line):
            if line.state == "disputed":
                return
            if line.state not in ("received", "compliant", "requested"):
                raise ValueError("Cannot dispute this state")
            _transition(conn, line, "disputed", line.buyer, self.registry.clock())

    def reconcile(self, reference):
        """Match a trusted receipt to a stored request, atomically posting all legs."""
        with self.db.begin() as conn:
            conn.exec_driver_sql("SELECT pg_advisory_xact_lock(33001)")
            line = (
                conn.execute(
                    text("""
                SELECT h.* FROM hold AS h JOIN settlement_event AS e
                USING (execution_id,lot_id)
                WHERE e.event_id=:id AND e.state='requested' FOR UPDATE OF h
            """),
                    {"id": reference},
                )
                .mappings()
                .one_or_none()
            )
            if line is None:
                raise ValueError("Unknown request")
            if line.state != "requested":
                return line.state
            receipt = self._partner.lookup(reference)
            if receipt is None:
                return "pending"
            if receipt != _document(conn, line, "requested"):
                _transition(conn, line, "review", "demo:partner", self.registry.clock())
                return "review"
            debit, guarantee = accounts(line.execution_id, line.lot_id)
            if (
                balance(conn, debit) != receipt.total
                or balance(conn, guarantee) != line.guarantee
            ):
                raise ValueError("Mismatched hold")
            for suffix, source, destination, amount in (
                ("goods", debit, line.seller, line.goods),
                ("freight", debit, "carrier", line.outbound),
                ("guarantee", guarantee, line.seller, line.guarantee),
            ):
                move(
                    conn,
                    f"settle:{reference}:{suffix}",
                    source,
                    destination,
                    amount,
                    line.execution_id,
                )
            _transition(conn, line, "paid", "demo:partner", self.registry.clock())
            return "paid"

"""OPS-01. Simulate an interrupted payout in two disposable sila_test schemas."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from time import perf_counter

from sqlalchemy import text

from db.transactions import sandbox
from db.transport import demo_grid
from src.funding import balance, credit_demo
from src.identity import Registry
from src.orders import Book, offers
from src.reserve import LOCK, reserve
from src.settlement import DemoPartner, Settlement, install

# Fixed dependency order for the financial tables exercised by this fixture.
TABLES = (
    "stock",
    "quote",
    "consent",
    "execution",
    "reservation",
    "outbox",
    "transfer",
    "hold",
    "reserve_incident",
    "funding_intent",
    "funding_event",
    "funding_review",
    "settlement_event",
)
NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)


def _snapshot(db):
    with db.begin() as conn:
        conn.exec_driver_sql(LOCK)
        return {
            name: conn.exec_driver_sql(
                f"SELECT coalesce(jsonb_agg(t),'[]')::text FROM {name} t"
            ).scalar_one()
            for name in TABLES
        }


def _restore(db, image):
    install(db)
    with db.begin() as conn:
        conn.exec_driver_sql(LOCK)
        for name in TABLES:
            conn.execute(
                text(f"""
               INSERT INTO {name} OVERRIDING SYSTEM VALUE
               SELECT * FROM jsonb_populate_recordset(NULL::{name}, CAST(:rows AS jsonb))
            """),
                {"rows": image[name]},
            )
        for table, column in (("settlement_event", "seq"), ("funding_review", "id")):
            conn.exec_driver_sql(f"""
              SELECT setval(pg_get_serial_sequence('{table}','{column}'),
                            coalesce(max({column}),1),count(*)>0) FROM {table}
            """)
        conn.exec_driver_sql("""
          CREATE TABLE recovery_alert (
            sequence bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            reference text NOT NULL,reason text NOT NULL,observed_at timestamptz NOT NULL DEFAULT now()
          );
          CREATE TABLE recovery_queue (
            reference text PRIMARY KEY, attempts integer NOT NULL DEFAULT 0
          );
          INSERT INTO recovery_queue(reference)
          SELECT e.event_id FROM settlement_event e JOIN hold h USING(execution_id,lot_id)
          WHERE h.state='requested' AND e.state='requested';
        """)


def _state(db):
    with db.begin() as c:
        return {
            "state": c.exec_driver_sql("SELECT state FROM hold").scalar_one(),
            "buyer": balance(c, "buyer"),
            "seller": balance(c, "A"),
            "carrier": balance(c, "carrier"),
            "balanced": c.exec_driver_sql(
                "SELECT sum(delta)=0 FROM ledger"
            ).scalar_one(),
            "posted_legs": c.exec_driver_sql(
                "SELECT count(*) FROM transfer WHERE left(id,7)='settle:'"
            ).scalar_one(),
            "entries": c.exec_driver_sql(
                "SELECT id,debit,credit,amount,execution_id FROM transfer ORDER BY id"
            ).all(),
            "stock": c.exec_driver_sql("SELECT * FROM stock ORDER BY lot_id").all(),
        }


def _pending(db):
    with db.begin() as c:
        return c.exec_driver_sql("SELECT count(*) FROM recovery_queue").scalar_one()


def _attempt(service, instruction, partner):
    """Check trusted evidence first. Never send or recreate a payment instruction."""
    reference = instruction.id
    receipt = partner.lookup(reference)
    with service.db.begin() as c:
        c.exec_driver_sql(LOCK)
        entry = c.execute(
            text("SELECT attempts FROM recovery_queue WHERE reference=:r FOR UPDATE"),
            {"r": reference},
        ).first()
        if not entry:
            return
        if entry.attempts >= 3:
            raise RuntimeError("Manual investigation required")
        c.execute(
            text("UPDATE recovery_queue SET attempts=attempts+1 WHERE reference=:r"),
            {"r": reference},
        )
        if receipt != instruction:
            reason = "partner_unavailable" if receipt is None else "partner_mismatch"
            c.execute(
                text(
                    "INSERT INTO recovery_alert(reference,reason) VALUES (:r,:reason)"
                ),
                {"r": reference, "reason": reason},
            )
            return
    if service.reconcile(reference) == "paid":
        with service.db.begin() as c:
            c.execute(
                text("DELETE FROM recovery_queue WHERE reference=:r"), {"r": reference}
            )


def _prepare(db):
    install(db)
    with db.begin() as c:
        c.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1)")
    registry = Registry(lambda: NOW)
    registry.grant("demo", "buyer", "buyer", NOW + timedelta(days=1))
    token = registry.login("demo", "buyer")
    credit_demo(db, "buyer", 300000, "buyer-seed")
    credit_demo(db, "A", 15000, "seller-seed")
    lines = (offers()[0].line(100, demo_grid(), NOW),)
    book = Book("buyer")
    p = book.propose(lines, None, NOW)
    approved = book.approve(p.id, "buyer", False, lines, NOW)
    eid = reserve(db, registry, token, "demo", approved, NOW)
    partner = DemoPartner()
    service = Settlement(db, registry, partner)
    service.receive(token, eid, "A")
    service.accept(token, eid, "A", 253000)
    return registry, partner, service, service.authorize(token, eid, "A", 253000)


def exercise():
    """Run on a single fictitious payout. Return public metrics, not raw receipts."""
    with sandbox() as source:
        registry, partner, service, instruction = _prepare(source)
        started = perf_counter()
        image = _snapshot(source)
        snapshot_ms = round((perf_counter() - started) * 1000)
        partner.confirm(instruction)
        if service.reconcile(instruction.id) != "paid":
            raise RuntimeError("Fixture not paid")
        expected = _state(source)
        started = perf_counter()
        with sandbox() as target:
            _restore(target, image)
            restore_ms = round((perf_counter() - started) * 1000)
            restored = Settlement(target, registry, partner)
            before = _state(target)
            queued = _pending(target)
            unavailable = DemoPartner()
            mismatch = DemoPartner()
            mismatch.confirm(replace(instruction, goods=1))
            for evidence in (unavailable, mismatch):
                _attempt(restored, instruction, evidence)
                if _pending(target) != 1 or _state(target) != before:
                    raise RuntimeError("Unsafe replay")
            _attempt(restored, instruction, partner)
            _attempt(restored, instruction, partner)
            after = _state(target)
            remaining = _pending(target)
            if remaining or after != expected or not after["balanced"]:
                raise RuntimeError("Reconciliation failed")
            with target.begin() as c:
                alerts = (
                    c.exec_driver_sql(
                        "SELECT reason FROM recovery_alert ORDER BY sequence"
                    )
                    .scalars()
                    .all()
                )
            return {
                "state": "reconciled",
                "before": before["state"],
                "after": after["state"],
                "queued_before": queued,
                "queued_after": remaining,
                "alerts": alerts,
                "partner_confirmations": int(
                    partner.lookup(instruction.id) == instruction
                ),
                "gated": queued == 1 and before["posted_legs"] == 0,
                "snapshot_ms": snapshot_ms,
                "restore_ms": restore_ms,
                "recovery_ms": round((perf_counter() - started) * 1000),
                **{
                    k: after[k]
                    for k in ("buyer", "seller", "carrier", "posted_legs", "balanced")
                },
            }

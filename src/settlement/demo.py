"""Run the complete fictional payment cycle in an isolated PostgreSQL schema."""

from datetime import UTC, datetime, timedelta

from db.transactions import sandbox
from db.transport import demo_grid
from src.allocation import allocate
from src.funding import Event, Funding, balance
from src.identity import Registry
from src.orders import Book, offers
from src.reserve import accounts, reserve
from src.settlement import DemoPartner, Settlement, install


def run():
    now = datetime(2026, 12, 26, 12, tzinfo=UTC)
    registry = Registry(lambda: now)
    registry.grant("demo", "buyer", "buyer", now + timedelta(days=1))
    token = registry.login("demo", "buyer")
    with sandbox() as db:
        install(db)
        with db.begin() as c:
            c.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1),('B',150,1)")
        partner = DemoPartner()
        funding = Funding(db, partner, lambda: now)
        for ref, account, channel, amount in [
            ("purchase", "buyer", "card", 300000),
            ("security", "A", "wire", 15000),
        ]:
            funding.expect(ref, account, channel, amount)
            event = Event(
                "event-" + ref, "op-" + ref, ref, account, channel, amount, now
            )
            if (
                funding.receive(event, partner) != "credited"
                or funding.receive(event, partner) != "duplicate"
            ):
                raise RuntimeError("Unexpected credit")
        book = Book("buyer")
        lines = allocate(offers(), 100, demo_grid(), now)
        proposal = book.propose(lines, 2350, now)
        plan = book.approve(proposal.id, "buyer", False, lines, now)
        eid = reserve(db, registry, token, "demo", plan, now)
        service = Settlement(db, registry, partner)

        def snapshot():
            with db.begin() as c:
                return [
                    balance(c, a)
                    for a in ("buyer", "A", "carrier", *accounts(eid, "A"))
                ]

        held = snapshot()
        service.receive(token, eid, "A")
        doc = service.invoice(token, eid, "A")
        if (
            doc.total != 253000
            or snapshot() != held
            or held != [47000, 0, 0, 253000, 15000]
        ):
            raise RuntimeError("Unexpected receipt")
        service.accept(token, eid, "A", doc.total)
        request = service.authorize(token, eid, "A", doc.total)
        if service.reconcile(request.id) != "pending":
            raise RuntimeError("Premature release")
        partner.confirm(request)
        for _ in range(2):
            if service.reconcile(request.id) != "paid":
                raise RuntimeError("Unexpected settlement")
        final = snapshot()
        if final != [47000, 250000, 18000, 0, 0]:
            raise RuntimeError("Reconciliation failed")
        return held, final


if __name__ == "__main__":
    print("buyer | seller A | carrier | buyer hold | seller guarantee (millimes)")
    for row in run():
        print(" | ".join(map(str, row)))

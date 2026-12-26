"""Private views and server-owned actions for the single, fictional demo order."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import text

from db.transport import demo_grid
from src import delivery, disputes, documents, recall
from src.allocation import allocate
from src.funding import balance, move
from src.identity import Registry
from src.orders import Book, offers
from src.reserve import reserve
from src.settlement import DemoPartner, Settlement

PERMISSIONS = {
    "buyer": {"receive", "accept", "pay", "dispute", "message", "appeal"},
    "A": {"message", "offer", "appeal"},
    "B": {"message", "offer", "appeal"},
    "courier": {"dispatch", "arrival", "refusal", "return", "absence"},
    "admin": {"decide", "recall"},
}


class Demo:
    def __init__(self, db):
        self.db = db
        self.registry = Registry(lambda: datetime.now(UTC))
        self.tokens = {}
        self.cases = {}
        self.prices = {o.lot: o.base for o in offers()}
        for module in (delivery, disputes, documents, recall):
            module.install(db)
        now = self.registry.clock()
        for role in PERMISSIONS:
            self.registry.grant(
                role,
                role,
                "buyer" if role == "buyer" else "professional",
                now + timedelta(days=1),
            )
            self.tokens[role] = self.registry.login(role, role)
        with db.begin() as conn:
            conn.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1),('B',150,1)")
            for account, amount in [("buyer", 1000000), ("A", 21000), ("B", 8000)]:
                move(conn, "demo-" + account, "demo:source", account, amount)
        book = Book("buyer")
        self.grid = demo_grid()
        lines = allocate(offers(), 250, self.grid, now)
        plan = book.approve(
            book.propose(lines, None, now).id, "buyer", True, lines, now
        )
        self.eid = reserve(db, self.registry, self.tokens["buyer"], "order", plan, now)
        self.lines = {l.lot: l for l in lines}
        self.partner = DemoPartner()
        self.payment = Settlement(db, self.registry, self.partner)
        self.vault = documents.Vault(db, self.registry, documents.Vault.new_key())
        self.delivery = delivery.Delivery(db, self.registry)
        for lot in self.lines:
            self.delivery.assign(self.eid, lot, "courier", 2, 8)
        self.disputes = disputes.Disputes(db, self.registry, admins={"admin"})
        self.recall = recall.Recall(db, self.registry, admins={"admin"})

    def token(self, role):
        token = self.tokens[role]
        if self.registry.account(token, "feed") != role:
            raise PermissionError
        return token

    def snapshot(self):
        with self.db.begin() as c:
            return {
                r.lot_id: r
                for r in c.execute(
                    text("""
              SELECT h.lot_id,h.state,d.state AS trip
              FROM hold h JOIN delivery d USING(execution_id,lot_id)
              WHERE h.execution_id=:eid
            """),
                    {"eid": self.eid},
                )
            }

    def view(self, role):
        token = self.token(role)
        states = self.snapshot()
        with self.db.begin() as c:
            wallet = balance(c, role) if role in ("buyer", "A", "B") else None
        cards = []
        for lot, line in self.lines.items():
            if role in ("A", "B") and role != lot:
                continue
            row = states[lot]
            card = {
                "lot": lot,
                "qty": line.qty,
                "state": row.state,
                "trip": row.trip,
                "unit": line.unit,
                "outbound": line.outbound,
                "inbound": line.inbound,
                "total": line.total,
                "messages": [],
                "history": [],
                "invoice": None,
            }
            if role in ("buyer", lot):
                for piece in self.vault.thread(token, self.eid, lot):
                    if piece["kind"] == "invoice":
                        card["invoice"] = piece["id"]
                    elif piece["kind"] == "message":
                        content = self.vault.read(token, piece["id"]).decode()
                        card["messages"].append((piece["sender"] == role, content))
            if role != "courier" and lot in self.cases:
                card["history"] = self.disputes.history(token, self.cases[lot])
            if role == lot:
                card["price"] = self.prices[lot]
            cards.append(card)
        return {"role": role, "cards": cards, "wallet": wallet, "roles": PERMISSIONS}

    def act(self, role, kind, lot, value):
        token = self.token(role)
        if (
            kind not in PERMISSIONS[role]
            or lot not in self.lines
            or (role in ("A", "B") and role != lot)
        ):
            raise PermissionError
        line = self.lines[lot]
        row = self.snapshot()[lot]
        if row.state == "recalled":
            raise ValueError
        args = token, self.eid, lot
        if kind == "receive":
            if row.trip != "arrived":
                raise ValueError
            self.payment.receive(*args)
            self.vault.deliver(*args)
        elif kind == "accept":
            self.payment.accept(*args, line.total)
        elif kind == "pay":
            req = self.payment.authorize(*args, line.total)
            self.partner.confirm(req)
            if self.payment.reconcile(req.id) != "paid":
                raise ValueError
        elif kind == "message":
            if not value:
                raise ValueError
            self.vault.send(*args, uuid4().hex, "message", value)
        elif kind == "dispute":
            if not value or lot in self.cases:
                raise ValueError
            self.cases[lot] = self.disputes.open(*args, value)
        elif kind in ("decide", "appeal"):
            if not value or lot not in self.cases:
                raise ValueError
            case = self.cases[lot]
            if kind == "decide":
                if value not in ("seller", "buyer", "none"):
                    raise ValueError
                self.disputes.decide(
                    token, case, value, "demo-inspection-" + uuid4().hex
                )
            else:
                self.disputes.appeal(token, case, value)
        elif kind == "offer":
            if (
                not value.isascii()
                or not value.isdigit()
                or not 1 <= int(value) <= 1000000
            ):
                raise ValueError
            self.prices[lot] = int(value)
        elif kind == "recall":
            if not value:
                raise ValueError
            self.recall.issue(token, lot, "demo-recall-" + uuid4().hex)
        elif role == "courier":
            event = delivery.Event(
                uuid4().hex,
                kind,
                self.registry.clock(),
                "demo-" + uuid4().hex,
                line.qty,
                5,
            )
            self.delivery.record(*args, event)
        else:
            raise PermissionError

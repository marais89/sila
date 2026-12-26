"""Private, append-only dispute history. Decisions never initiate a debit."""

from uuid import uuid4

from sqlalchemy import text

from src.reserve import LOCK
from src.settlement import install as install_payments


def install(db):
    install_payments(db)
    with db.begin() as c:
        c.exec_driver_sql("""
        CREATE TABLE IF NOT EXISTS dispute (
          id text PRIMARY KEY,execution_id text NOT NULL,lot_id text NOT NULL,
          UNIQUE(execution_id,lot_id), FOREIGN KEY(execution_id,lot_id) REFERENCES hold);
        CREATE TABLE IF NOT EXISTS dispute_event (
          seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
          case_id text NOT NULL REFERENCES dispute, actor text NOT NULL,
          kind text NOT NULL, responsible text, proof text NOT NULL, at timestamptz NOT NULL);
        CREATE OR REPLACE TRIGGER dispute_history BEFORE UPDATE OR DELETE ON dispute_event
          FOR EACH ROW EXECUTE FUNCTION immutable_record();
        CREATE OR REPLACE TRIGGER dispute_fixed BEFORE UPDATE OR DELETE ON dispute
          FOR EACH ROW EXECUTE FUNCTION immutable_record();
        """)


class Disputes:
    def __init__(self, db, registry, admins=("admin",)):
        self.db = db
        self.registry = registry
        self.admins = frozenset(admins)

    def _append(self, c, key, actor, kind, proof, responsible=None):
        if not isinstance(proof, str) or not proof.strip() or len(proof) > 500:
            raise ValueError("Evidence required")
        c.execute(
            text("""INSERT INTO dispute_event(case_id,actor,kind,proof,responsible,at)
        VALUES (:key,:actor,:kind,:proof,:responsible,:at)"""),
            {
                "key": key,
                "actor": actor,
                "kind": kind,
                "proof": proof,
                "responsible": responsible,
                "at": self.registry.clock(),
            },
        )

    def open(self, token, eid, lot, proof):
        with self.db.begin() as c:
            c.exec_driver_sql(LOCK)
            actor = self.registry.account(token, "buy")
            args = {"eid": eid, "lot": lot, "buyer": actor, "key": uuid4().hex}
            state = c.execute(
                text(
                    "SELECT state FROM hold WHERE execution_id=:eid AND lot_id=:lot AND buyer=:buyer FOR UPDATE"
                ),
                args,
            ).scalar()
            if state is None:
                raise PermissionError
            if state not in ("received", "compliant", "requested", "review"):
                raise ValueError("Not contestable")
            c.execute(text("INSERT INTO dispute VALUES (:key,:eid,:lot)"), args)
            self._append(c, args["key"], actor, "opened", proof)
            c.execute(
                text(
                    "UPDATE hold SET state='disputed' WHERE execution_id=:eid AND lot_id=:lot"
                ),
                args,
            )
            return args["key"]

    def _case(self, c, token, key):
        actor = self.registry.account(token, "feed")
        row = c.execute(
            text("""SELECT h.buyer,h.seller,h.state FROM dispute d JOIN hold h
             USING(execution_id,lot_id) WHERE d.id=:key"""),
            {"key": key},
        ).first()
        if not row or actor not in self.admins and actor not in (row.buyer, row.seller):
            raise PermissionError
        return actor, row

    def _change(self, token, key, proof, decision):
        with self.db.begin() as c:
            c.exec_driver_sql(LOCK)
            actor, row = self._case(c, token, key)
            if row.state != "disputed":
                raise ValueError("Frozen")
            last = c.execute(
                text(
                    "SELECT kind FROM dispute_event WHERE case_id=:key ORDER BY seq DESC LIMIT 1"
                ),
                {"key": key},
            ).scalar_one()
            if decision is None:
                if actor not in (row.buyer, row.seller):
                    raise PermissionError
                if last != "decided":
                    raise ValueError("Decision required")
                kind = "appealed"
            else:
                if actor not in self.admins or actor in (row.buyer, row.seller):
                    raise PermissionError
                if last not in ("opened", "appealed"):
                    raise ValueError("Appeal required")
                kind = "decided"
            self._append(c, key, actor, kind, proof, decision)

    def decide(self, token, case_id, responsible, proof):
        if responsible not in ("seller", "buyer", "none"):
            raise ValueError("Invalid party")
        self._change(token, case_id, proof, responsible)

    def appeal(self, token, case_id, proof):
        self._change(token, case_id, proof, None)

    def history(self, token, case_id):
        with self.db.begin() as c:
            self._case(c, token, case_id)
            return [
                dict(row)
                for row in c.execute(
                    text(
                        "SELECT kind,actor,proof,responsible,at FROM dispute_event WHERE case_id=:key ORDER BY seq"
                    ),
                    {"key": case_id},
                ).mappings()
            ]

    def score_delta(self, seller):
        with self.db.begin() as c:
            return -c.execute(
                text("""SELECT count(*) FROM (
            SELECT DISTINCT ON (case_id) responsible FROM dispute_event e
            JOIN dispute d ON d.id=e.case_id JOIN hold h USING(execution_id,lot_id)
            WHERE h.seller=:seller AND e.kind='decided' ORDER BY case_id,seq DESC
            ) latest WHERE responsible='seller'"""),
                {"seller": seller},
            ).scalar_one()

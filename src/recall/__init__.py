"""Lot isolation and internal notices. No transport instruction is issued."""

from sqlalchemy import text

from src.reserve import LOCK
from src.reserve import install as install_reserve


def install(db):
    install_reserve(db)
    with db.begin() as c:
        c.exec_driver_sql("""
        CREATE TABLE IF NOT EXISTS recall(
          lot_id text PRIMARY KEY REFERENCES stock,reference text UNIQUE NOT NULL,
          actor text NOT NULL,at_time timestamptz NOT NULL,isolated_qty bigint NOT NULL);
        CREATE TABLE IF NOT EXISTS isolation_notice(
          execution_id text NOT NULL, lot_id text NOT NULL REFERENCES recall,
          PRIMARY KEY(execution_id,lot_id), FOREIGN KEY(execution_id,lot_id) REFERENCES hold);
        CREATE OR REPLACE FUNCTION prevent_release() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF NEW.qty>0 AND EXISTS(SELECT 1 FROM recall WHERE lot_id=NEW.lot_id)
          THEN RAISE EXCEPTION 'Lot isolated'; END IF;
          RETURN NEW;
        END $$;
        CREATE OR REPLACE TRIGGER isolated_stock BEFORE UPDATE ON stock
          FOR EACH ROW EXECUTE FUNCTION prevent_release();
        CREATE OR REPLACE TRIGGER fixed_recall BEFORE UPDATE OR DELETE ON recall
          FOR EACH ROW EXECUTE FUNCTION immutable_record();
        """)


class Recall:
    def __init__(self, db, registry, admins=("admin",)):
        self.db = db
        self.registry = registry
        self.admins = frozenset(admins)

    def issue(self, token, lot, reference):
        with self.db.begin() as c:
            c.exec_driver_sql(LOCK)
            actor = self.registry.account(token, "feed")
            if actor not in self.admins:
                raise PermissionError
            if (
                not isinstance(reference, str)
                or not reference.strip()
                or len(reference) > 128
            ):
                raise ValueError("Invalid reference")
            args = {
                "lot": lot,
                "ref": reference,
                "actor": actor,
                "now": self.registry.clock(),
            }
            qty = c.execute(
                text("SELECT qty FROM stock WHERE lot_id=:lot FOR UPDATE"), args
            ).scalar()
            if qty is None:
                raise ValueError("Unknown lot")
            existing = c.execute(
                text(
                    "SELECT reference,lot_id FROM recall WHERE lot_id=:lot OR reference=:ref"
                ),
                args,
            ).all()
            if existing and existing != [(reference, lot)]:
                raise ValueError("Conflicting recall")
            if not existing:
                c.execute(
                    text("INSERT INTO recall VALUES (:lot,:ref,:actor,:now,:qty)"),
                    {**args, "qty": qty},
                )
                c.execute(
                    text("UPDATE stock SET qty=0,version=version+1 WHERE lot_id=:lot"),
                    args,
                )
                c.execute(
                    text("""INSERT INTO isolation_notice SELECT execution_id,lot_id FROM hold
                WHERE lot_id=:lot AND state<>'cancelled'"""),
                    args,
                )
                c.execute(
                    text("""UPDATE hold SET state='recalled' WHERE lot_id=:lot
                AND state NOT IN ('paid','returned','cancelled')"""),
                    args,
                )
                if c.exec_driver_sql("SELECT to_regclass('delivery')").scalar():
                    c.execute(
                        text("UPDATE delivery SET state='isolated' WHERE lot_id=:lot"),
                        args,
                    )
            return c.execute(
                text("SELECT count(*) FROM isolation_notice WHERE lot_id=:lot"), args
            ).scalar_one()

    def notices(self, token):
        with self.db.begin() as c:
            actor = self.registry.account(token, "feed")
            return [
                dict(row)
                for row in c.execute(
                    text("""
                SELECT n.lot_id AS lot,r.reference,n.execution_id,false AS physical_return,
                    'safety_review' AS status
                FROM isolation_notice n JOIN recall r USING(lot_id)
                JOIN hold h USING(execution_id,lot_id)
                WHERE :admin OR h.buyer=:actor OR h.seller=:actor
                ORDER BY n.execution_id,n.lot_id"""),
                    {"admin": actor in self.admins, "actor": actor},
                ).mappings()
            ]

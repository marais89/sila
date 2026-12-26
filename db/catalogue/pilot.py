"""Transactional Alembic runner and synthetic fixtures for the catalogue pilot."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext

NOW = datetime(2026, 12, 25, 9, tzinfo=UTC)
HIDDEN_IDS = {
    "draft": 201,
    "suspended": 202,
    "recalled": 203,
    "empty": 204,
    "expired": 205,
    "document_expired": 206,
}
REVISIONS = ("base", "001", "002", "003", "004")


def _guard(conn):
    schema = conn.info.get("pilot_schema")
    if (
        not schema
        or not conn.in_transaction()
        or tuple(
            conn.exec_driver_sql(
                "SELECT current_database(), current_user, current_schema(), current_setting('search_path')"
            ).one()
        )
        != ("sila_test", "sila_test", schema, schema)
    ):
        raise RuntimeError("An isolated sila_test transaction is required")
    return schema


@contextmanager
def isolated(engine):
    """Own a new schema until the transaction rolls back, even on failure."""
    schema = "sila_pilot_" + uuid4().hex
    with engine.connect() as conn:
        tx = conn.begin()
        try:
            if tuple(
                conn.exec_driver_sql("SELECT current_database(), current_user").one()
            ) != ("sila_test", "sila_test"):
                raise RuntimeError("Only sila_test is allowed")
            conn.execute(sa.schema.CreateSchema(schema))
            conn.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
            conn.info["pilot_schema"] = schema
            _guard(conn)
            yield conn
        finally:
            conn.info.pop("pilot_schema", None)
            tx.rollback()
            if sa.inspect(conn).has_schema(schema):
                raise RuntimeError("Rollback failed")


def migrate(conn, revision):
    """Move through the pilot's linear revisions without touching public."""
    schema = _guard(conn)
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent.resolve()))
    config.attributes["connection"] = conn
    context = MigrationContext.configure(conn, opts={"version_table_schema": schema})
    current = context.get_current_revision() or "base"
    target = REVISIONS[-1] if revision == "head" else revision
    if current != target:
        action = (
            command.upgrade
            if REVISIONS.index(target) > REVISIONS.index(current)
            else command.downgrade
        )
        action(config, target)


def seed(conn):
    """Populate an empty pilot schema. Evidence bytes are placeholders only."""
    _guard(conn)
    conn.exec_driver_sql("""
        INSERT INTO compte SELECT n,md5('test-account-'||n)::uuid,'ACTIF' FROM generate_series(1,5) n;
        INSERT INTO acteur VALUES (1,'PRO',true),(2,'PRO',true),(3,'PARTICULIER',false),
          (4,'PRO',true),(5,'PRO',true);
        INSERT INTO adresse VALUES (1,1,'Korba','dummy','test'),(2,2,'Mornag','dummy','test');
        INSERT INTO fichier_prive SELECT md5('proof-'||n)::uuid,'dummy','image/jpeg','test',
          decode(repeat('00',32),'hex') FROM generate_series(1,2) n;
        INSERT INTO famille VALUES (1,'vegetables','Légumes','خضروات'),(2,'oils','Huiles','زيوت');
        INSERT INTO produit VALUES
          (501,1,'tomato','Tomate ronde','طماطم مستديرة','kg',10,'Caisse de 10 kg','صندوق 10 كغ'),
          (502,2,'olive','Huile d’olive','زيت زيتون','L',5,'Bidon de 5 L','عبوة 5 لترات');
    """)
    tomorrow = NOW + timedelta(days=1)
    for n, role in enumerate(("VENTE", "VENTE", "ACHAT", "CONTROLE", "VENTE"), 1):
        conn.execute(
            sa.text("INSERT INTO habilitation VALUES (:n,:n,:role,:until,false)"),
            {"n": n, "role": role, "until": NOW if n == 5 else tomorrow},
        )
    for n in (101, 102, 103, 104, *HIDDEN_IDS.values()):
        oil = n == 103
        seller = 2 if n == 102 else 1
        stock = {101: 200, 102: 150, 103: 40}.get(n, 100)
        fields = {
            "n": n,
            "seller": seller,
            "product": 502 if oil else 501,
            "until": NOW if n == 206 else tomorrow,
            "origin": "Mornag" if seller == 2 else "Korba",
            "code": f"TEST-{n}",
            "quality": "virgin" if oil else ("II" if n == 104 else "I"),
            "size": None if oil else "M",
            "weight": 4800 if oil else 10500,
            "expiry": NOW if n == 205 else NOW + timedelta(days=2),
            "step": 5 if oil else 10,
            "stock": stock,
            "left": 0 if n == 204 else stock,
            "state": {201: "BROUILLON", 202: "SUSPENDU", 203: "RAPPELE"}.get(
                n, "OUVERT"
            ),
            "price": {101: 2500, 102: 2400, 103: 12000}.get(n, 2000),
            "floor": {101: 2350, 102: 2250}.get(n, 0),
        }
        conn.execute(
            sa.text("""INSERT INTO autorisation VALUES
            (:n,:seller,:product,'TEST','PRO','STANDARD',md5('proof-1')::uuid,:until,4,false)"""),
            fields,
        )
        conn.execute(
            sa.text("""INSERT INTO lot VALUES
            (:n,:seller,:product,:n,:seller,:origin,:code,:quality,:size,:weight,:expiry,
             :step,:stock,:left,:state,1)"""),
            fields,
        )
        conn.execute(
            sa.text("INSERT INTO offre VALUES (:n,:n,1,:price,:floor,true)"), fields
        )
    conn.exec_driver_sql("""
        INSERT INTO media VALUES (md5('media')::uuid,101,md5('proof-2')::uuid,'QUARANTAINE');
        INSERT INTO palier VALUES (101,50,400),(101,100,800)
    """)
    for table in (
        "compte",
        "acteur",
        "adresse",
        "famille",
        "produit",
        "autorisation",
        "lot",
        "offre",
    ):
        conn.exec_driver_sql(
            f"SELECT setval(pg_get_serial_sequence('{table}','id'),max(id)) FROM {table}"
        )


def visible_ids(conn, now):
    """Check eligibility at the time of the read. Return no private data."""
    _guard(conn)
    return (
        conn.execute(
            sa.text("""
        SELECT l.id FROM lot l
        JOIN acteur a ON a.id=l.vendeur_id
        JOIN autorisation u ON u.id=l.autorisation_id
        JOIN offre o ON o.lot_id=l.id AND o.active
        WHERE l.etat='OUVERT' AND l.disponible>=l.pas AND l.fin>:now
          AND a.profil='PRO' AND a.verifie AND NOT u.suspendue AND u.valide_jusqua>:now
          AND EXISTS (SELECT 1 FROM habilitation h JOIN compte c ON c.id=h.compte_id
                      WHERE h.acteur_id=a.id AND h.fonction='VENTE' AND h.fin>:now
                        AND NOT h.suspendue AND c.etat='ACTIF')
        ORDER BY l.id
    """),
            {"now": now},
        )
        .scalars()
        .all()
    )

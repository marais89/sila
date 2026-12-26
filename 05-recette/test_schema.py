"""Essai isolé en base vierge. Tous les objets de cet essai sont annulés."""

import os
from pathlib import Path

import psycopg


def test_schema():
    dsn = os.environ["TEST_DATABASE_URL"].replace("postgresql+psycopg:", "postgresql:")
    ddl = Path(__file__).resolve().parents[1] / "03-donnees" / "schema.sql"
    with psycopg.connect(dsn) as c:
        try:
            c.execute(ddl.read_text(encoding="utf-8"))
            assert c.execute(
                """INSERT INTO fichier_prive (id, contenu_chiffre, type_mime, version_cle, empreinte)
                VALUES (gen_random_uuid(), %s, 'image/jpeg', 'simulation', %s)
                RETURNING octet_length(contenu_chiffre)""",
                (b"simulation", b"x" * 32),
            ).fetchone() == (10,)
        finally:
            c.rollback()


def test_dernier_stock_et_contraintes():
    import pytest

    dsn = os.environ["TEST_DATABASE_URL"].replace("postgresql+psycopg:", "postgresql:")
    ddl = Path(__file__).resolve().parents[1] / "03-donnees" / "schema.sql"
    with psycopg.connect(dsn) as c:
        try:
            c.execute(ddl.read_text(encoding="utf-8"))
            c.execute("""INSERT INTO acteur(id,profil) VALUES(1,'PRO');
                      INSERT INTO famille(id,libelle) VALUES(1,'Légumes');
                      INSERT INTO produit(id,famille_id,nom,unite,pas) VALUES(1,1,'Tomate','kg',10);
                      INSERT INTO lot(id,vendeur_id,produit_id,origine,code,stock_initial,disponible,fin)
                      VALUES(1,1,1,'Nabeul','A',200,200,now()+interval '1 day');""")
            sql = """UPDATE lot SET disponible=disponible-150
                     WHERE id=1 AND disponible>=150 RETURNING disponible"""
            assert c.execute(sql).fetchone() == (50,)
            assert c.execute(sql).fetchone() is None
            with pytest.raises(psycopg.errors.CheckViolation), c.transaction():
                c.execute("UPDATE lot SET disponible=-1 WHERE id=1")
            with pytest.raises(psycopg.errors.CheckViolation), c.transaction():
                c.execute("""INSERT INTO offre(lot_id,version,base,plancher,mode)
                             VALUES(1,1,2500,2600,'FIXE')""")
            with pytest.raises(psycopg.errors.CheckViolation), c.transaction():
                c.execute("""INSERT INTO ordre(acheteur_id,produit_id,quantite,type_ordre,limite,expire,cle)
                             VALUES(1,1,100,'LIMITE',NULL,now()+interval '1 day',gen_random_uuid())""")
        finally:
            c.rollback()


def test_deux_acheteurs_sur_200_kg():
    """Deux connexions réelles sur une table de test jetable au nom aléatoire."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from uuid import uuid4

    from psycopg import sql

    dsn = os.environ["TEST_DATABASE_URL"].replace("postgresql+psycopg:", "postgresql:")
    nom = sql.Identifier("essai_sila_" + uuid4().hex)
    barriere = Barrier(2, timeout=10)
    requete = (
        Path(__file__).resolve().parents[1] / "03-donnees" / "reserver-stock.sql"
    ).read_text()

    def acheteur():
        with psycopg.connect(dsn) as c:
            c.execute("SET LOCAL statement_timeout = '8s'")
            barriere.wait()
            return c.execute(
                sql.SQL(requete).format(lot=nom), {"q": 150, "id": 1}
            ).fetchone()

    with psycopg.connect(dsn, autocommit=True) as db:
        db.execute(
            sql.SQL(
                "CREATE TABLE {}(id int PRIMARY KEY, disponible int CHECK(disponible>=0))"
            ).format(nom)
        )
        try:
            db.execute(sql.SQL("INSERT INTO {} VALUES(1,200)").format(nom))
            with ThreadPoolExecutor(max_workers=2) as pool:
                acheteurs = [pool.submit(acheteur) for _ in range(2)]
                resultats = [a.result(timeout=15) for a in acheteurs]
            assert resultats.count((50,)) == 1 and resultats.count(None) == 1
            assert db.execute(
                sql.SQL("SELECT disponible FROM {}").format(nom)
            ).fetchone() == (50,)
        finally:
            db.execute(sql.SQL("DROP TABLE {}").format(nom))

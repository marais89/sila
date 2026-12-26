"""Close a cohort of pilot orders executed on one Tunis calendar day."""

from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

from sqlalchemy import text

from src.reserve import LOCK, accounts

HEADER = "Vendeur;Kg exécutés;Brut produit TND;Aller TND;Retour réalisé TND;Réservé TND;Restitué TND;Dépense acheteur TND;Part vendeur TND;Versé vendeur TND;Transport dû TND;Écart TND"


def _record(c, row):
    if row.state not in ("paid", "returned"):
        raise ValueError("Unsettled order")
    held, guaranteed = accounts(row.execution_id, row.lot_id)
    gross = row.goods + row.outbound
    returned = row.state == "returned"
    back = row.inbound if returned else 0
    share = row.guarantee if returned else 0
    buyer_share = (row.outbound + back) // 2 if returned else 0
    refund = gross - buyer_share if returned else 0
    product = 0 if returned else row.goods
    freight = back + row.outbound
    flows = Counter()
    for leg in c.execute(
        text("""SELECT debit,credit,amount FROM transfer
        WHERE execution_id=:id AND (debit IN (:h,:g) OR credit IN (:h,:g))"""),
        {"id": row.execution_id, "h": held, "g": guaranteed},
    ):
        flows[leg.debit, leg.credit] += leg.amount
    expected = Counter(
        {(row.buyer, held): gross, (row.seller, guaranteed): row.guarantee}
    )
    if returned:
        expected[held, row.buyer] = refund
        expected[held, "carrier"] = buyer_share
        expected[guaranteed, "carrier"] = share
    else:
        expected[held, row.seller] = product
        expected[held, "carrier"] = row.outbound
        expected[guaranteed, row.seller] = row.guarantee
    diff = gross - refund + share - product - freight
    if flows != expected or diff or row.amount != gross:
        raise ValueError("Ledger mismatch")
    return [
        row.qty,
        row.goods,
        row.outbound,
        back,
        gross,
        refund,
        gross - refund,
        share,
        product,
        freight,
        diff,
    ]


def _line(name, values):
    return ";".join(
        [name, str(values[0]), *(f"{v // 1000},{v % 1000:03d}" for v in values[1:])]
    )


def close_day(db, day, directory, *, interrupt=False):
    """Atomically publish a deterministic revision, retrying an interrupted export."""
    root = Path(directory)
    root.mkdir(exist_ok=True, parents=True)
    with db.begin() as c:
        c.exec_driver_sql(LOCK)
        c.exec_driver_sql("""CREATE TABLE IF NOT EXISTS daily_close(
            day date NOT NULL,version integer NOT NULL,body text NOT NULL,
            PRIMARY KEY(day,version))""")
        rows = c.execute(
            text("""SELECT h.*,r.qty,r.amount FROM hold h JOIN reservation r
          USING(execution_id,lot_id) WHERE (h.created_at AT TIME ZONE 'Africa/Tunis')::date=:day
          AND h.state<>'cancelled' ORDER BY seller,execution_id,lot_id"""),
            {"day": day},
        ).all()
        if not rows:
            raise ValueError("No executed lines")
        groups = {}
        for row in rows:
            previous = groups.get(row.seller, [0] * 11)
            groups[row.seller] = [
                a + b for a, b in zip(previous, _record(c, row), strict=True)
            ]
        total = [sum(column) for column in zip(*groups.values(), strict=True)]
        body = (
            "\n".join(
                [
                    HEADER,
                    *(_line(k, v) for k, v in groups.items()),
                    _line("TOTAL", total),
                ]
            )
            + "\n"
        )
        last = c.execute(
            text(
                "SELECT version,body FROM daily_close WHERE day=:day ORDER BY version DESC LIMIT 1"
            ),
            {"day": day},
        ).first()
        version = last.version if last else 0
        if not last or last.body != body:
            version += 1
            c.execute(
                text("INSERT INTO daily_close VALUES (:day,:v,:body)"),
                {"day": day, "v": version, "body": body},
            )
        path = root / f"cloture-{day.isoformat()}-v{version}.csv"
        data = body.encode("utf-8-sig")
        if path.exists():
            if path.read_bytes() != data:
                raise ValueError("Conflicting export")
        else:
            with NamedTemporaryFile(dir=root, delete=False) as f:
                f.write(data)
            Path(f.name).replace(path)
        if interrupt:
            raise InterruptedError("Interrupted after file publication")
        return path

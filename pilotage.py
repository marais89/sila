"""Validate the Sila plan offline. Explicit --publish uses only the local board."""
import csv
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
DOC = ROOT / "docs"
URL = "http://127.0.0.1:8765/api"


def api(**payload):
    request = Request(URL, json.dumps(payload).encode() if payload else None,
                      {"Content-Type":"application/json"})
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def lines(name):
    return (DOC/name).read_text("utf-8-sig").splitlines()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def build():
    with (ROOT.parent/"05-recette/recette.csv").open(encoding="utf-8-sig") as src:
        cases = {r["Cas"]:r for r in csv.DictReader(src, delimiter=";")}
    result, mapped = {}, {}
    reports = lines("revues.txt")
    check(len(reports)==9,"revues")
    for line in lines("plan.txt"):
        code,role,title,path,pages,deps,criteria,*extra = line.split("|")
        check(code==f"{len(result):02}",code)
        check(deps=="-" or all(x in result for x in deps.split(",")),deps)
        n = int(code)
        stage = 0 if n<10 else 1 if n<22 else 2 if n<30 else 3 if n<34 else 4
        priority = "P0" if n<20 or n==30 else "P1"
        key = "SILA-"+code
        notes = [f"Étape {stage} · {priority} · Dossier v0.1 p. {pages}",
                 "Prérequis — "+("aucun" if deps=="-" else ", ".join("SILA-"+d for d in deps.split(","))),
                 "Critères de sortie",criteria]
        if n<9:
            notes.append("Revue préparatoire. Les prérequis sont à confirmer avant visa.")
        if n==11:
            notes.append("ACC-01, ACC-02, CAT-01, PRX-01 · voir docs/demarrage.md")
        for case in extra[0].split() if extra else []:
            check(case not in mapped,case)
            mapped[case]=key
            row=cases[case]
            notes.append(case+" · "+row["Précondition et action"]+" → "+row["Résultat attendu"])
        result[code]=dict(title=f"{key} · {priority} · {title}",resource=path,agent=role,
                          notes="\n".join(notes),report=reports[n] if n<9 else "")
    check(len(cases)==35 and mapped.keys()==cases.keys(),"couverture")
    check(len(result)==44 and len({t["resource"] for t in result.values()})==44,"périmètres")
    print("44 tickets, 35 cas rattachés, dépendances sans cycle.")
    return result,mapped


def sync(plan,publish):
    board=api()
    check(not board["paused"] and not board["running"],"Tableau indisponible")
    index={}
    for t in board["tickets"]:
        if t["title"].startswith("SILA-"):
            code=t["title"][5:7]
            check(code not in index and code in plan and t["title"]==plan[code]["title"],"Collision "+code)
            index[code]=t
    for code,entry in plan.items():
        check(entry["agent"] in board["roles"],entry["agent"])
        key=index.get(code)
        if key is None:
            check(publish,"Ticket manquant "+code)
            key=api(action="create",**{k:v for k,v in entry.items() if k!="report"})
        check(key["notes"]==entry["notes"] and key["resource"]==entry["resource"],code)
        if publish and entry["report"] and key["version"]==1:
            key=api(action="update",**dict(key,stage="Analyse"))
        if publish and entry["report"] and key["version"]==2 and key["stage"]=="Analyse" and key["agent"]==entry["agent"]:
            key=api(action="report",body=entry["report"],**key)
        index[code]=key
    state=api()
    for code,t in index.items():
        report=plan[code]["report"]
        if report:
            check(any(e["ticket"]==t["id"] and e["agent"]==plan[code]["agent"] and e["kind"]=="report"
                      and e["body"]==report for e in state["events"]),code)
    print("Kanban vérifié",len(index),"tickets, neuf rapports, IDs",min(t["id"] for t in index.values()),max(t["id"] for t in index.values()))
    return index


if __name__=="__main__":
    plan,mapping=build()
    if "--publish" in sys.argv or "--verify" in sys.argv:
        tickets=sync(plan,"--publish" in sys.argv)
        if "--publish" in sys.argv:
            table=["# Correspondance Kanban et recette · plan initial","",
                   "| Tableau | Référence | Agent | Objectif | Cas principal |","|---|---|---|---|---|"]
            for code,t in tickets.items():
                ref="SILA-"+code
                cases=", ".join(k for k,v in mapping.items() if v==ref)
                table.append(f"| #{t['id']:03} | {ref} | {t['agent']} | {t['title'].split(' · ')[-1]} | {cases} |")
            (DOC/"tickets.md").write_text("\n".join(table)+"\n",encoding="utf-8")


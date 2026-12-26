"""Run a deduplicated acceptance selection, or the full local test suite."""

import argparse
import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
MATRIX = Path(__file__).with_name("matrix.csv")


def mapping():
    with MATRIX.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file, delimiter=";"))
    result = {r["Cas"]: r["Test"] for r in rows}
    if len(result) != 35 or len(rows) != 35:
        raise ValueError("Expected 35 distinct scenarios")
    return result


def verify(report, required):
    tests = ElementTree.parse(report).findall(".//testcase")
    if not tests or any(
        any(c.find(k) is not None for k in ("skipped", "failure", "error"))
        for c in tests
    ):
        raise ValueError("Incomplete campaign")
    actual = {(c.attrib["classname"], c.attrib["name"].split("[")[0]) for c in tests}
    for code, node in required.items():
        path, name = node.split("::")
        if (path.removesuffix(".py").replace("/", "."), name) not in actual:
            raise ValueError("Missing proof: " + code)
    return len(tests)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode", choices=("fast", "sprint", "full"), nargs="?", default="fast"
    )
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    output = (args.out or Path(tempfile.mkdtemp(prefix="sila-"))).resolve()
    output.mkdir(exist_ok=True, parents=True)
    print(output, flush=True)
    selected = mapping()
    env = dict(os.environ, SILA_ACCOUNTS_UI="1")
    if args.mode == "fast":
        groups = [
            [
                "src/delivery/test_return.py",
                "src/orders",
                "src/allocation",
                "src/index",
                "src/identity",
                "db/transport/test_transport.py",
                "tests/release/test_verify.py",
            ]
        ]
    elif args.mode == "sprint":
        groups = [
            list(dict.fromkeys(selected.values()))
            + [
                "web/accounts/test_accounts.py",
                "src/delivery/test_return.py",
                "tests/release/test_verify.py",
            ]
        ]
    else:
        groups = [
            [
                "src",
                "tests/pilot",
                "tests/release",
                "db/transactions",
                "db/transport",
                "web",
                "audits/pilote",
                "infra/recovery",
            ],
            ["db/catalogue"],
            ["tests/acceptance"],
        ]
    for i, group in enumerate(groups):
        xml = output / f"{args.mode}-{i}.xml"
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-q",
                "--tb=short",
                "--durations=5",
                "-p",
                "no:cacheprovider",
                f"--junitxml={xml}",
                *group,
            ],
            cwd=ROOT,
            env=env,
            check=True,
        )
        n = verify(xml, selected if i == 0 and args.mode != "fast" else {})
        print(f"{n} passed: {xml}")


if __name__ == "__main__":
    main()

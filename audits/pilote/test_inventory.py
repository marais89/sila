"""Reconcile the pinned environment and screen pilot source files locally."""

import re
from importlib.metadata import version
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[2]


def test_installed_dependencies():
    lock = ROOT / "infra/local/requirements.txt"
    expected = set()
    for line in lock.read_text(encoding="utf-8-sig").splitlines():
        if not line or line.startswith("#"):
            continue
        req = Requirement(line)
        name = canonicalize_name(req.name)
        assert name not in expected
        assert len(req.specifier) == 1
        assert next(iter(req.specifier)).operator == "=="
        assert version(name) in req.specifier
        expected.add(name)
    assert expected


def test_public_source_inventory():
    """Include new files awaiting Git staging. Never echo a matching value."""
    roots = ("src", "web", "tests", "db", "audits/pilote")
    keys = re.compile(
        rb"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|"
        rb"postgres(?:ql)?(?:\+psycopg)?://[^:@\s]+:[^@\s]+@|"
        rb"gh[pousr]_[A-Za-z0-9]{36}|AKIA[A-Z0-9]{16}"
    )
    count = 0
    for name in roots:
        for path in (ROOT / name).rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            assert path.resolve().is_relative_to(ROOT)
            assert path.name not in {"admin.pass", "pgpass.conf", ".env"}
            if path.suffix in {".py", ".sql", ".html", ".js", ".css", ".json", ".md"}:
                count += 1
                if keys.search(path.read_bytes()):
                    raise AssertionError(f"Check file {path.relative_to(ROOT)}")
    assert count > 0

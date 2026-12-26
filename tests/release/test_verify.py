import pytest
from verify import mapping, verify


def test_matrix():
    assert len(mapping()) == 35
    assert mapping()["RET-01"].startswith("src/delivery/test_route.py")


@pytest.mark.parametrize("bad", ["<skipped/>", "<failure/>", "<error/>"])
def test_failed_or_missing_evidence(tmp_path, bad):
    path = tmp_path / "report.xml"
    node = mapping()["RET-01"]
    for module, detail in [("test_route", bad), ("test_return", "")]:
        path.write_text(
            f'<testsuite><testcase classname="src.delivery.{module}" name="test_ret01">{detail}</testcase></testsuite>',
            encoding="utf-8",
        )
        with pytest.raises(ValueError):
            verify(path, {"RET-01": node})

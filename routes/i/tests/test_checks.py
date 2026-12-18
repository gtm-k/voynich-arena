"""The final command must refuse bad evidence before it loads the manuscript."""
import json
from pathlib import Path

import pytest

from routes.i import run
from routes.i.checks import checks, require_checks


def test_all_reference_checks() -> None:
    receipt = checks()
    assert receipt["passed"] is True
    assert list(receipt["checks"]) == ["1", "2", "3", "4"]
    assert all(c["passed"] for c in receipt["checks"].values())
    assert receipt["checks"]["4"]["validation"]["p2"]["reduction"] < 0


@pytest.mark.parametrize("fault", ["missing", "failed", "incomplete", "stale", "truncated", "altered"])
def test_refusal_before_loading(fault: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "checks.json"
    receipt = checks()
    path.write_text(json.dumps(receipt), encoding="utf-8")
    require_checks(path)
    if fault == "missing":
        path.unlink()
    elif fault == "truncated":
        path.write_text("{", encoding="utf-8")
    else:
        if fault == "failed":
            receipt["checks"]["2"]["passed"] = False
        elif fault == "incomplete":
            del receipt["checks"]["3"]
        elif fault == "stale":
            receipt["code_sha256"] = "0" * 64
        elif fault == "altered":
            receipt["checks"]["4"]["validation"]["p1"]["auc"] = 1
        path.write_text(json.dumps(receipt), encoding="utf-8")
    monkeypatch.setattr(run, "layout", lambda: pytest.fail("loaded before checks"))
    with pytest.raises(ValueError, match="checks.json"):
        run.execute(tmp_path)
    assert not (tmp_path / "findings.md").exists()

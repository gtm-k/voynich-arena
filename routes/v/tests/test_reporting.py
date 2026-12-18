"""Counterexamples for descriptive leakage, screened controls and pilot freeze."""

from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from arena.core.files import sha256
from routes.v import build, grading, pipeline, scoring, stats
from routes.v.design import Row


def test_small_pairs_cannot_hide_shortcut() -> None:
    groups, cards, sites = [], {}, {}
    for i in range(64):
        group = [f"a{i}", f"b{i}"]
        groups.append(group)
        for arm, k in enumerate(group):
            im = Image.new("L", (240, 100), 255)
            # 47/60 in order on primary, all four descriptive reversed. Keep other dimensions the same.
            width = 60 if arm == (i < 47) else 40
            ImageDraw.Draw(im).rectangle((100 - width // 2, 34, 99 + width // 2, 64), fill=60)
            cards[k] = im
            sites[k] = dict(size=60)
    assert scoring.shortcuts(groups, cards, sites)["ink_width"] < 0.75
    screen = grading.control_screen(groups, cards, sites)
    assert screen["ink_width"] == 47 / 60


def test_reference_failure_hides_case_repeat(monkeypatch: pytest.MonkeyPatch) -> None:
    plan = dict(test=2, groups=[["case", "a", "b"]], controls=[], copies={"copy": "case"})
    monkeypatch.setattr(scoring, "gap", lambda row: pytest.fail("case read before control"))
    rows = {k: dict(unclear=False, recognised=False) for k in ("case", "a", "b", "copy")}
    assert scoring.evaluate(plan, rows)["status"] == "control failed"


def test_score_words_and_caveats() -> None:
    contract = (build.OUT / "contract.md").read_text(encoding="utf8")
    archive = (build.OUT / "changes.md").read_text(encoding="utf8")
    for value in [stats.NO_POWER, stats.SPACED]:
        assert value in archive and value not in contract
    for value in [stats.LOSS, stats.INCONCLUSIVE, stats.PILOT_FAIL]:
        assert value.strip() in contract
    assert "The pilot passed." in contract


def test_pilot_committed_but_inconsistent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(pipeline, "committed", lambda files, pin: None)
    monkeypatch.setattr(pipeline, "pilot_lock", lambda pin: {})
    build.save(tmp_path / "pilot.json", {"by_test": {}, "sites": {}})
    lock = tmp_path / "pilot.lock.json"
    build.save(lock, {})
    report: Row = dict(
        found=4,
        known_words_found=0,
        both_iou_at_least_half=1,
        median_relative_body_error=0.1,
        orders=6,
        errors=[0, 0],
        lock=sha256(lock),
    )
    report["pass"] = True
    build.save(tmp_path / "pilot-score.json", dict(lock=report["lock"], by_test={"2": report}))
    with pytest.raises(ValueError):
        pipeline.require_pilot("a" * 40)


def test_review_and_contract_match_design() -> None:
    from routes.v import reader, starts

    contract = (build.OUT / "contract.md").read_text(encoding="utf8")
    html = (build.OUT / "step-a.html").read_text(encoding="utf8")
    d = build.read(build.OUT / "design.json")
    for phrase in (
        reader.MEASURED,
        reader.FAILED,
        reader.JOIN_FAIL,
        reader.EMPTY,
        starts.FEW,
        starts.FOUND,
        starts.MISSED,
    ):
        assert phrase in contract and phrase in html
    for key in ("1b", "2", "3"):
        part = d[key]
        stress = part["stress"]
        numbers = [
            part["detections"],
            part["false_alarms"],
            part["correlated"]["detections"],
            stress["detections"],
            stress["finished"],
            stress["detected_and_finished"],
        ]
        assert "| " + " | ".join(f"{n:,}" for n in numbers) + " |" in contract
        assert all(f"{n:,}" in html for n in numbers)
    assert "packets-r4" in html and "packets-r1" not in html

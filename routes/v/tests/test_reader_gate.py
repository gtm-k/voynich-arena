"""Reader evidence is separate from shared location and width checks."""

from pathlib import Path

import pytest

from routes.v import build, pilot, pipeline, reader, session
from routes.v.design import Row
from routes.v.tests.test_reader import controls


def test_only_a_failing_width_stops(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(pipeline, "pilot_lock", lambda *args: {})
    monkeypatch.setattr(pipeline, "committed", lambda names, pin: None)
    for name in ("pilot.json", "pilot.lock.json"):
        build.save(tmp_path / name, {})
    good: Row = dict(
        found=16,
        known_words_found=4,
        both_iou_at_least_half=16,
        median_relative_body_error=0.0,
        orders=6,
        errors=[0.0, 0.0],
        sentence="The pilot passed.",
    )
    good["pass"] = True
    result = {"by_test": {"2": good, "3": dict(good, orders=3, **{"pass": False})}, "sentence": "two only"}
    monkeypatch.setattr(pilot, "evaluate", lambda p, rows: result)
    pipeline.b0("score-pilot", "a" * 40)
    assert not (tmp_path / "score-2.json").exists()
    assert not (tmp_path / "score-3.json").exists()
    pipeline.require_pilot("a" * 40, 2)
    with pytest.raises(ValueError):
        pipeline.require_pilot("a" * 40, 3)


def test_independent_reader_freeze(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(pipeline, "committed", lambda names, pin: None)
    monkeypatch.setattr(pipeline, "base", lambda: tmp_path)
    monkeypatch.setattr(pipeline, "PREPARED", ["reader-pilot.json", "reader.json", "design.json"])
    keys, rows = controls()
    monkeypatch.setattr(session, "checked", lambda *args: rows)
    build.save(tmp_path / "reader-pilot.json", dict(controls=keys, calls=[]))
    build.save(tmp_path / "reader.json", dict(controls=keys, calls=[], pages={}))
    build.save(tmp_path / "design.json", {"1b": {"pass": True, "sources": []}})
    pin = "a" * 40
    with pytest.raises(ValueError, match="pilot"):
        pipeline.step("read", 1, pin)
    for cmd in ("freeze-reader-pilot", "score-reader-pilot", "freeze-reader"):
        pipeline.step(cmd, 1, pin)
    # The score is bound to its own lock. A changed row cannot slip through.
    rows["1"]["marks"] = []
    with pytest.raises(ValueError, match="freeze"):
        pipeline.step("score-reader", 1, pin)
    assert not (tmp_path / "1b-score-start.json").exists()
    rows["1"] = dict(rows["0"], id="1")
    monkeypatch.setattr(reader, "evaluate", lambda *args, **kw: dict(status="measured", sentence=reader.MEASURED))
    pipeline.step("score-reader", 1, pin)
    assert build.read(tmp_path / "score-1b.json")["status"] == "measured"
    with pytest.raises(ValueError):
        pipeline.step("score-reader", 1, pin)

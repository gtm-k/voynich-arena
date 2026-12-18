"""Regression checks on the borders between calibration, audit, gates and real tests."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from arena import models
from arena.core.files import sha256
from routes.g import text
from routes.i.lines import from_g
from routes.v import build, design, packets, pilot, pipeline, scoring, session, stats
from routes.v.tests.test_run import GOOD, fake, fixture


def test_change_every_ordinary_gap_on_selected_sheet(monkeypatch: pytest.MonkeyPatch) -> None:
    original = design.select()[0][3]
    sheet = max((g[0].sheet for g in original), key=lambda x: sum(u[0].sheet == x for u in original))
    changed = []
    for ln in text.load(design.ROOT):
        if ln.sheet == sheet:
            raw = from_g(ln)
            # Reverse every certain space and non-space. Keep the same drawing marks.
            words = [raw.glyphs[0]]
            gaps = []
            for c, mark in zip(raw.glyphs[1:], raw.marks, strict=True):
                if mark == ".":
                    words[-1] += c
                else:
                    words.append(c)
                    gaps.append({"|": text.GAP, "-": text.CERTAIN, ",": text.UNCERTAIN}[mark])
            ln = replace(ln, words=tuple(words), gaps=tuple(gaps))
        changed.append(ln)
    monkeypatch.setattr(text, "load", lambda root: changed)
    after = design.select()[0][3]
    assert [g for g in original if g[0].sheet == sheet] == [g for g in after if g[0].sheet == sheet]


def test_confirmed_void_is_terminal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out, base, call = fixture(tmp_path)
    fake(monkeypatch, [GOOD], True)
    with pytest.raises(session.Hold):
        session.run(out, base, [call])
    alarm = next(out.glob("*.alarm.json"))
    for decision in ("outside", "clear"):
        votes = [dict(reader=v, decision=decision, reason="context checked") for v in ("one", "two")]
        alarm.with_suffix(".votes.json").write_text(json.dumps(dict(alarm=sha256(alarm), votes=votes)))
        with pytest.raises(ValueError, match="void"):
            session.run(out, base, [call])


@pytest.mark.parametrize("revised", [False, True])
def test_reconnect_retries_intact_reply(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, revised: bool) -> None:
    out, base, call = fixture(tmp_path)
    if revised:
        call["revision"] = 2
    fake(monkeypatch, [GOOD, GOOD])
    old = models._run

    def reconnect(
        args: list[str], request: Path, transcript: Path, errors: Path, cap: float, stall: float
    ) -> list[str]:
        result = old(args, request, transcript, errors, cap, stall)
        if ".1." in request.name:
            tr = transcript.read_text().splitlines()
            tr.insert(2, json.dumps(dict(type="error", message="Reconnecting...")))
            transcript.write_text("\n".join(tr))
        return result

    monkeypatch.setattr(models, "_run", reconnect)
    session.run(out, base, [call])
    assert [r["outcome"] for r in session.records(out)] == (["ok"] if revised else ["failed", "ok"])
    assert session.checked(out, base, [call])["RNDK"]["unclear"]


def test_pilot_fail_persists_for_both(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(pipeline, "pilot_lock", lambda *args: {})
    monkeypatch.setattr(
        pilot,
        "evaluate",
        lambda plan, data: {"by_test": {str(t): {"pass": False} for t in (2, 3)}, "sentence": stats.PILOT_FAIL},
    )
    monkeypatch.setattr(pipeline, "committed", lambda *args: None)
    for f in ["pilot.json", "pilot.lock.json", "pilot-2.json", "pilot-2.lock.json"]:
        build.save(tmp_path / f, {"by_test": {"2": [], "3": []}, "calls": []})
    pipeline.b0("score-pilot", "a" * 40)
    assert not (tmp_path / "score-2.json").exists()
    pipeline.b0("score-pilot-2", "a" * 40)
    for t in (2, 3):
        assert build.read(tmp_path / f"score-{t}.json")["sentence"] == stats.PILOT_FAIL
    with pytest.raises(FileExistsError):
        pipeline.b0("score-pilot", "a" * 40)


def test_imbalance_and_height(tmp_path: Path) -> None:
    _, _, call = fixture(tmp_path)
    call["tasks"] = {"RNDK": 60}
    data = json.loads(GOOD)
    data["rows"][0].update(unclear=False, left=98, right=109, height=72)
    with pytest.raises(ValueError):
        session.parse(call, json.dumps(data))
    assert scoring.imbalanced([0, 2, 0], 30)
    assert not scoring.imbalanced([0, 1, 0], 30)


def test_control_error_each_level() -> None:
    controls = [[f"a{i}", f"b{i}", 0.25, 1.25] for i in range(60)]
    rows = {}
    for i in range(60):
        for k, r in [(f"a{i}", 116), (f"b{i}", 176 if i < 29 else 196)]:
            rows[k] = dict(unclear=False, left=100, right=r, height=60, join=False)
    report = scoring.control(2, controls, rows)
    assert report["median_error"] == 0 and not report["pass"]


def test_partners_cannot_share_locator() -> None:
    for t in (2, 3):
        key = build.read(build.OUT / f"locations-{t}.json")
        if t == 2:
            assert key["calls"] == []
            continue
        jobs = {k: c["run"] for c in key["calls"] for k in session.ids(c)}
        for g in key["groups"] + key["controls"]:
            family = g + [k for k, x in key["sites"].items() if x["copy"] in g]
            assert len(set(jobs[k] for k in family)) == len(family)
        assert all(len(c["images"]) <= packets.LOCATION_LOAD for c in key["calls"])

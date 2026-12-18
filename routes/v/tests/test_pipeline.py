"""Closed rehearsal on drawings from numeric location through one primary comparison."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from routes.v import bands, build, calibration, grading, packets, pictures, pipeline, scoring, session, stats
from routes.v.design import Row, Site
from routes.v.tests.test_calibration import donor


def example(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Row, Row]:
    """Controlled data, no project photo or real answer."""
    base = tmp_path / "packets"
    monkeypatch.setattr(packets, "photos", lambda: {"p": "fake.jpg"})
    monkeypatch.setattr(grading, "photos", lambda: {"p": "fake.jpg"})
    page = Image.new("RGB", (1000, 1000), "white")
    ink = ImageDraw.Draw(page)
    for x in (320, 362):
        ink.rectangle((x, 488, x + 29, 511), fill="black")
    source = donor()
    monkeypatch.setattr(pictures, "photo", lambda name: source if name == "004_1r.jpg" else page)
    monkeypatch.setattr(bands, "table", lambda: {"p": [500]})
    groups = [[Site(str(i % 24), "p", 1, 1, "aaykoo", 2, ("y", "k")) for j in range(3)] for i in range(48)]
    loc = packets.prepare(base, 2, groups)
    answers = {}
    for call in loc["calls"]:
        window = [
            {"sign": sign, "box": calibration.normalized(Image.new("L", (1140, 380)), [x, 178, x + 30, 202])}
            for sign, x in zip("aaykoo", (300, 350, 390, 432, 490, 530), strict=True)
        ]
        rows = []
        for k in session.ids(call):
            x = loc["sites"][k]
            row = (
                calibration.ideal_row(x)
                if "truth" in x
                else dict(body=24, window=window, unclear=False, recognised=False)
            )
            rows.append(dict(row, id=k))
        answers.update(session.parse(call, json.dumps({"rows": rows, "complete": True})))
    return base, loc, answers


def test_closed_rehearsal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    base, loc, answers = example(tmp_path, monkeypatch)
    plan = grading.plan(base, loc, answers)
    assert plan["agreed"] == 15 and plan["screen"]["pass"]
    assert plan["cropped"]["n"] == 48
    assert len(plan["calls"]) == build.budget(2, 48)
    replies: Row = {}
    heights = {k: h for c in plan["calls"] for k, h in c["tasks"].items()}

    def answer(k: str, gap: float) -> Row:
        return dict(
            id=k,
            left=100,
            right=101 + round(gap * heights[k]),
            height=heights[k],
            join=False,
            unclear=False,
            recognised=False,
        )

    for case, close, spaced in plan["groups"]:
        for k, gap in ((case, 0.25), (close, 0.25), (spaced, 1.25)):
            replies[k] = answer(k, gap)
    for a, b, x0, x1 in plan["controls"]:
        replies[a], replies[b] = answer(a, x0), answer(b, x1)
    for alias, key in plan["copies"].items():
        replies[alias] = dict(replies[key], id=alias)
    for call in plan["calls"]:
        session.folder_for(base, call)
        rows = [replies[k] for k in session.ids(call)]
        assert session.parse(call, json.dumps({"rows": rows, "complete": True}))
    path = tmp_path / "lock.json"
    pipeline.freeze(path, {"test": 2}, replies)
    result = scoring.evaluate(plan, pipeline.verify(path, {"test": 2}, replies))
    assert result["status"] == "found" and result["statistic"] == 1
    for _, _, spaced in plan["groups"]:
        replies[spaced]["right"] = 106
    monkeypatch.setattr(stats, "vote", lambda distances: pytest.fail("controls failed, do not score"))
    assert scoring.evaluate(plan, replies)["status"] == "control failed"


def test_key_cannot_change_after_locations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    base, loc, answers = example(tmp_path, monkeypatch)
    plan = grading.plan(base, loc, answers)
    assert grading.plan(None, loc, answers) == plan
    plan["groups"][0].reverse()
    assert grading.plan(None, loc, answers) != plan


def test_location_failure_stops_before_cards(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    base, loc, answers = example(tmp_path, monkeypatch)
    for k, x in loc["sites"].items():
        if x["copy"]:
            answers[k]["unclear"] = True
    report = grading.plan(base, loc, answers)
    assert report["status"] == "control failed" and "calls" not in report

"""An exact rehearsal must pass. Fail any dimension and both live tests must stop."""

import pytest

from routes.v import calibration, pilot
from routes.v.design import Row


def test_b0() -> None:
    sites = {
        str(i): dict(
            truth=dict(
                boxes=[[100, 4000, 200, 5000], [220, 4000, 300, 5000]],
                window=[dict(sign="a", box=[100, 4000, 200, 5000]), dict(sign="b", box=[220, 4000, 300, 5000])],
                body=24,
            ),
            text="ab",
            start=0,
            pair=["a", "b"],
            page="plant" if i < 12 else "known",
        )
        for i in range(16)
    }
    rows: Row = {k: calibration.ideal_row(x) for k, x in sites.items()}
    controls = []
    for i in range(6):
        a, b = f"a{i}", f"b{i}"
        controls.append([a, b, 0.25, 0.75])
        for k, r in [(a, 116), (b, 146)]:
            rows[k] = dict(unclear=False, left=100, right=r, join=False, height=60)
    plan = dict(sites=sites, controls=controls)
    assert pilot.evaluate(plan, rows)["pass"]
    for k in ["a0", "a1"]:
        rows[k]["unclear"] = True
    assert not pilot.evaluate(plan, rows)["pass"]
    for k in ["a0", "a1"]:
        rows[k]["unclear"] = False
    assert not pilot.evaluate(plan, {k: dict(v, body=50) for k, v in rows.items()})["pass"]
    for k in ["12", "13", "14"]:
        rows[k]["unclear"] = True
    assert not pilot.evaluate(plan, rows)["pass"]


def test_only_context_has_a_live_pilot(monkeypatch: pytest.MonkeyPatch) -> None:
    from PIL import Image

    monkeypatch.setattr("routes.v.pictures.photo", lambda name: Image.new("RGB", (2972, 3766), "white"))
    monkeypatch.setattr("routes.v.pictures.render", lambda *args: Image.new("L", (1200, 760)))
    from routes.v import build

    plan = build.read(build.OUT / "pilot.json")
    rows = {k: calibration.ideal_row(x) for k, x in plan["sites"].items() if x["page"] == "plant"}
    for k, x in plan["sites"].items():
        if x["page"] != "plant":
            boxes = x["truth"]["boxes"]
            start = x["start"]
            window = [dict(sign=c, box=boxes[int(i > start)]) for i, c in enumerate(x["text"])]
            rows[k] = dict(body=24, window=window, unclear=False)
    for t, groups in plan["by_test"].items():
        for a, b, lo, hi in groups:
            for key, distance in ((a, lo), (b, hi)):
                rows[key] = dict(
                    left=5, right=6 + round(96 * distance), height=96, join=False, unclear=t == "3" and key == b
                )
    report = pilot.evaluate(plan, rows)
    assert set(report["by_test"]) == {"3"} and not report["by_test"]["3"]["pass"]

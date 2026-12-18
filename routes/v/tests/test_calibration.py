"""Planted lines must survive the same address checks, crop and scale as manuscript lines."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from routes.v import packets, pictures, scoring
from routes.v.design import Row


def donor() -> Image.Image:
    sheet = Image.new("RGB", (2500, 2000), (222, 214, 203))
    draw = ImageDraw.Draw(sheet)
    for k, (_, (x, y, r, b)) in enumerate(pictures.GLYPHS):
        draw.ellipse((x + 3, y + 4, r - 3, b - 3), outline=(78, 65, 45), width=2 + k % 4)
    return sheet


def test_planted_truth_survives_clipped_boxes(monkeypatch: pytest.MonkeyPatch) -> None:
    from routes.v import calibration

    page = donor()
    monkeypatch.setattr(pictures, "photo", lambda name: page)
    for t in [2, 3]:
        items = calibration.strips(t)
        assert len(items) == (120 if t == 2 else 128)
        assert len({tuple(x["pair"]) for x, _ in items}) >= 2
        for site, strip in items:
            truth = site["truth"]
            boxes = packets.boxes(site, calibration.ideal_row(site))
            assert boxes == truth["boxes"]
            assert boxes
            for delta in (-30, 0, 30):
                boxes[0][2] += delta
                boxes[1][0] -= delta
                card = pictures.render(strip, boxes, truth["body"], site["size"])
                assert card is not None
                a = np.asarray(card)
                xs = np.where((a < 245).any(axis=0))[0]
                breaks = np.diff(xs)
                assert len(breaks)
                assert 54 <= site["size"] <= 108
                assert abs(calibration.visible_gap(card, site) - truth["gap"]) < 0.02


def test_by_arm_and_status() -> None:
    groups = [[f"h{i}", f"l{i}"] for i in range(150)]
    controls = [[f"a{i}", f"b{i}", 0.25, 0.75 if i < 60 else 0.50] for i in range(64)]
    sheet = {k: str(i % 25) for i, g in enumerate(groups) for k in g}
    plan = dict(
        test=3,
        groups=groups,
        copies={"rep": "h1", "rep2": "l2"},
        sheet=sheet,
        known=dict.fromkeys(sheet, False),
        controls=controls,
        recorded={k: "." if k[0] == "h" or k == "l2" else "-" for k in sheet},
    )
    rows: Row = {}
    for a, b, *_ in groups + [pair[:2] for pair in controls]:
        for k in (str(a), str(b)):
            rows[k] = dict(
                unclear=False,
                left=100,
                right=116 if k[0] in "hb" else 106,
                height=20,
                join=False,
                recognised=False,
            )
    rows["rep"] = dict(rows["l1"])
    rows["rep2"] = dict(rows["l2"], unclear=True)
    rows["h0"].update(unclear=True)
    rows["l0"].update(join=True)
    result = scoring.evaluate(plan, rows)
    assert result["joins"] == [0, 0]
    assert result["repeat_by_arm"][0]["disagreed"] == 1
    assert result["repeat_by_arm"][1]["missing"] == 1
    assert result["recorded"]["same"]["n"] == 1
    assert result["recorded"]["same"]["share"] == 1
    assert result["recorded"]["arms"][1]["spaces"] == 1


def test_no_real_job_without_pilot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from routes.v import pipeline

    monkeypatch.setattr(pipeline, "committed", lambda names, pin: None)
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    (tmp_path / "design.json").write_text('{"2":{"pass":true},"photos":{}}')
    with pytest.raises(ValueError, match="pilot"):
        pipeline.step("locate", 2, "a" * 40)


def test_printed_size_and_faintness_cannot_reveal_arm() -> None:
    from collections import Counter

    from routes.v import build

    for t in [0, 2, 3]:
        file = "pilot.json" if not t else f"locations-{t}.json"
        sites = build.read(build.OUT / file)["sites"]
        plants = [x for x in sites.values() if x["page"] == "plant"]
        by_arm = [Counter((x["size"], x["truth"]["faint"]) for x in plants[a::2]) for a in [0, 1]]
        assert by_arm[0] == by_arm[1]
        assert {60, 96} <= {x["size"] for x in plants}

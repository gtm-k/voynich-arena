"""Ink retention, nuisance shortcuts and prospective calibration."""

import numpy as np
import pytest
from PIL import Image, ImageDraw

from routes.v import pictures, scoring


@pytest.mark.parametrize("touch", [False, True])
def test_slipping_boxes_never_cut_ink(touch: bool) -> None:
    page = Image.new("L", (2000, 4000), 210)
    pen = ImageDraw.Draw(page)
    pen.rectangle((800, 1000, 829, 1023), fill=55)
    pen.rectangle((838, 1000, 867, 1023), fill=55)
    if touch:
        pen.line((829, 1012, 838, 1012), fill=173)
    seen = []
    for right, left in [(832, 836), (828, 840), (844, 820)]:
        boxes = [[3990, 2490, right * 5, 2570], [left * 5, 2490, 4350, 2570]]
        card = pictures.render(page, boxes, 24, 72)
        assert card is not None
        ys, xs = np.nonzero(np.asarray(card) < 200)
        assert max(ys) - min(ys) + 1 >= 54
        seen.append(int(max(np.diff(np.unique(xs)))) - 1)
    assert max(seen) - min(seen) == 0
    assert (seen[0] == 0) == touch


def test_mass_and_component_leak() -> None:
    one = Image.new("L", pictures.SIZE, 255)
    two = one.copy()
    ImageDraw.Draw(one).rectangle((100, 100, 170, 160), fill=40)
    for x in (100, 165):
        ImageDraw.Draw(two).rectangle((x, 100, x + 5, 160), fill=40)
    v = scoring.leak([["a", "b"]] * 20, {"a": one, "b": two})
    assert not v["pass"]
    assert v["rules"]["0-1"]["mass"] == v["rules"]["0-1"]["components"] == 1


def test_pilot_does_not_share_sites() -> None:
    from routes.v import build

    b0 = build.read(build.OUT / "pilot.json")
    assert 1 <= len(b0["calls"]) == 3
    pages = {
        s["page"]
        for t in (2, 3)
        for s in build.read(build.OUT / f"locations-{t}.json")["sites"].values()
        if "truth" not in s
    }
    assert not pages & set(b0["pages"])
    assert {"locate", "grade"} == {c["role"] for c in b0["calls"]}
    for t in (2, 3):
        loc = build.read(build.OUT / f"locations-{t}.json")
        assert len(loc["controls"]) == (60 if t == 2 else 64)
        assert all(loc["sites"][k]["truth"]["boxes"] for g in loc["controls"] for k in g)
        assert all(x < 0.75 for x in loc["shortcuts"].values())
        assert all("band" in s for s in loc["sites"].values())

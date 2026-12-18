"""Design checks. No calls and no manuscript outcomes."""

from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from routes.v import build, design, pictures, stats


def test_open_layout() -> None:
    samples, counts = design.select()
    assert (counts["herbal_pages"], counts["herbal_lines"], counts["herbal_sheets"]) == (90, 1137, 25)
    assert sum(counts["proxy"].values()) == 391
    stored = build.read(build.OUT / "design.json")
    assert stored["counts"] == counts
    assert stored["1"]["status"] == "control failed" and not stored["mask"]["pass"]
    assert stored["1"]["planning_proxy"] == stats.power(1, tuple(sorted(counts["proxy"].values())))
    for t in (2, 3):
        by_sheet = Counter(g[0].sheet for g in samples[t])
        assert stored[str(t)]["by_sheet"] == dict(by_sheet)
        for k, v in stats.power(t, tuple(sorted(by_sheet.values()))).items():
            assert stored[str(t)]["ideal_pass" if t == 2 and k == "pass" else k] == v
    assert len(samples[2]) == 46
    assert len({g[0].sheet for g in samples[2]}) == 17
    assert 127 < len(samples[3]) <= 180
    assert len({g[0].sheet for g in samples[3]}) >= 20
    assert max(Counter(g[0].sheet for g in samples[3]).values()) <= 16
    used = set()
    for t, groups in samples.items():
        for group in groups:
            assert len(group) == (3 if t == 2 else 2)
            assert len({x.sheet for x in group}) == len({x.pair for x in group}) == 1
            if t == 3:
                a, b = group
                assert a.page == b.page and a.line != b.line and a.third == b.third
                assert a.prediction >= 0.7 and b.prediction <= 0.3
            for x in group:
                assert not x.page.startswith("f90")
                assert (x.page, x.line, x.start) not in used
                used.add((x.page, x.line, x.start))


def test_box_controls_and_mask() -> None:
    paper = Image.new("L", (80, 80), 220)
    mark = Image.new("L", (7, 12), 220)
    ImageDraw.Draw(mark).rectangle((1, 0, 5, 11), fill=35)
    near, across = pictures.outlines(mark, paper)
    assert near.getpixel((40, 40)) == 220 and np.asarray(across)[40, 40] < 100
    assert pictures.paint(across.convert("RGB")).getbbox() is None
    assert pictures.paint(Image.new("RGB", (10, 10), (55, 160, 83))).getbbox()


@pytest.mark.parametrize("two", [False, True])
def test_exact_flip(two: bool) -> None:
    d = [1, 3, -2, 0, 2]
    f = abs if two else int
    draws = [sum(x) for x in product(*[(k, -k) for k in d])]
    assert stats.tail(d, two) == sum(f(s) >= f(sum(d)) for s in draws) / len(draws)
    assert stats.tail([0, 0], two) == 1


@pytest.mark.parametrize("t", [1, 2, 3])
def test_words(t: int) -> None:
    contract = Path("results/v/contract.md").read_text(encoding="utf-8")
    assert set(stats.WORDS[t]) == {
        "found",
        "not found",
        "control failed",
        "too few",
        "pilot failed",
        "inconclusive",
    }
    if t in (1, 2):
        contract += Path("results/v/changes.md").read_text(encoding="utf-8")
    for status, sentence in stats.WORDS[t].items():
        assert sentence in contract
        assert stats.verdict(t, status)["sentence"] == sentence


def test_fake_decisions() -> None:
    assert stats.decide(3, False, [], [])["status"] == "control failed"
    assert stats.decide(2, True, ["a"] * 39, [1] * 39)["status"] == "too few"
    sheets = [str(i % 30) for i in range(150)]
    assert stats.decide(3, True, sheets, [1] * 150)["status"] == "found"
    assert stats.decide(3, True, sheets, [0] * 150)["status"] == "inconclusive"
    assert stats.vote([1, 0, 2]) == 0
    assert stats.vote([0, 0, 2]) == 1
    assert stats.vote([2, 0, 2]) == -1

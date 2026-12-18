"""These tests use the excluded open calibration page only."""

import random
from collections import Counter
from copy import deepcopy

import pytest
from PIL import ImageDraw

from routes.v import design, packets, pictures, scoring

pytestmark = pytest.mark.skipif(not (design.PHOTOS / "004_1r.jpg").exists(), reason="needs f1r")


def test_issued_control_checks_real_cut():
    from routes.v import grading, real_lines

    site, strip = real_lines.make(pictures.photo("004_1r.jpg"), 34, 24, 96, 24)
    bad = [[3348, 5316, 3442, 5632], [3519, 5000, 3638, 5737]]
    assert scoring.agree(bad, site["truth"]["boxes"])
    assert not grading.render(3, {"X": site}, {"X": bad}, {"X": {"body": 24}}, {})
    for boxes, body, issued in [(bad, 24, False), (site["truth"]["boxes"], 30, True)]:
        assert (real_lines.issue(site, strip, boxes, body) is not None) == issued


def test_simulated_shift_uses_actual_issuer(monkeypatch):
    from routes.v import prospects, real_lines

    site, strip = real_lines.make(pictures.photo("004_1r.jpg"), 34, 24, 96, 24)
    original = real_lines.issue
    seen = []

    def check(*args):
        card = original(*args)
        seen.append(card is not None)
        return card

    monkeypatch.setattr(real_lines, "issue", check)
    cases = prospects.variants(site, strip)
    assert len(seen) == 27 and 0 < sum(seen) < 27
    assert cases[1, 0, 0] is None  # First sign shifted inward.
    assert cases[0, 0, 1][0] == pytest.approx(0.8, abs=1 / 96)
    assert cases[0, 0, 0][0] == 1
    assert cases[0, 0, 0][1] == scoring.measurements(real_lines.prove(site, strip), site)


def test_independent_cutoff_sensitivity():
    import numpy as np
    from PIL import Image

    from routes.v import real_lines
    from routes.v.tests.test_donors import contours

    pairs = real_lines.controls(True)
    for threshold, expected in ((245, [0.125, 13 / 56]), (200, [0.0, 0.0])):
        errors = []
        for group in pairs:
            row = []
            for site, strip in group:
                a = np.asarray(real_lines.prove(site, strip))
                left, right = contours(Image.fromarray(np.where(a < threshold, 0, 255).astype("uint8")))
                row.append(abs((right - left - 1) / site["size"] - site["truth"]["gap"]))
            errors.append(row)
        assert np.median(errors, axis=0) == pytest.approx(expected)


def test_disputed_context_is_never_issued():
    from routes.v import real_lines

    for index in (0, 6, 15, 17, 19):
        with pytest.raises(ValueError, match="context"):
            real_lines.agreed(real_lines.target(index))


def test_adjacent_line_hides_original():
    from routes.v import bands, real_lines

    page = pictures.photo("004_1r.jpg")
    site, orig, boxes, _, _ = real_lines.native(page, 34)
    guide = bands.table()[design.PILOT]
    adjacent = bands.numbered(page, guide, 3)
    dy = round(page.height * guide[1] / 1000) - round(page.height * guide[2] / 1000)
    for box in boxes:
        other = real_lines.offset(box, 0, dy)
        assert adjacent.crop(other).tobytes() == orig.crop(box).tobytes()
        assert real_lines.isolate(adjacent, 3).crop(other).getextrema() == ((255, 255),) * 3
        assert real_lines.isolate(orig, site["line"]).crop(box).tobytes() == orig.crop(box).tobytes()


def test_visible_sign_cues_ignore_specks():
    from PIL import Image

    card = Image.new("L", (400, 100), 255)
    pen = ImageDraw.Draw(card)
    pen.rectangle((100, 20, 129, 70), fill=130)
    pen.rectangle((180, 20, 219, 50), fill=160)
    pen.point((5, 8), 210)
    cues = scoring.visible(card, 60)
    assert cues["left_width"] == 30 and cues["right_width"] == 40
    assert cues["parts_span_body"] == 2
    assert cues["span_180"] == 120 and cues["span_245"] == 215
    assert "left_width" not in scoring.GAP_CUES and "parts_span_body" in scoring.GAP_CUES


def test_moved_ink_and_false_box():
    from routes.v import real_lines as rl

    page = pictures.photo("004_1r.jpg")
    site, strip = rl.make(page, 0, 24, 84, 28)
    card = rl.prove(site, strip)
    assert card.size == pictures.SIZE
    a, b = pictures.pixels(strip, site["truth"]["boxes"])
    assert b[0] - a[2] == 24
    changed = strip.copy()
    ImageDraw.Draw(changed).rectangle(b, fill="white")
    with pytest.raises(ValueError):
        rl.prove(site, changed)
    site["truth"]["boxes"][1][0] += 100
    with pytest.raises(ValueError):
        rl.prove(site, strip)


def test_wrong_body_height():
    from routes.v import real_lines as rl

    page = pictures.photo("004_1r.jpg")
    with pytest.raises(ValueError, match="body height"):
        rl.make(page, 0, 24, 72, 24)


def test_cross_word_cut_and_repeated_edit(monkeypatch):
    from routes.v import real_lines as rl

    # The last n of soiin and the first o of oteey are in different words.
    with monkeypatch.context() as patch:
        patch.setattr(rl, "SEEDS", [(4, 4, "no", 0, 0, 0, 0, 0)])
        with pytest.raises(ValueError, match="outside a word"):
            rl.target(0)
    duplicate = deepcopy(rl.PILOT)
    duplicate[0][1] = duplicate[0][0]
    monkeypatch.setattr(rl, "PILOT", duplicate)
    with pytest.raises(ValueError, match="reused edited strip"):
        rl.controls(True)


def test_cue_at_limit_stops_deck(monkeypatch):
    from routes.v import decks, real_lines

    pair = [({"line": n}, object()) for n in (1, 2)]
    monkeypatch.setattr(real_lines, "controls", lambda _: [pair, pair])
    monkeypatch.setattr(real_lines, "prove", lambda site, strip: strip)
    monkeypatch.setattr(real_lines, "isolate", lambda strip, n: strip)
    for direction in (-1, 1):
        monkeypatch.setattr(scoring, "cue_votes", lambda *args, d=direction: {"tint": [0, d]})
        with pytest.raises(ValueError, match="planted cue veto"):
            decks.plants(random.Random(5), True, {}, {})


def test_same_text_in_one_call_and_changed_order():
    from routes.v import real_lines as rl

    sites = {"A": {"page": "plant", "line": 3}, "B": {"page": "plant", "line": 3}}
    with pytest.raises(ValueError):
        rl.check_deal([["A", "B"]], sites, [["A"], ["B"]])
    with pytest.raises(ValueError):
        rl.check_deal([["A", "B"]], sites, [["A", "B"]])
    with pytest.raises(ValueError):
        rl.check_deal([["A"], ["A"]], sites, [["A", "B"]])


def test_full_calibration():
    from routes.v import real_lines as rl

    for pilot in (True, False):
        plan = rl.controls(pilot)
        assert len(plan) == (6 if pilot else 64)
        cards, sites, groups = {}, {}, []
        counts = Counter()
        for i, group in enumerate(plan):
            keys = []
            for j, (site, strip) in enumerate(group):
                k = f"{i}-{j}"
                cards[k] = rl.prove(site, strip)
                sites[k] = site
                keys.append(k)
                counts[site["line"]] += 1
                assert "?" not in "".join(packets.context(site))
                assert packets.boxes(site, rl.ideal(rl.agreed(site))) == site["truth"]["boxes"]
                view = rl.isolate(strip, site["line"])
                for box in pictures.pixels(strip, site["truth"]["boxes"]):
                    assert strip.crop(box).tobytes() == view.crop(box).tobytes()
            groups.append(keys)
            a, b = [sites[k]["truth"]["gap"] for k in keys]
            assert b - a == pytest.approx(0.5 if i < 60 else 0.25, abs=1e-12)
        for g in (groups, groups[:60]):
            assert max(scoring.shortcuts(g, cards, sites).values()) < 0.75
        if not pilot:
            assert sum(all("l" in sites[k]["pair"] for k in g) for g in groups[:60]) == 40
            assert max(counts.values()) <= 10

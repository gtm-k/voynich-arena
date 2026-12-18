"""Checks on the open inventory and the two blind packets."""
from __future__ import annotations

import json
import math
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from arena.core.files import sha256
from arena.core.ivtff import Line, Page
from routes.d.inventory import calibrate, steps
from routes.d.match import cards, mapping, session


def test_places_and_signs() -> None:
    private = mapping.make_map()
    rows = private["crops"]
    usable = steps.load("usable_crops.json")["usable"]
    assert rows.keys() == usable.keys()
    assert len({r["object"] for r in rows.values()}) == len(rows) == 116
    assert Counter(r["state"] for r in rows.values()) == {"labelled": 12, "no label": 21, "unclear": 83}
    assert sum(sum(v["reasons"].values()) for v in private["counts"].values()) == 116
    assert private["counts"]["plant"]["paragraphs"] == {
        "distinct_pages": 23, "empty": 1, "words_kept": 1853, "words_with_question_mark": 15}
    assert private["counts"]["figure"]["hands"] == {"4": 10, "unknown": 56}
    unlabelled = Counter(r["page"] for r in rows.values() if r["kind"] == "plant" and r["state"] == "no label")
    assert len(unlabelled) == 20 and unlabelled["f40v"] == 2
    for k, r in rows.items():
        assert r["kind"] == usable[k]["kind"]
        if r["photo"][:3] in {"165", "166", "167"} or len(r["possible_pages"]) > 1:
            assert r["page"] is r["locus"] is None and r["state"] == "unclear"
        assert bool(r["locus"]) == (r["state"] == "labelled")
    assert rows["214c7038af4a"]["locus"] == "f71r.4"
    assert rows["0f844b47f456"]["locus"] == "f99r.46"
    assert rows["691812c4b8cb"]["locus"] == "f41v.1"
    assert rows["db8e0c4081a0"]["page_words"] == 0
    assert rows["29ddfcd7e579"]["state"] == "unclear"
    offered = mapping.offer(rows)
    figures = sorted(k for k, v in rows.items() if v["kind"] == "figure")
    assert sorted(Counter(rows[k]["sign"] for k in figures).values()) == [2, 4, 5, 6, 6, 11, 15, 17]
    assert len(offered["M1"]) == 1802
    assert offered["M1"] == [[a, b] for a, b in combinations(figures, 2) if rows[a]["sign"] != rows[b]["sign"]]
    assert ["024b5ee61fb0", "214c7038af4a"] not in offered["M1"]
    assert len(offered["M2"]) == 23 * 27
    assert all(rows[a]["kind"] == "plant_part" and rows[b]["kind"] == "plant" for a, b in offered["M2"])


def test_catalog_rejects_a_page_outside_open() -> None:
    with pytest.raises(ValueError, match="open"):
        mapping.check_pages(steps.text_pages(), {})


def test_clock_rejects_turned_or_mirrored_tags() -> None:
    outer = [10, 11, 0, 1, 2, 3, 4.5, 5.5, 7, 8.5]
    inner = [11, .5, 3.5, 5.5, 8]
    centres: list[tuple[float, ...]] = []
    for radius, hours in ((.45, outer), (.2, inner)):
        for hour in hours:
            angle = hour * math.pi / 6
            x, y = .5 + radius * math.sin(angle), .5 - radius * math.cos(angle)
            centres.append((x - .02, y - .02, x + .02, y + .02))
    boxes = {"drawings": [{"kind": "figure", "box": box} for box in centres]}

    def tagged(times: list[float]) -> Page:
        page = Page("p", {})
        for i, t in enumerate(times):
            h, minute = divmod(round(t * 60) % 720, 60)
            page.lines.append(Line("p", str(i), "@" if i in (0, 10) else "&", "Lz", f"<!{h:02}:{minute:02}>ab"))
        return page

    times = outer + inner
    places = mapping.clock_places(tagged(times), boxes)
    assert [places[box].num for box in centres] == [str(i) for i in range(15)]
    one_step = [t + 12 / len(ring) for ring in (outer, inner) for t in ring]
    for bad in (one_step, [t + 1 for t in times], [-t for t in times]):
        with pytest.raises(ValueError, match="clock"):
            mapping.clock_places(tagged(bad), boxes)


def test_each_pair_once_and_calls_are_blind(tmp_path: Path) -> None:
    private = mapping.make_map()
    rows = private["crops"]
    offered = mapping.offer(rows)
    fake = tmp_path / "source"
    fake.mkdir()
    usable = {}
    for n, (k, row) in enumerate(rows.items()):
        name = f"{k}.png"
        Image.new("RGB", (90, 500), (0, n, 255)).save(fake / name)
        usable[k] = {"file": name, "kind": row["kind"], "sha256": sha256(fake / name)}
    seen: set[str] = set()
    for who in ("m1", "m2"):
        folder = tmp_path / who
        m = cards.prepare(who, folder, rows, offered, fake, usable)
        assert len(m["calls"]) == 4
        assert not seen.intersection(m["aliases"])
        seen.update(m["aliases"])
        assert set(m["aliases"].values()) == set(rows)
        assert not ({"ABC", "DEF", "GHJ"} & m["aliases"].keys())
        used = []
        for call in m["calls"]:
            prompt = (folder / call["prompt"]).read_text(encoding="utf-8")
            assert not any(k in prompt or v["photo"] in prompt or v["object"] in prompt for k, v in rows.items())
            assert "no match" in prompt and len(call["images"]) == calibrate.PER_CALL
            assert '{"complete":false}' in prompt and "every cell" in prompt and "every comparison" in prompt
            assert "[] means" in prompt and "no confident match" in prompt
            assert "no code fence" in prompt.lower() and "same Y twice" in prompt
            assert "given order" in prompt
            if call["measure"] == "M1":
                assert "own row or an earlier row" in prompt
                assert all(s in prompt for s in ("pose", "garment", "headgear", "tub", "held", "figure with a star"))
            else:
                assert "each X (part) with every Y (whole plant)" in prompt
                assert "own row" not in prompt and "earlier row" not in prompt
            for name in call["images"]:
                assert name in prompt
                with Image.open(folder / name) as im:
                    assert im.size == (1520, 1020) and not im.info
            used += [tuple(pair) for pair in cards.pairs(m, call)]
        assert Counter(used) == Counter(tuple(pair) for group in offered.values() for pair in group)
        cards.verify(folder, m)
        (folder / "extra").touch()
        with pytest.raises(ValueError):
            cards.verify(folder, m)
        (folder / "extra").unlink()
        (folder / next(iter(m["calls"][0]["images"]))).write_bytes(b"different")
        with pytest.raises(ValueError):
            cards.verify(folder, m)
    with pytest.raises(ValueError):
        cards.prepare("m1", tmp_path / "bad", rows, offered, fake, {**usable, k: {**usable[k], "sha256": "0"}})


def test_strict_reply() -> None:
    call: dict[str, Any] = {"allowed": {"ABX": ["CDX"], "CDX": ["EFX"]}}
    doc: dict[str, Any] = {"rows": [{"x": "ABX", "matches": ["CDX"]}, {"x": "CDX", "matches": []}], "complete": True}
    assert session.parse(call, json.dumps(doc)) == [("ABX", "CDX")]
    for bad in [
        {}, {"complete": True}, {**doc, "complete": False},
        {"rows": [], "complete": True}, {"rows": list(reversed(doc["rows"])), "complete": True},
        *[{"rows": [{"x": "ABX", "matches": z}, {"x": "CDX", "matches": []}], "complete": True}
          for z in (["CDX", "CDX"], ["EFX"], ["ABX"], ["ZZX"], [0], "no match")],
    ]:
        with pytest.raises(ValueError):
            session.parse(call, json.dumps(bad))
    with pytest.raises(ValueError):
        session.parse(call, '{"rows":[],"rows":[],"complete":true}')

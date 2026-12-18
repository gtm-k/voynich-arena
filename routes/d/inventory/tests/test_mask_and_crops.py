"""Masks cover the writing, crops do not show it, and crops can be made again."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from PIL import Image

from routes.d.inventory import crops, mask, maskcheck, repaint

PAGE = (200, 180, 150)


def page(tmp_path: Path) -> tuple[Path, dict[str, object]]:
    """A page with a blue drawing and black "writing" that runs into it."""
    a = np.full((1000, 800, 3), PAGE, dtype=np.uint8)
    a[200:600, 200:500] = (20, 40, 200)
    a[300:340, 450:700] = 0
    Image.fromarray(a).save(tmp_path / "p.jpg", quality=100, subsampling=0)
    return tmp_path, {"drawings": [{"kind": "plant_part", "box": [0.25, 0.2, 0.625, 0.6]}],
                      "writing": [{"kind": "label", "box": [0.5625, 0.3, 0.875, 0.34]}]}


def test_mask_covers_each_box_and_its_margin_with_the_page_colour() -> None:
    a = np.full((1000, 800, 3), PAGE, dtype=np.uint8)
    a[300:340, 450:700] = 0
    out, painted = mask.mask_writing(a, [[0.5625, 0.3, 0.875, 0.34]])
    assert (out == PAGE).all() and a[320, 500].sum() == 0
    margin = 8                                  # a fifth of 40 pixels
    assert painted.sum() == (40 + 2 * margin) * (250 + 2 * margin)
    assert mask.uncovered(painted, [[0.5625, 0.3, 0.875, 0.34]]) == []


def test_margin_follows_the_box_within_its_limits() -> None:
    assert [mask.margin_of([0, 0, 0.5, side], 1000, 1000) for side in (0.005, 0.03, 0.3)] == [2, 6, 8]


def test_a_box_that_is_not_fully_covered_is_found() -> None:
    painted = np.zeros((100, 100), dtype=bool)
    painted[10:20, 10:29] = True
    assert mask.uncovered(painted, [[0.1, 0.1, 0.2, 0.2], [0.1, 0.1, 0.3, 0.2]]) == [1]


def test_box_at_the_edge_stays_inside_the_photo() -> None:
    assert mask.pixel_box([0, 0, 1, 1], 50, 40, 9) == (0, 0, 50, 40)


def test_crop_shows_no_writing_and_its_name_says_nothing(tmp_path: Path) -> None:
    folder, found = page(tmp_path)
    rows = crops.cut_photo("p", found, folder, tmp_path, "seed")
    with Image.open(tmp_path / f"{rows[0]['id']}.png") as im:
        a = np.asarray(im)
    assert a.sum(axis=2).min() > 100            # no black ink, though it ran into the drawing
    assert rows[0]["masked_share"] > 0 and "p" not in rows[0]["id"]


def test_crops_can_be_made_again_byte_for_byte(tmp_path: Path) -> None:
    folder, found = page(tmp_path)
    (tmp_path / "boxes.json").write_text(json.dumps({"p": found}))
    first = crops.make(tmp_path, folder, tmp_path / "crops")
    assert crops.make(tmp_path, folder, tmp_path / "crops") == first
    (tmp_path / "crop_map.json").unlink()
    assert crops.make(tmp_path, folder, tmp_path / "crops")["crops"][0]["id"] != first["crops"][0]["id"]


def items(n: int = 40) -> list[dict[str, object]]:
    kinds = ["plant_part", "plant", "figure"]
    return [{"id": f"c{k}", "kind": kinds[k % 3], "planted": k < maskcheck.PLANTED} for k in range(n)]


def test_each_crop_gets_one_place_and_no_sheet_mixes_kinds() -> None:
    got = maskcheck.layout(items(), 1)
    assert len({(p["folder"], p["sheet"], p["cell"]) for p in got}) == len(got) == 40
    kinds: dict[tuple[str, int], set[str]] = {}
    for p in got:
        kinds.setdefault((p["folder"], p["sheet"]), set()).add(p["kind"])
    assert all(len(k) == 1 for k in kinds.values())


@pytest.mark.parametrize("found, trusted", [(8, True), (7, False)])
def test_under_eight_planted_found_no_crop_is_used(found: int, trusted: bool) -> None:
    places = maskcheck.layout(items(), 1)
    planted = [p["id"] for p in places if p["planted"]]
    seen = {(p["folder"], p["sheet"], p["cell"]): p["id"] in planted[:found] for p in places}
    got = maskcheck.verdict(places, seen)
    assert got["checker_trusted"] is trusted and len(got["usable"]) == (30 if trusted else 0)


def test_a_crop_with_writing_or_without_an_answer_is_dropped() -> None:
    places = maskcheck.layout(items(), 1)
    seen = {(p["folder"], p["sheet"], p["cell"]): bool(p["planted"]) for p in places}
    real = [p for p in places if not p["planted"]]
    seen[(real[0]["folder"], real[0]["sheet"], real[0]["cell"])] = True
    del seen[(real[1]["folder"], real[1]["sheet"], real[1]["cell"])]
    got = maskcheck.verdict(places, seen)
    assert got["dropped_writing"] == [real[0]["id"]] and got["dropped_no_answer"] == [real[1]["id"]]
    assert len(got["usable"]) == 28


def sheets(*given: tuple[int, list[tuple[int, bool]]]) -> dict[str, Any]:
    return {"sheets": [{"sheet": n, "cells": [{"cell": c, "writing": w} for c, w in cells]} for n, cells in given]}


PLACES = [{"folder": "f", "sheet": s, "cell": c} for s in (1, 2) for c in (1, 2)]
READ = {"sheet_01.png", "sheet_02.png"}
GOOD = (2, [(1, False), (2, False)])


@pytest.mark.parametrize("first", [
    [(1, [(1, True), (1, False), (2, False)])],         # a cell twice: the false must not undo the true
    [(1, [(2, False), (1, True)])],                     # not in order
    [(1, [(1, False)])],                                # a cell is missing
    [(1, [(1, False), (2, False), (3, False)])],        # a cell too many
])
def test_wrong_cells_make_the_sheet_unanswered(first: list[Any]) -> None:
    got = maskcheck.answers(PLACES, "f", sheets(*first, GOOD), READ)
    assert set(got) == {("f", 2, 1), ("f", 2, 2)}


def test_repeated_and_unordered_sheets_are_unanswered() -> None:
    one = (1, [(1, True), (2, False)])
    assert maskcheck.answers(PLACES, "f", sheets(one, (1, [(1, False), (2, False)])), READ) == {}
    assert maskcheck.answers(PLACES, "f", sheets(GOOD, one), READ) == {}
    assert len(maskcheck.answers(PLACES, "f", sheets(one, GOOD), READ)) == 4
    assert maskcheck.answers(PLACES, "f", None, READ) == {}


def test_a_sheet_that_was_not_read_is_unanswered() -> None:
    got = maskcheck.answers(PLACES, "f", sheets((1, [(1, False), (2, False)]), GOOD), {"sheet_02.png"})
    assert set(got) == {("f", 2, 1), ("f", 2, 2)}


@pytest.mark.parametrize("kind", ["plant", "figure"])
def test_cell_numbers_hide_nothing(kind: str) -> None:
    """Every pixel of a crop is on the sheet, also the corners."""
    rng = np.random.default_rng(1)
    size = maskcheck.CELL[kind]
    given = [Image.fromarray(rng.integers(0, 250, (size, size, 3), dtype=np.uint8))
             for _ in range(maskcheck.PER_SHEET[kind])]
    out = np.asarray(maskcheck.sheet(given, kind))
    for n, im in enumerate(given):
        x, y = 10 + n % 3 * (size + 10), 10 + n // 3 * (size + maskcheck.HEAD + 10) + maskcheck.HEAD
        assert (out[y:y + size, x:x + size] == np.asarray(im)).all()


def test_a_box_of_a_crop_becomes_a_box_of_the_photo() -> None:
    assert repaint.in_photo([0.5, 0, 1, 0.5], [100, 200, 300, 400], 1000, 1000) == [0.2, 0.2, 0.3, 0.3]
    with pytest.raises(ValueError, match="without area"):
        repaint.in_photo([0.5, 0, 0.5, 1], [0, 0, 10, 10], 10, 10)


def test_ink_on_paint_is_no_plain_patch() -> None:
    bare = np.ones((20, 60, 3))
    bare[8:12, 10:30] = 0.4
    red = bare * np.array([1.0, 0.6, 0.5])
    assert maskcheck.plain(bare) and not maskcheck.plain(red)


def test_planted_ink_darkens_the_crop_where_it_was_put() -> None:
    photo = np.full((100, 100, 3), PAGE, dtype=np.uint8)
    photo[40:50, 40:60] = 10
    patch = maskcheck.ink_patch(photo, (35, 35, 65, 55), 1.0)
    assert maskcheck.visible(patch) and not maskcheck.visible(np.ones((20, 20, 3)))
    crop = np.full((200, 200, 3), 220, dtype=np.uint8)
    out = maskcheck.plant(crop, patch, (100, 120))
    assert out[130, 110].max() < 40 and (out[:120] == 220).all()
    with pytest.raises(ValueError):
        maskcheck.plant(crop, patch, (190, 120))

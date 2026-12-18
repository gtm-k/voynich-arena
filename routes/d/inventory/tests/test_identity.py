"""Overlaps on one photo: the same drawing, several drawings, and writing that shows in a neighbour."""
from __future__ import annotations

from typing import Any

import pytest

from routes.d.inventory import identity


def row(ident: str, box: list[float], photo: str = "p") -> dict[str, Any]:
    return {"id": ident, "photo": photo, "box": box}


def test_a_box_inside_another_is_the_same_object_on_one_photo_only() -> None:
    large, small = row("a", [0, 0, 1, 1]), row("b", [0.4, 0.4, 0.5, 0.5])
    assert identity.alike(large, small) and identity.alike(small, large)
    assert not identity.alike(large, row("b", [0.4, 0.4, 0.5, 0.5], "q"))


@pytest.mark.parametrize("shared, same", [(0.49, False), (0.51, True)])
def test_half_of_the_smaller_box_decides(shared: float, same: bool) -> None:
    left = 0.4 - 0.2 * shared
    assert identity.alike(row("a", [0, 0, 0.4, 0.5]), row("b", [left, 0, left + 0.2, 0.5])) is same


def test_a_crop_with_two_drawings_is_a_composite_and_gets_no_object() -> None:
    rows = [row("all", [0, 0, 1, 1]), row("one", [0, 0, 0.4, 1]), row("two", [0.6, 0, 1, 1])]
    assert identity.composites(rows) == {"all"}
    assert identity.object_ids(rows) == {"one": "object-one", "two": "object-two"}


def test_two_boxes_of_one_drawing_make_no_composite() -> None:
    rows = [row("all", [0, 0, 1, 1]), row("one", [0.1, 0.1, 0.5, 0.5]), row("two", [0.1, 0.1, 0.5, 0.48])]
    assert identity.composites(rows) == set() and set(identity.object_ids(rows).values()) == {"object-all"}
    assert identity.best(rows) == "two"


def test_writing_that_is_painted_only_in_the_neighbour_shows() -> None:
    first, later = [0.1, 0.1, 0.2, 0.2], [0.5, 0.5, 0.6, 0.6]
    crop = [40, 40, 90, 90]
    assert identity.exposed(crop, [first], [first, later], 100, 100) == 10 * 10
    assert identity.exposed(crop, [first, later], [first, later], 100, 100) == 0
    assert identity.exposed([0, 0, 50, 50], [first], [first, later], 100, 100) == 0
    assert identity.exposed([0, 0, 55, 55], [first], [first, later], 100, 100) == 5 * 5

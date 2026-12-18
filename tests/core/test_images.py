from __future__ import annotations

import json
from pathlib import Path

import pytest

from arena.core import images

PAGES = ["f17r", "f67r1", "f67r2", "f69v", "f70r1", "f70r2", "f70v1", "f70v2", "f88v", "f89r1", "f89r2", "f89v1",
         "f89v2", "f90r1", "f90r2", "f101v", "f102r1", "f102r2", "f85r1", "f85r2", "f86v3", "f86v4", "fRos"]


def one(label: str, others: tuple[str, ...] = ()) -> images.ImageRow:
    return images.map_labels([label, *others], PAGES)[0]


@pytest.mark.parametrize(("label", "pages"), [
    ("17r", "f17r"),
    ("67r", "f67r1 f67r2"),                       # the whole side of a fold-out
    ("69v and 70r", "f69v f70r1 f70r2"),
    ("101v (part) and 102r", "f101v f102r1 f102r2"),   # side with one page name: a part is still that page
    ("85v and 86r (foldout)", "fRos"),
])
def test_certain_labels(label: str, pages: str) -> None:
    row = one(label)
    assert (row.status, row.pages) == ("known", pages)


@pytest.mark.parametrize("label", [
    "70v (part)", "85r (part) 86v (part) (part of 85-86 foldout)", "89v (part) and 90r", "999r", "f17r?", "17r, 18", "",
])
def test_uncertain_labels_are_unknown(label: str) -> None:
    row = one(label)
    assert (row.status, row.pages) == ("unknown", "")


def test_side_shown_by_two_images_is_unknown() -> None:
    rows = images.map_labels(["89v (part) and 90r", "90r"], PAGES)
    assert [r.status for r in rows] == ["unknown", "unknown"]
    assert rows[1].candidates == "f90r1 f90r2"


def test_covers_show_no_page() -> None:
    assert one("[Front cover]").status == "no-page"


def test_names_are_those_of_the_fetch_tool() -> None:
    rows = images.map_labels(["[Front cover]", "69v and 70r"], PAGES)
    assert [r.image for r in rows] == ["002_Front-cover", "003_69v-and-70r"]


def test_manifest_labels_and_round_trip(project: Path, tmp_path: Path) -> None:
    labels = images.read_labels(project / "data/yale-manifest.json")
    rows = images.map_labels(labels, ["f1r", "f70v1", "f70v2"])
    images.write_rows(tmp_path / "x.csv", rows)
    assert images.read_rows(tmp_path / "x.csv") == rows
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"items": [{"label": {}}]}), encoding="utf-8")
    with pytest.raises(images.ImageError):
        images.read_labels(bad)


def test_panel_not_settled_is_open_only_when_every_candidate_is_open() -> None:
    labels = ["70v (part)", "999r", "70v (part) and 999r", "[Spine]"]
    for allowed, status in (({"f70v1", "f70v2"}, "panel not settled"), ({"f70v1"}, "unknown")):
        rows = images.map_labels(labels, PAGES, allowed)
        assert [r.status for r in rows] == [status, "unknown", "unknown", "no-page"]
        assert (rows[0].pages, rows[0].candidates) == ("", "f70v1 f70v2")
        opened = {rows[0].image} if status != "unknown" else set()
        assert images.open_images(rows, allowed) == opened
    assert images.open_images(images.map_labels(labels, PAGES, {"f70v1", "f70v2"}), {"f70v1"}) == set()

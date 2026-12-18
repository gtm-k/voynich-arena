"""Checks on the committed data files, and on the originals with --sealed."""
from __future__ import annotations

from pathlib import Path

import pytest

from arena.core import images, ivtff, manifest, openview, sheets
from tools import prepare

ROOT = Path(__file__).resolve().parents[2]


def originals() -> Path:
    lay = prepare.default_layout()
    here = lay.root / "data/transliteration"
    return here if here.is_dir() else lay.seal / "data/transliteration"


@pytest.mark.sealed
def test_word_counts_of_the_full_file() -> None:
    lines = [x for p in ivtff.read_pages(originals() / "ZL3b-n.txt") for x in p.lines]
    assert sum(len(x.words(comma="join")) for x in lines) == 36278
    assert sum(len(x.words(comma="split")) for x in lines) == 39026


@pytest.mark.sealed
def test_sheet_list_comes_from_the_originals_and_keeps_the_limit() -> None:
    rows = sheets.build_rows(ROOT, originals=originals())
    assert sheets.rows_text(rows).encode() == (ROOT / "data/sheets.csv").read_bytes()
    infos = sheets.page_infos(originals() / "ZL3b-n.txt")
    words, stratum = sheets.sheet_words(infos), sheets.strata(infos)
    reserved = {r.sheet for r in rows if r.use == "reserve"}
    for name in set(stratum.values()):
        group = [s for s in stratum if stratum[s] == name]
        assert 4 * sum(words[s] for s in group if s in reserved) <= sum(words[s] for s in group)


def test_pilot_sheets_are_open() -> None:
    use = {r.page: r.use for r in sheets.read_rows(ROOT / "data/sheets.csv")}
    assert {use[p] for p in sheets.PILOT_PAGES} == {"open"}
    assert len(use) == 227


def test_all_pages_of_a_sheet_have_the_same_use() -> None:
    seen: dict[str, set[tuple[str, str, str]]] = {}
    for r in sheets.read_rows(ROOT / "data/sheets.csv"):
        seen.setdefault(r.sheet, set()).add((r.stratum, r.use, r.split))
    assert all(len(v) == 1 for v in seen.values())


built = pytest.mark.skipif(manifest.load(ROOT)["state"] == "pre-build", reason="prepare.py build has not run yet")


@built
def test_image_pages_file_matches_the_labels() -> None:
    rows = sheets.read_rows(ROOT / "data/sheets.csv")
    labels = images.read_labels(ROOT / "data/yale-manifest.json")
    want = images.map_labels(labels, [r.page for r in rows], sheets.open_pages(rows))
    assert images.read_rows(ROOT / "data/image_pages.csv") == want


@built
def test_open_view() -> None:
    # The images are not in git. Where they are present they are checked too.
    assert openview.check(ROOT, need_images=(ROOT / "data/open/images").is_dir()) == []


def test_manifest() -> None:
    assert manifest.verify(ROOT) == []

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from arena.core import images, manifest, openview, sheets
from tests.conftest import jpeg
from tools import prepare
from tools.prepare import Layout, PrepareError

PILOT = ("f4v",)


def snapshot(root: Path) -> dict[str, str]:
    """Hashes of all files but the manifest, which a build changes on purpose."""
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and p.name != "manifest.json"}


def write_manifest(root: Path, data: dict[str, Any]) -> None:
    (root / "data/manifest.json").write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def layout(project: Path, tmp_path: Path) -> Layout:
    lay = Layout(project, tmp_path / "seal-folder", pilot=PILOT)
    prepare.write_sheets(lay)
    write_manifest(lay.root, {"version": 1, "state": "pre-build", "required": [], "optional": []})
    return lay


def test_count_table_holds_every_stratum(project: Path, tmp_path: Path) -> None:
    table = prepare.reserve_table(Layout(project, tmp_path / "s", pilot=PILOT))
    assert sum(t.words for t in table) == 251
    assert all(4 * t.reserved_words <= t.words for t in table)
    single = next(t for t in table if t.stratum == "P/A")
    assert (single.sheets, single.reserved_sheets, single.reserved_words) == (1, 0, 0)


def test_sheet_list_is_frozen(layout: Layout) -> None:
    prepare.write_sheets(layout)                             # the same list again is fine
    p = layout.root / "data/sheets.csv"
    p.write_text(p.read_text(encoding="utf-8").replace(",reserve,", ",open,"), encoding="utf-8")
    with pytest.raises(PrepareError):
        prepare.write_sheets(layout)
    with pytest.raises(PrepareError):
        prepare.build(layout)
    assert (layout.root / "data/images").is_dir()            # nothing was moved


def test_build_needs_the_sheet_list(project: Path, tmp_path: Path) -> None:
    with pytest.raises(PrepareError):
        prepare.build(Layout(project, tmp_path / "s", pilot=PILOT))
    assert (project / "data/transliteration").is_dir()


def test_seal_inside_the_project_is_refused(project: Path) -> None:
    with pytest.raises(PrepareError):
        Layout(project, project / "data" / "seal")


def test_build_then_restore(layout: Layout) -> None:
    root, before = layout.root, snapshot(layout.root)
    prepare.build(layout)
    for d in ("transliteration", "pages", "images"):
        assert not (root / "data" / d).exists()
        assert any((layout.seal / "data" / d).iterdir())
    assert (root / "owner.pdf").read_bytes() == b"not to be moved"
    rows = {r.page: r for r in sheets.read_rows(root / "data/sheets.csv")}
    reserve = {p for p, r in rows.items() if r.use == "reserve"}
    assert reserve
    for name in ("ZL3b-n.txt", "IT2a-n.txt", "GC2a-n.txt"):
        text = (root / "data/open/text" / name).read_text(encoding="utf-8")
        assert text.startswith("#=IVTFF ")
        assert "a comment about" not in text
        assert not any(f"<{p}" in text for p in reserve)
        assert "<f4r.1," in text
    assert not (root / "data/open/text/RF1b-e.txt").exists()
    shown = {p.stem for p in (root / "data/open/images").iterdir()}
    assert "009_4r" in shown
    assert shown >= {"011_70v-part", "012_70v-part"}         # the panel is not settled, but both pages are open
    assert "002_Front-cover" not in shown
    assert manifest.verify(root, photos=True) == []
    assert manifest.verify(root, originals=layout.seal) == []
    assert "again" in prepare.build(layout)                  # a second run changes nothing
    prepare.restore(layout)
    after = snapshot(root)
    assert {k: v for k, v in after.items() if k in before} == before
    assert not (layout.seal / prepare.JOURNAL).exists()


@pytest.mark.parametrize("stop_after", [0, 1, 7, 30])
def test_restore_after_an_interrupted_build(layout: Layout, monkeypatch: pytest.MonkeyPatch, stop_after: int) -> None:
    before, real, calls = snapshot(layout.root), prepare.transfer, 0

    def stop(src: Path, dst: Path, sha: str) -> None:
        nonlocal calls
        if calls == stop_after:
            raise KeyboardInterrupt
        calls += 1
        real(src, dst, sha)

    monkeypatch.setattr(prepare, "transfer", stop)
    with pytest.raises(KeyboardInterrupt):
        prepare.build(layout)
    monkeypatch.setattr(prepare, "transfer", real)
    prepare.restore(layout)
    assert {k: v for k, v in snapshot(layout.root).items() if k in before} == before


def test_build_resumes_and_restore_resumes(layout: Layout, monkeypatch: pytest.MonkeyPatch) -> None:
    before, real = snapshot(layout.root), prepare.transfer

    def after(n: int) -> None:
        left = [n]

        def stop(src: Path, dst: Path, sha: str) -> None:
            if left[0] == 0:
                raise KeyboardInterrupt
            left[0] -= 1
            real(src, dst, sha)
        monkeypatch.setattr(prepare, "transfer", stop)

    after(5)
    with pytest.raises(KeyboardInterrupt):
        prepare.build(layout)
    monkeypatch.setattr(prepare, "transfer", real)
    prepare.build(layout)
    assert not (layout.root / "data/images").exists()
    after(5)
    with pytest.raises(KeyboardInterrupt):
        prepare.restore(layout)
    monkeypatch.setattr(prepare, "transfer", real)
    prepare.restore(layout)
    assert {k: v for k, v in snapshot(layout.root).items() if k in before} == before


def test_copy_left_on_both_sides_is_handled(layout: Layout) -> None:
    prepare.build(layout)
    name = "data/images/004_1v.jpg"
    (layout.root / "data/images").mkdir()
    shutil.copy(layout.seal / name, layout.root / name)
    prepare.restore(layout)
    assert (layout.root / name).read_bytes().endswith(b"image 4")


def test_changed_or_lost_file_is_reported_and_kept(layout: Layout) -> None:
    prepare.build(layout)
    changed, lost = layout.seal / "data/images/004_1v.jpg", layout.seal / "data/images/005_2r.jpg"
    changed.write_bytes(b"changed")
    lost.unlink()
    with pytest.raises(PrepareError, match="2 files"):
        prepare.restore(layout)
    assert changed.read_bytes() == b"changed"
    assert (layout.seal / prepare.JOURNAL).exists()
    assert (layout.root / "data/images/006_2v.jpg").exists()     # all the others came back


def test_restore_without_a_journal(layout: Layout) -> None:
    with pytest.raises(PrepareError):
        prepare.restore(layout)


# The open-view check, with planted faults

def reserve_page(layout: Layout) -> str:
    return next(r.page for r in sheets.read_rows(layout.root / "data/sheets.csv")
                if r.use == "reserve" and "-" not in (r.it2a, r.gc2a))


@pytest.mark.parametrize("name", ["ZL3b-n.txt", "IT2a-n.txt", "GC2a-n.txt"])
def test_planted_reserve_page_is_caught(layout: Layout, name: str) -> None:
    prepare.build(layout)
    assert openview.check(layout.root) == []
    page = reserve_page(layout)
    source = (layout.seal / "data/transliteration" / name).read_text(encoding="utf-8").split("\n")
    with (layout.root / "data/open/text" / name).open("a", encoding="utf-8") as f:
        f.write(next(x for x in source if x.startswith(f"<{page}.")) + "\n")
    assert any(page in x for x in openview.check(layout.root))


def test_planted_foldout_with_one_reserve_page_is_caught(layout: Layout) -> None:
    prepare.build(layout)
    page = reserve_page(layout)
    path = layout.root / "data/image_pages.csv"
    rows = [images.ImageRow(r.image, r.label, r.status, f"{r.pages} {page}" if r.image == "009_4r" else r.pages,
                            r.candidates) for r in images.read_rows(path)]
    images.write_rows(path, rows)
    assert any("009_4r" in x for x in openview.check(layout.root))


def test_stray_image_and_stray_text_are_caught(layout: Layout) -> None:
    prepare.build(layout)
    (layout.root / "data/open/images/002_Front-cover.jpg").write_bytes(b"x")
    (layout.root / "data/open/images/holiday.jpg").write_bytes(b"x")
    (layout.root / "data/open/text/RF1b-e.txt").write_text("x", encoding="utf-8")
    found = " ".join(openview.check(layout.root))
    assert "002_Front-cover" in found and "holiday" in found and "RF1b-e" in found


def test_missing_open_view_is_not_a_pass(layout: Layout) -> None:
    assert openview.check(layout.root) != []


def test_manifest_reports_a_changed_and_a_lost_file(layout: Layout) -> None:
    prepare.build(layout)
    (layout.root / "data/sheets.csv").write_text("x", encoding="utf-8")
    (layout.root / "data/open/text/ZL3b-n.txt").unlink()
    found = " ".join(manifest.verify(layout.root))
    assert "changed: data/sheets.csv" in found and "missing: data/open/text/ZL3b-n.txt" in found


def test_manifest_entries_have_source_and_licence(layout: Layout) -> None:
    prepare.build(layout)
    data = json.loads((layout.root / "data/manifest.json").read_text(encoding="utf-8"))
    assert {e["kind"] for e in data["optional"]} == {"transliteration", "image", "page-extract"}
    assert all((e["url"] or e["source"]) and e["licence"] and len(e["sha256"]) == 64 for e in data["optional"])


def test_csv_files_hold_names_only(layout: Layout) -> None:
    with (layout.root / "data/sheets.csv").open(encoding="utf-8") as f:
        assert "words" not in next(csv.reader(f))


# Repairs after the phase review

def test_another_root_may_not_restore_or_resume(layout: Layout, tmp_path: Path) -> None:
    prepare.build(layout)
    other = Layout(tmp_path / "worktree", layout.seal, pilot=PILOT)
    shutil.copytree(layout.root, other.root)
    sealed, copy = snapshot(layout.seal), snapshot(other.root)
    for step in (prepare.restore, prepare.build):
        with pytest.raises(PrepareError, match="another project folder"):
            step(other)
    assert snapshot(layout.seal) == sealed and snapshot(other.root) == copy
    prepare.restore(layout)


def rebuild(layout: Layout) -> dict[str, str]:
    prepare.build(layout)
    prepare.restore(layout)
    return snapshot(layout.root / "data/open")


def test_missing_photo_leaves_the_old_view(layout: Layout) -> None:
    view = rebuild(layout)
    (layout.root / "data/images/004_1v.jpg").unlink()
    with pytest.raises(PrepareError, match="004_1v"):
        prepare.build(layout)
    assert snapshot(layout.root / "data/open") == view


@pytest.mark.parametrize("name", ["text/notes.md", "images/mine.png", "images/sub/x.jpg"])
def test_unexpected_file_in_the_view_is_kept_and_stops_the_build(layout: Layout, name: str) -> None:
    rebuild(layout)
    path = layout.root / "data/open" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text("mine", encoding="utf-8")
    before = snapshot(layout.root)
    with pytest.raises(PrepareError, match="not expected"):
        prepare.build(layout)
    assert snapshot(layout.root) == before


def test_rebuild_after_restore_gives_the_same_view(layout: Layout) -> None:
    assert rebuild(layout) == rebuild(layout)


def test_photo_that_is_no_jpeg_is_refused(layout: Layout) -> None:
    (layout.root / "data/images/004_1v.jpg").write_bytes(b"<html>")
    with pytest.raises(PrepareError, match="004_1v"):
        prepare.build(layout)


def test_image_check_wants_the_open_copy_and_no_other_photo(layout: Layout) -> None:
    rebuild(layout)                                      # the originals are back, beside the open view
    shown = layout.root / "data/open/images"
    (shown / "009_4r.jpg").rename(layout.root / "x.jpg")
    assert any("009_4r" in x for x in manifest.verify(layout.root, photos=True))
    (layout.root / "x.jpg").rename(shown / "009_4r.jpg")
    assert manifest.verify(layout.root, photos=True) == []
    (shown / "002_Front-cover.jpg").write_bytes(b"x")
    assert any("002_Front-cover" in x for x in manifest.verify(layout.root, photos=True))


def test_manifest_keeps_the_entries_of_later_phases(layout: Layout) -> None:
    rebuild(layout)
    (layout.root / "data/corpora").mkdir()
    (layout.root / "data/corpora/model.json").write_text("{}", encoding="utf-8")
    data = manifest.load(layout.root)
    mine = {"path": "data/corpora/model.json", "sha256": hashlib.sha256(b"{}").hexdigest()}
    source = {"path": "data/corpora/raw/a.txt", "kind": "corpus", "url": "u", "licence": "l", "sha256": "0" * 64}
    data["required"].append(mine)
    data["optional"].append(source)
    data["corpora"] = "kept"
    write_manifest(layout.root, data)
    prepare.build(layout)
    after = manifest.load(layout.root)
    assert mine in after["required"] and source in after["optional"] and after["corpora"] == "kept"
    assert len(after["required"]) == len({e["path"] for e in after["required"]}) == len(manifest.REQUIRED) + 1


def test_manifest_state_and_required_list(layout: Layout) -> None:
    assert manifest.load(layout.root)["state"] == "pre-build"
    prepare.build(layout)
    data = manifest.load(layout.root)
    assert data["state"] == "built" and manifest.verify(layout.root) == []
    lost = data["required"].pop()
    write_manifest(layout.root, data)
    assert any(lost["path"] in x for x in manifest.verify(layout.root))
    write_manifest(layout.root, {**data, "state": "?"})
    assert any("state" in x for x in manifest.verify(layout.root))


def test_manifest_is_not_written_without_a_required_file(layout: Layout) -> None:
    before = (layout.root / "data/manifest.json").read_bytes()
    with pytest.raises(PrepareError, match="image_pages"):
        prepare._write_manifest(layout, [])
    assert (layout.root / "data/manifest.json").read_bytes() == before


def test_page_extracts_name_their_source(layout: Layout) -> None:
    prepare.build(layout)
    found = {(e["url"], e["source"]) for e in manifest.load(layout.root)["optional"] if e["kind"] == "page-extract"}
    assert found == {(None, "extracted from the owner's PDF")}


def test_copy_branch_when_rename_fails(layout: Layout, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_: object) -> None:
        raise OSError("another drive")

    before = snapshot(layout.root)
    monkeypatch.setattr(prepare.os, "rename", refuse)
    prepare.build(layout)
    assert not (layout.root / "data/images").exists()
    prepare.restore(layout)
    assert {k: v for k, v in snapshot(layout.root).items() if k in before} == before
    src, dst = layout.root / "data/images/004_1v.jpg", layout.seal / "x.jpg"
    with pytest.raises(PrepareError):
        prepare.transfer(src, dst, "0" * 64)
    assert src.exists() and not dst.exists()             # a bad copy never becomes the target


# Second repair

def test_photo_that_is_not_published_is_never_deleted(layout: Layout) -> None:
    rebuild(layout)
    mine = layout.root / "data/open/images/002_Front-cover.jpg"
    mine.write_bytes(jpeg("my own picture"))
    before = snapshot(layout.root)
    with pytest.raises(PrepareError, match="not expected"):
        prepare.build(layout)
    assert snapshot(layout.root) == before


def test_image_check_compares_full_names_and_wants_a_hash_for_each(layout: Layout) -> None:
    rebuild(layout)
    shown = layout.root / "data/open/images"
    (shown / "009_4r.jpeg").write_bytes(b"x")                                 # an extra file with the same stem
    assert any("009_4r.jpeg" in x for x in manifest.verify(layout.root, photos=True))
    (shown / "009_4r.jpg").unlink()                                           # and now in place of the right one
    assert len([x for x in manifest.verify(layout.root, photos=True) if "009_4r" in x]) >= 2
    (shown / "009_4r.jpeg").unlink()
    shutil.copyfile(layout.root / "data/images/009_4r.jpg", shown / "009_4r.jpg")
    assert manifest.verify(layout.root, photos=True) == []
    data = manifest.load(layout.root)
    data["optional"] = [e for e in data["optional"] if not e["path"].endswith("/009_4r.jpg")]
    write_manifest(layout.root, data)
    assert any("009_4r.jpg" in x for x in manifest.verify(layout.root, photos=True))


def test_a_folder_in_place_of_a_photo_is_a_fault(layout: Layout) -> None:
    rebuild(layout)
    photo = layout.root / "data/open/images/009_4r.jpg"
    photo.unlink()
    photo.mkdir()
    assert any("009_4r.jpg" in x for x in manifest.verify(layout.root, photos=True))


def test_truncated_photo_is_refused(layout: Layout) -> None:
    path = layout.root / "data/images/004_1v.jpg"
    path.write_bytes(path.read_bytes()[:400])
    with pytest.raises(PrepareError, match="004_1v"):
        prepare.build(layout)


def test_part_file_is_never_published_or_listed(layout: Layout) -> None:
    path = layout.root / "data/images/004_1v.jpg"
    part = path.with_suffix(".part")
    shutil.copyfile(path, part)
    prepare.build(layout)
    assert not list((layout.root / "data/open").rglob("*.part"))
    assert not any(e["path"].endswith(".part") for e in manifest.load(layout.root)["optional"])
    prepare.restore(layout)
    assert part.exists()
    path.unlink()
    with pytest.raises(PrepareError, match="004_1v"):
        prepare.build(layout)

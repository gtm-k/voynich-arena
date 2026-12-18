"""Prepare the data: count words, freeze the sheet list, build the open view, and move the originals away.

    python tools/prepare.py count      word counts by sheet and the reserve table (writes nothing)
    python tools/prepare.py sheets     write data/sheets.csv; refuses to change a list that exists
    python tools/prepare.py build      write the open view and the manifest, then move the originals to the seal
    python tools/prepare.py restore    move the originals back; also after an interrupted build

This tool alone reads the originals. Each file that moves is in a journal, with its SHA-256, before the
first move. "build" and "restore" can be run again after an interruption and go on where they stopped.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from arena.core import images, ivtff, manifest, openview, sheets  # noqa: E402
from arena.core.files import sha256, write_text  # noqa: E402
from arena.core.seal import default_seal  # noqa: E402

JOURNAL = "journal.json"
MOVED = ("transliteration", "pages", "images")
TEXT_URL = "https://www.voynich.nu/data/"


class PrepareError(RuntimeError):
    """The step stopped. The message says what to do."""


@dataclass(frozen=True)
class Layout:
    root: Path
    seal: Path
    pilot: Sequence[str] = sheets.PILOT_PAGES

    def __post_init__(self) -> None:
        if self.seal.resolve().is_relative_to(self.root.resolve()):
            raise PrepareError("the seal folder must be outside the project")

    @property
    def data(self) -> Path:
        return self.root / "data"


def default_layout() -> Layout:
    return Layout(Path(__file__).resolve().parents[1], default_seal())


# count and sheets

@dataclass(frozen=True)
class StratumCount:
    stratum: str
    sheets: int
    words: int
    reserved_sheets: int
    reserved_words: int


def reserve_table(lay: Layout) -> list[StratumCount]:
    infos = sheets.page_infos(lay.data / "transliteration" / "ZL3b-n.txt")
    words, stratum = sheets.sheet_words(infos), sheets.strata(infos)
    taken = sheets.draw_reserve(infos, lay.pilot)
    out = []
    for name in sorted(set(stratum.values())):
        group = [s for s in stratum if stratum[s] == name]
        held = [s for s in group if s in taken]
        out.append(StratumCount(name, len(group), sum(words[s] for s in group),
                                len(held), sum(words[s] for s in held)))
    return out


def write_sheets(lay: Layout) -> str:
    path, rows = lay.data / "sheets.csv", sheets.build_rows(lay.root, lay.pilot)
    if path.exists():
        if path.read_text(encoding="utf-8") != sheets.rows_text(rows):
            raise PrepareError("data/sheets.csv exists and differs from the rule. It is frozen: find out why first")
        return "data/sheets.csv is already there and agrees with the rule"
    sheets.write_rows(path, rows)
    return f"wrote data/sheets.csv: {len(rows)} pages"


def count_report(lay: Layout) -> str:
    infos = sheets.page_infos(lay.data / "transliteration" / "ZL3b-n.txt")
    words, stratum = sheets.sheet_words(infos), sheets.strata(infos)
    out = [f"words, uncertain spaces joined: {sum(words.values())}", "", "sheet stratum words"]
    out += [f"{s:5} {stratum[s]:7} {words[s]:6}" for s in sorted(words)]
    out += ["", "stratum sheets words reserved-sheets reserved-words share"]
    for t in reserve_table(lay):
        share = f"{100 * t.reserved_words / t.words:.1f}%" if t.words else "-"
        out.append(f"{t.stratum:7} {t.sheets:6} {t.words:5} {t.reserved_sheets:15} {t.reserved_words:14} {share}")
    rows = images.map_labels(images.read_labels(lay.data / "yale-manifest.json"), [i.page for i in infos])
    out += ["", f"photos by label: {dict(Counter(r.status for r in rows))}"]
    return "\n".join(out)


# build

def _write_open_view(lay: Layout) -> None:
    rows = sheets.read_rows(lay.data / "sheets.csv")
    allowed = sheets.open_pages(rows)
    photo_rows = images.map_labels(images.read_labels(lay.data / "yale-manifest.json"), [r.page for r in rows], allowed)
    text_dir, image_dir = lay.data / "open" / "text", lay.data / "open" / "images"
    # All checks come before the first change.
    source = lay.data / "images"
    if lost := [r.image for r in photo_rows if not images.is_jpeg(source / f"{r.image}.jpg")]:
        raise PrepareError(f"photos are missing in data/images, or are no whole JPEG files: {lost[:5]}")
    shown = {f"{x}.jpg" for x in images.open_images(photo_rows, allowed)}
    texts = {n: ivtff.filter_pages(lay.data / "transliteration" / n, allowed) for n in openview.OPEN_TEXTS}
    ours = {text_dir / n for n in texts} | {image_dir / name for name in shown}
    old = [p for p in (lay.data / "open").rglob("*") if p.is_file()]
    if strange := sorted(p.relative_to(lay.root).as_posix() for p in set(old) - ours):
        raise PrepareError(f"files are not expected in the open view, so it is not replaced: {strange[:5]}")
    for p in old:
        p.unlink()
    image_dir.mkdir(parents=True, exist_ok=True)
    images.write_rows(lay.data / "image_pages.csv", photo_rows)
    for name, text in texts.items():
        write_text(text_dir / name, text)
    for name in shown:
        shutil.copyfile(source / name, image_dir / name)


def _optional_entries(lay: Layout, files: list[dict[str, str]]) -> list[dict[str, Any]]:
    items = json.loads((lay.data / "yale-manifest.json").read_text(encoding="utf-8"))["items"]
    labels = images.read_labels(lay.data / "yale-manifest.json")
    url = {images.image_name(i, label): item["items"][0]["items"][0]["body"]["id"]
           for i, (label, item) in enumerate(zip(labels, items, strict=True), 2)}
    out: list[dict[str, Any]] = []
    for f in files:
        path = Path(f["path"])
        if path.suffix == ".part":            # an unfinished download: it goes into the seal, but is no source
            continue
        if path.parts[1] == "transliteration":
            kind, source = "transliteration", TEXT_URL + path.name
        elif path.parts[1] == "images":
            kind, source = "image", url.get(path.stem, "")
        else:
            out.append({"path": f["path"], "kind": "page-extract", "url": None, "licence": "images",
                        "source": "extracted from the owner's PDF", "sha256": f["sha256"]})
            continue
        if not source:
            raise PrepareError(f"{path.as_posix()} has no source in the Yale manifest")
        licence = "transliterations" if kind == "transliteration" else "images"
        out.append({"path": f["path"], "kind": kind, "url": source, "licence": licence, "sha256": f["sha256"]})
    return out


def _write_manifest(lay: Layout, files: list[dict[str, str]]) -> None:
    """Refresh the entries of this tool. Entries that later phases added are kept."""
    if absent := [p for p in manifest.REQUIRED if not (lay.root / p).is_file()]:
        raise PrepareError(f"required files are missing, so the manifest is not written: {absent}")
    path, mine = lay.data / "manifest.json", tuple(f"data/{d}/" for d in MOVED)
    data: dict[str, Any] = manifest.load(lay.root) if path.exists() else {"version": 1}
    data["state"] = "built"
    data["required"] = ([{"path": p, "sha256": sha256(lay.root / p)} for p in manifest.REQUIRED]
                        + [e for e in data.get("required", []) if e["path"] not in manifest.REQUIRED])
    data["optional"] = (_optional_entries(lay, files)
                        + [e for e in data.get("optional", []) if not e["path"].startswith(mine)])
    write_text(path, json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def transfer(src: Path, dst: Path, sha: str) -> None:
    """Move one file. The source goes only when a target with the right hash is in place."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.rename(src, dst)
    except OSError:  # another drive, or the target exists: copy, check, then delete
        if not dst.exists():
            part = dst.with_name(dst.name + ".part")
            shutil.copy2(src, part)
            if sha256(part) != sha:
                part.unlink()
                raise PrepareError(f"{src.name}: the copy has another content; the source is kept") from None
            os.replace(part, dst)
        if sha256(dst) != sha:
            raise PrepareError(f"{dst.name}: the target has another content; both files are kept") from None
        src.unlink()


def _move_all(files: list[dict[str, str]], source: Path, target: Path) -> list[str]:
    """Move each journal entry that still needs it. Returns the files that are lost or changed."""
    faults = []
    for f in files:
        src, dst = source / f["path"], target / f["path"]
        if src.is_file():
            if sha256(src) != f["sha256"] or (dst.is_file() and sha256(dst) != f["sha256"]):
                faults.append(f["path"])
            else:
                transfer(src, dst, f["sha256"])
        elif not dst.is_file() or sha256(dst) != f["sha256"]:
            faults.append(f["path"])
    return faults


def _drop_empty(top: Path) -> None:
    if top.is_dir():
        for folder in sorted((p for p in top.rglob("*") if p.is_dir()), key=lambda p: -len(p.parts)):
            if not any(folder.iterdir()):
                folder.rmdir()
        if not any(top.iterdir()):
            top.rmdir()


def _check_open(lay: Layout) -> None:
    if faults := openview.check(lay.root):
        raise PrepareError("the open view failed its check, so nothing more is moved:\n  "
                           + "\n  ".join(faults[:20]))


def _read_journal(lay: Layout) -> list[dict[str, str]]:
    """The files of the journal. Only the project folder that they came from may move them."""
    data = json.loads((lay.seal / JOURNAL).read_text(encoding="utf-8"))
    if data.get("root") != str(lay.root.resolve()):
        raise PrepareError(f"the originals came from another project folder, so nothing is moved: {data.get('root')}")
    files: list[dict[str, str]] = data["files"]
    return files


def build(lay: Layout) -> str:
    journal = lay.seal / JOURNAL
    again = journal.exists()
    if again:
        files = _read_journal(lay)
        _check_open(lay)
    else:
        if not (lay.data / "sheets.csv").exists():
            raise PrepareError("data/sheets.csv is missing: run 'sheets' and commit it first")
        if absent := [d for d in MOVED if not (lay.data / d).is_dir()]:
            raise PrepareError(f"originals are missing under data: {absent}")
        if lay.seal.exists() and any(lay.seal.iterdir()):
            raise PrepareError("the seal folder has files but no journal: look at it by hand")
        write_sheets(lay)  # stops if the frozen list no longer agrees with the originals
        _write_open_view(lay)
        _check_open(lay)
        paths = sorted(p for d in MOVED for p in (lay.data / d).rglob("*") if p.is_file())
        files = [{"path": p.relative_to(lay.root).as_posix(), "sha256": sha256(p)} for p in paths]
        _write_manifest(lay, files)
        entry = {"version": 1, "root": str(lay.root.resolve()), "files": files}
        write_text(journal, json.dumps(entry, indent=1) + "\n")
    if faults := _move_all(files, lay.root, lay.seal):
        raise PrepareError(f"{len(faults)} files are lost or changed, first: {faults[:5]}. "
                           "Run 'restore' to undo")
    for d in MOVED:
        _drop_empty(lay.data / d)
    if left := [d for d in MOVED if (lay.data / d).exists()]:
        raise PrepareError(f"files that are not in the journal remain under data: {left}")
    shown = sum(1 for _ in (lay.data / "open" / "images").iterdir())
    return f"{'checked again' if again else 'built'}: {len(files)} originals in the seal, {shown} open photos"


def restore(lay: Layout) -> str:
    journal = lay.seal / JOURNAL
    if not journal.exists():
        raise PrepareError("no journal in the seal folder, so there is nothing to restore")
    files = _read_journal(lay)
    if faults := _move_all(files, lay.seal, lay.root):
        raise PrepareError(f"{len(faults)} files are lost or changed, first: {faults[:5]}. "
                           "All others are back. The journal stays")
    journal.unlink()
    _drop_empty(lay.seal)
    return f"restored {len(files)} originals"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["count", "sheets", "build", "restore"])
    steps = {"count": count_report, "sheets": write_sheets, "build": build, "restore": restore}
    step = steps[ap.parse_args().step]
    try:
        print(step(default_layout()))
    except (PrepareError, sheets.SheetError, images.ImageError, ivtff.IvtffError) as e:
        print(f"stopped: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

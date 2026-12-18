"""Check that the open view shows open pages only. The check is by page name, not by text."""
from __future__ import annotations

import re
from pathlib import Path

from arena.core import images, sheets

OPEN_TEXTS = ("ZL3b-n.txt", "IT2a-n.txt", "GC2a-n.txt")


def check_text(path: Path, allowed: set[str]) -> list[str]:
    """Uses its own loose pattern, so a line that the reader would refuse is found too."""
    out, pages = [], 0
    for n, row in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if not row.strip() or row.startswith("#"):
            continue
        m = re.match(r"<(f\w+)[.>]", row)
        if not m:
            out.append(f"{path.name}:{n}: line without a page name")
        elif m.group(1) not in allowed:
            out.append(f"{path.name}:{n}: page {m.group(1)} is not open")
        else:
            pages += 1
    return out or ([] if pages else [f"{path.name}: holds no page"])


def image_files(root: Path) -> set[str]:
    """The full names of the photos that belong in the open view."""
    allowed = sheets.open_pages(sheets.read_rows(root / "data" / "sheets.csv"))
    return {f"{x}.jpg" for x in images.open_images(images.read_rows(root / "data" / "image_pages.csv"), allowed)}


def check(root: Path, need_images: bool = True) -> list[str]:
    """Every fault found; an empty list is a pass. A missing file is a fault."""
    data, out = root / "data", []
    for need in (data / "sheets.csv", data / "image_pages.csv", data / "open" / "text"):
        if not need.exists():
            return [f"missing: {need.relative_to(root).as_posix()}"]
    allowed = sheets.open_pages(sheets.read_rows(data / "sheets.csv"))
    texts = {p.name: p for p in (data / "open" / "text").iterdir()}
    out += [f"missing: data/open/text/{n}" for n in OPEN_TEXTS if n not in texts]
    out += [f"not expected in data/open/text: {n}" for n in sorted(texts) if n not in OPEN_TEXTS]
    for n in OPEN_TEXTS:
        if n in texts:
            out += check_text(texts[n], allowed)
    fine, known = image_files(root), {f"{r.image}.jpg" for r in images.read_rows(data / "image_pages.csv")}
    folder = data / "open" / "images"
    present = {p.name for p in folder.iterdir()} if folder.is_dir() else set()
    for name in sorted(present - fine):
        why = "shows a page that is not open, or is not settled" if name in known else "is not in image_pages.csv"
        out.append(f"open image {name} {why}")
    if need_images:
        out += [f"open image {n} is missing" for n in sorted(fine - present)]
    return out

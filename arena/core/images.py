"""Which pages each photo shows, read from the labels of the Yale manifest.

A photo can show a fold-out or two pages. A label that does not settle the pages is "unknown", and an
unknown photo stays out of the open view. "candidates" lists the pages that its label could mean. When all of
them are open, the status is "panel not settled" and the photo is in the open view.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import astuple, dataclass, fields
from pathlib import Path

from PIL import Image

from arena.core.files import csv_text, read_csv, write_text

# The transliteration calls the six-page drawing on 85v and 86r "fRos": its page comment names these sides.
EXTRA_SIDES = {"85v": ["fRos"], "86r": ["fRos"]}
PANEL = "panel not settled"
NO_PAGE = {"[Front cover]", "[Inside front cover]", "[Back flyleaf recto]",
           "[Back flyleaf verso-inside back cover]", "[Head]", "[Tail]", "[Fore-edge]", "[Spine]", "[Back cover]"}
SIDE = re.compile(r"(\d+[rv])( \(part\))?")
LABEL = re.compile(r"\d+[rv](?: \(part\))?(?: (?:and )?\d+[rv](?: \(part\))?)*")


class ImageError(ValueError):
    """The manifest or a label cannot be read."""


@dataclass(frozen=True)
class ImageRow:
    image: str       # file name without its ending
    label: str
    status: str      # known, unknown, panel not settled or no-page
    pages: str       # page names with spaces between; empty unless the status is "known"
    candidates: str


def image_name(index: int, label: str) -> str:
    """File name of photo number "index" (the first one is 2, as in the PDF)."""
    return f"{index:03d}_" + re.sub(r"[^0-9A-Za-z]+", "-", label).strip("-")


def read_labels(manifest: Path) -> list[str]:
    items = json.loads(manifest.read_text(encoding="utf-8"))["items"]
    try:
        return [str(next(iter(i["label"].values()))[0]) for i in items]
    except (StopIteration, KeyError, IndexError) as e:
        raise ImageError(f"{manifest.name}: a photo has no label") from e


def _sides(pages: Iterable[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {k: list(v) for k, v in EXTRA_SIDES.items()}
    for p in pages:
        if m := re.fullmatch(r"f(\d+[rv])\d?", p):
            out.setdefault(m.group(1), []).append(p)
    return out


def _parse(label: str) -> list[tuple[str, bool]]:
    """(side, is it only a part) for each side in the label; empty when the label has another form."""
    core = label.replace(" (part of 85-86 foldout)", "").replace(" (foldout)", "")
    if not LABEL.fullmatch(core):
        return []
    return [(m.group(1), bool(m.group(2))) for m in SIDE.finditer(core)]


def is_jpeg(path: Path) -> bool:
    """Is it a JPEG file that can be decoded to its end?"""
    try:
        with Image.open(path, formats=["JPEG"]) as im:
            im.load()
            return im.format == "JPEG"
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        return False


def map_labels(labels: Sequence[str], pages: Sequence[str], open_pages: set[str] | None = None) -> list[ImageRow]:
    """One row for each photo. The status "panel not settled" needs the open pages."""
    sides, order = _sides(pages), {p: n for n, p in enumerate(pages)}
    parsed = [_parse(x) for x in labels]
    shown = Counter(s for sds in parsed for s, _ in sds)
    out = []
    for i, (label, found) in enumerate(zip(labels, parsed, strict=True), 2):
        names = sorted({p for s, _ in found for p in sides.get(s, []) if p in order}, key=order.__getitem__)
        certain = bool(found)
        for side, part in found:
            panels = [p for p in sides.get(side, []) if p in order]
            # A side with several page names is settled only by one photo that shows all of it.
            if not panels or (len(panels) > 1 and (part or shown[side] > 1)):
                certain = False
            if not panels:                       # one side without a match leaves the whole label without candidates
                names = []
                break
        status = "no-page" if label in NO_PAGE else "known" if certain else "unknown"
        if status == "unknown" and names and open_pages is not None and set(names) <= open_pages:
            status = PANEL
        text = " ".join(names)
        out.append(ImageRow(image_name(i, label), label, status, text if certain else "", text))
    return out


def write_rows(path: Path, rows: Sequence[ImageRow]) -> None:
    write_text(path, csv_text([f.name for f in fields(ImageRow)], [astuple(r) for r in rows]))


def read_rows(path: Path) -> list[ImageRow]:
    return [ImageRow(**r) for r in read_csv(path)]


def open_images(rows: Iterable[ImageRow], open_pages: set[str]) -> set[str]:
    """Photos that show at least one page, when every page that they show or may show is open."""
    shown = {r.image: set((r.pages if r.status == "known" else r.candidates).split())
             for r in rows if r.status in ("known", PANEL)}
    return {name for name, pages in shown.items() if pages and pages <= open_pages}


def closed_images(rows: Iterable[ImageRow], open_pages: set[str]) -> set[str]:
    """Photos that show, or may show, a reserve page. Photos without a page are not in this set."""
    rows = list(rows)
    return {r.image for r in rows if r.status != "no-page"} - open_images(rows, open_pages)

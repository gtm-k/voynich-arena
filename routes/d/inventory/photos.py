"""The open photos of the herbal, pharma and zodiac pages, and the panels that a model gets to see.

A photo is used only when every page that it shows, or may show, is open in data/sheets.csv.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

SECTIONS = {"H": "herbal", "P": "pharma", "Z": "zodiac"}
PANEL_HEIGHT = 2000               # pixels of a panel as the model gets it
OVERLAP = 0.25                    # part of a panel that its right neighbour shows again


@dataclass(frozen=True)
class Photo:
    name: str
    pages: tuple[str, ...]        # the pages that it shows; if not settled, the pages that it may show
    settled: bool
    kind: str                     # herbal, pharma or zodiac, or "mixed" for a fold-out that shows two of them


@dataclass(frozen=True)
class Panel:
    """A part of a photo, full height, as fractions of the photo's width."""
    photo: str
    left: float
    right: float


def select(root: Path) -> list[Photo]:
    """Photos of sections H, P and Z whose every page is open."""
    with (root / "data/sheets.csv").open(encoding="utf-8") as f:
        pages = {r["page"]: r for r in csv.DictReader(f)}
    out: list[Photo] = []
    with (root / "data/image_pages.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            names = tuple((r["pages"] or r["candidates"]).split())
            kinds = {pages[p]["section"] for p in names}
            if not kinds & set(SECTIONS) or any(pages[p]["use"] != "open" for p in names):
                continue
            kind = "mixed" if len(kinds) > 1 else SECTIONS[min(kinds)]
            out.append(Photo(r["image"], names, bool(r["pages"]), kind))
    return out


def sheets(root: Path) -> dict[str, str]:
    """Page -> sheet."""
    with (root / "data/sheets.csv").open(encoding="utf-8") as f:
        return {r["page"]: r["sheet"] for r in csv.DictReader(f)}


def panels(name: str, width: int, height: int) -> list[Panel]:
    """One panel for a photo of one page; overlapping panels of about one page for a fold-out."""
    n = 1 if width < 1.1 * height else round(width / height / 0.75)
    share = 1 / (1 + (n - 1) * (1 - OVERLAP))
    return [Panel(name, k * share * (1 - OVERLAP), min(1.0, k * share * (1 - OVERLAP) + share)) for k in range(n)]


def write_panel(photos: Path, panel: Panel, target: Path) -> None:
    """Write the panel as a JPEG under a name that says nothing about the page, without metadata."""
    with Image.open(photos / f"{panel.photo}.jpg") as im:
        w, h = im.size
        part = im.convert("RGB").crop((round(panel.left * w), 0, round(panel.right * w), h))
    part.info.clear()             # Pillow would copy a comment of the photo into the new file
    part = part.resize((round(part.width * PANEL_HEIGHT / h), PANEL_HEIGHT), Image.Resampling.LANCZOS)
    part.save(target, quality=92)

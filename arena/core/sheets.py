"""Sheets, strata, the closed reserve and the fit/validation split.

The rules are fixed before any other statistic on the text. Only word counts by page are used.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import astuple, dataclass, fields
from pathlib import Path

from arena.core import images, ivtff
from arena.core.files import csv_text, read_csv, write_text

PILOT_PAGES = ("f7v", "f55v", "f39r", "f79r", "f112v")
# Pages of ZL3b that the other files do not hold. Any other difference in names is an error.
KNOWN_ABSENT = {"IT2a": {"f116v", "fRos"}, "GC2a": {"f116v"}}


class SheetError(ValueError):
    """A page, sheet or name does not fit the contract."""


@dataclass(frozen=True)
class PageInfo:
    page: str
    sheet: str
    section: str
    language: str
    words: int  # all loci, uncertain spaces joined


@dataclass(frozen=True)
class SheetRow:
    page: str
    sheet: str
    section: str
    language: str
    stratum: str   # section/language with most words of the sheet
    it2a: str      # page name in that file, "-" if it has no such page
    gc2a: str
    images: str    # photos whose label names this side of the leaf
    use: str       # open or reserve
    split: str     # fit or validation, "-" for reserve sheets


def reserve_key(sheet: str) -> str:
    return hashlib.sha256(f"voynich-arena-v1:{sheet}".encode()).hexdigest()


def split_key(sheet: str) -> str:
    return hashlib.sha256(f"voynich-split-v1:{sheet}".encode()).hexdigest()


def page_infos(zl_path: Path) -> list[PageInfo]:
    out = []
    for p in ivtff.read_pages(zl_path):
        if "Q" not in p.var or "B" not in p.var:
            raise SheetError(f"{p.name}: no quire or bifolio in the page header")
        words = sum(len(x.words(comma="join")) for x in p.lines)
        out.append(PageInfo(p.name, p.var["Q"] + p.var["B"], p.var.get("I", "-"), p.var.get("L", "-"), words))
    return out


def strata(infos: Iterable[PageInfo]) -> dict[str, str]:
    """Sheet -> the section/language pair that holds most of its words; a tie takes the alphabetically first."""
    count: dict[str, Counter[str]] = defaultdict(Counter)
    for i in infos:
        count[i.sheet][f"{i.section}/{i.language}"] += i.words
    return {s: min(c, key=lambda k: (-c[k], k)) for s, c in count.items()}


def sheet_words(infos: Iterable[PageInfo]) -> dict[str, int]:
    out: Counter[str] = Counter()
    for i in infos:
        out[i.sheet] += i.words
    return dict(out)


def draw_reserve(infos: Sequence[PageInfo], pilot: Sequence[str] = PILOT_PAGES) -> set[str]:
    sheet_of = {i.page: i.sheet for i in infos}
    if missing := [p for p in pilot if p not in sheet_of]:
        raise SheetError(f"pilot pages are not in the transliteration: {missing}")
    never, words = {sheet_of[p] for p in pilot}, sheet_words(infos)
    members: dict[str, list[str]] = defaultdict(list)
    for sheet, stratum in strata(infos).items():
        members[stratum].append(sheet)
    taken: set[str] = set()
    for group in members.values():
        if len(group) < 2:
            continue
        total, used = sum(words[s] for s in group), 0
        for s in sorted(group, key=reserve_key):
            if s not in never and 4 * (used + words[s]) <= total:
                taken.add(s)
                used += words[s]
    return taken


def draw_validation(stratum_of: Mapping[str, str], reserved: set[str]) -> set[str]:
    """In each stratum the first 30% of the open sheets in hash order, rounded to the nearest whole sheet."""
    members: dict[str, list[str]] = defaultdict(list)
    for sheet, stratum in stratum_of.items():
        if sheet not in reserved:
            members[stratum].append(sheet)
    return {s for g in members.values() for s in sorted(g, key=split_key)[: (3 * len(g) + 5) // 10]}


def _match(zl: Sequence[str], other: Path, absent: set[str]) -> set[str]:
    names = {p.name for p in ivtff.read_pages(other)}
    if extra := sorted(names - set(zl)):
        raise SheetError(f"{other.name}: pages with no match in ZL3b: {extra}")
    if lost := sorted(set(zl) - names - absent):
        raise SheetError(f"{other.name}: pages of ZL3b are missing: {lost}")
    return names


def build_rows(root: Path, pilot: Sequence[str] = PILOT_PAGES, originals: Path | None = None) -> list[SheetRow]:
    """The sheet list, made from the transliterations under root/data or in the given folder."""
    folder = originals or root / "data" / "transliteration"
    infos = page_infos(folder / "ZL3b-n.txt")
    names = [i.page for i in infos]
    it2a = _match(names, folder / "IT2a-n.txt", KNOWN_ABSENT["IT2a"])
    gc2a = _match(names, folder / "GC2a-n.txt", KNOWN_ABSENT["GC2a"])
    stratum, taken = strata(infos), draw_reserve(infos, pilot)
    validation = draw_validation(stratum, taken)
    photos: dict[str, list[str]] = defaultdict(list)
    for row in images.map_labels(images.read_labels(root / "data" / "yale-manifest.json"), names):
        if row.status == "unknown" and not row.candidates and re.search(r"\d", row.label):
            raise SheetError(f"photo label with no matching page: {row.label}")
        for p in row.candidates.split():
            photos[p].append(row.image)
    return [SheetRow(i.page, i.sheet, i.section, i.language, stratum[i.sheet],
                     i.page if i.page in it2a else "-", i.page if i.page in gc2a else "-",
                     " ".join(photos[i.page]) or "-",
                     "reserve" if i.sheet in taken else "open",
                     "-" if i.sheet in taken else "validation" if i.sheet in validation else "fit")
            for i in infos]


def write_rows(path: Path, rows: Sequence[SheetRow]) -> None:
    write_text(path, rows_text(rows))


def rows_text(rows: Sequence[SheetRow]) -> str:
    return csv_text([f.name for f in fields(SheetRow)], [astuple(r) for r in rows])


def read_rows(path: Path) -> list[SheetRow]:
    rows = [SheetRow(**r) for r in read_csv(path)]
    if bad := [r.page for r in rows if r.use not in ("open", "reserve")]:
        raise SheetError(f"{path.name}: use is neither open nor reserve for {bad}")
    return rows


def open_pages(rows: Iterable[SheetRow]) -> set[str]:
    return {r.page for r in rows if r.use == "open"}

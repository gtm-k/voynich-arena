"""IVTFF reader: pages, their variables, loci and cleaned words.

In IVTFF "." is a certain space and "," an uncertain one. A line that cannot be read is an error,
because a line that is dropped in silence changes every count.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

Mode = Literal["split", "join"]

PAGE = re.compile(r"^<(f\w+)>\s*(.*)$")
LOCUS = re.compile(r"^<(f\w+)\.(\w+),(.)(\w\w?)(?:;(\w))?>\s*(.*)$")
VARIABLE = re.compile(r"\$(\w+)=([^\s>]*)")


class IvtffError(ValueError):
    """The file is not readable as IVTFF."""


@dataclass
class Line:
    page: str
    num: str
    marker: str
    kind: str  # P0 paragraph, Lx label, Cx circular, Rx radial
    raw: str
    fold_case: bool = True

    @property
    def para_start(self) -> bool:
        return "<%>" in self.raw

    @property
    def para_end(self) -> bool:
        return "<$>" in self.raw

    def words(self, comma: Mode = "split", gap: Mode = "split") -> list[str]:
        """Cleaned words. comma: the uncertain space. gap: the drawing gap <->."""
        t = re.sub(r"<!.*?>", "", self.raw)
        t = t.replace("<%>", "").replace("<$>", "").replace("<~>", ".")
        t = t.replace("<->", "." if gap == "split" else "")
        t = re.sub(r"<.*?>", "", t)
        t = re.sub(r"\[([^:\]]*):[^\]]*\]", r"\1", t)  # first reading of an uncertain glyph
        t = re.sub(r"@\d+;", "?", t)                   # rare glyph
        t = re.sub(r"[{}']", "", t)
        t = t.replace(",", "." if comma == "split" else "")
        if self.fold_case:
            t = t.lower()
        return [w for w in re.split(r"[.\s]+", t) if w]


@dataclass
class Page:
    name: str
    var: dict[str, str]
    lines: list[Line] = field(default_factory=list)


def read_pages(path: Path) -> list[Page]:
    """All pages in file order. The v101 alphabet uses letter case, so its case is kept."""
    rows = path.read_text(encoding="utf-8").split("\n")
    head = re.match(r"#=IVTFF\s+(\S+)", rows[0])
    if not head:
        raise IvtffError(f"{path.name}: the first line is not an IVTFF format line")
    fold = head.group(1).startswith("Eva")
    pages: list[Page] = []
    seen: set[str] = set()
    for n, row in enumerate(rows, 1):
        if row.startswith("#") or not row.strip():
            continue
        if m := LOCUS.match(row):
            page, num, marker, kind, _, raw = m.groups()
            if not pages or pages[-1].name != page:
                raise IvtffError(f"{path.name}:{n}: locus of {page} is not under its page header")
            pages[-1].lines.append(Line(page, num, marker, kind, raw, fold))
        elif m := PAGE.match(row):
            if m.group(1) in seen:
                raise IvtffError(f"{path.name}:{n}: page {m.group(1)} appears twice")
            seen.add(m.group(1))
            found = VARIABLE.findall(m.group(2))
            if bad := [f"${k}={v}" for k, v in found if len(k) != 1 or len(v) != 1]:
                raise IvtffError(f"{path.name}:{n}: page variables must have one character: {bad}")
            pages.append(Page(m.group(1), dict(found)))
        else:
            raise IvtffError(f"{path.name}:{n}: line is neither a page header, a locus nor a comment")
    return pages


def filter_pages(path: Path, keep: set[str]) -> str:
    """The file's text with only the kept pages. Comments inside pages go, because they can describe others."""
    read_pages(path)  # refuses a file that this reader cannot fully parse
    out: list[str] = []
    in_head = True
    for row in path.read_text(encoding="utf-8").split("\n"):
        if m := re.match(r"<(f\w+)", row):
            if in_head:
                out.append("# Open view: pages of open sheets only, comments inside pages removed.")
                in_head = False
            if m.group(1) in keep:
                out.append(row)
        elif in_head and row.startswith("#"):
            out.append(row)
    return "\n".join(out) + "\n"

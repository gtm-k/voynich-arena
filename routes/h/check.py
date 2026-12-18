"""Does a folder of Route H hold anything of the judged parts? python -m routes.h check FOLDER

Works on the finished files, whatever made them. Judged lines are compared by hash, in the three open transliterations
and in our glyph signs:
- every run of four words of a judged line, in every text file outside the environment;
- a whole judged line of any length, only as the last field of a row of the files in texts/. So a judged line of one to
  three words in another file, such as README.md, is not found;
- a line or a run that also stands in a solving part is no leak.
Names of pages are checked in every text file outside data/, names of places of the project in all of them. Photos are
checked by name. Model files (.npz) are not opened: the build copies them from the committed ones.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Iterator, Sequence
from functools import cache
from pathlib import Path

from arena.core import images, ivtff, sheets
from arena.core.units import LAYOUTS, glyph_words, manuscript_unit

ROOT = Path(__file__).resolve().parents[2]
RUN = 4
PAGE = re.compile(r"(?<![a-zA-Z0-9])f(?:\d+[rv]\d?|Ros)(?![a-zA-Z0-9])")
BREAKS = (re.compile(r"[\s\"\[\],]+"), re.compile(r"[\s\"\[\]{},.;:<>=@+*()']+"))
# Names of places that a reader of the folder must not learn.
PLACES = re.compile(r"documents[\\/]+(?:manuscript|prd)|voynich[-_]seal|workflow-state|worktrees|data[\\/]open"
                    r"|data[\\/]transliteration|sheets\.csv|prd[\\/]", re.I)


def _hash(words: Iterable[str]) -> bytes:
    return hashlib.sha256(" ".join(words).encode()).digest()


def _runs(words: Sequence[str]) -> Iterator[bytes]:
    for i in range(len(words) - RUN + 1):
        yield _hash(words[i:i + RUN])


def _forms(pages: set[str]) -> Iterator[Sequence[str]]:
    """Every line of these pages, as each file and each way of cutting words gives it."""
    rows = {r.page: r for r in sheets.read_rows(ROOT / "data" / "sheets.csv")}
    for name, page_of in (("ZL3b-n", lambda r: r.page), ("IT2a-n", lambda r: r.it2a), ("GC2a-n", lambda r: r.gc2a)):
        wanted = {page_of(rows[p]) for p in pages}
        for page in ivtff.read_pages(ROOT / "data" / "open" / "text" / f"{name}.txt"):
            for line in page.lines if page.name in wanted else []:
                yield line.words("split")
                yield line.words("join")
                yield glyph_words(line.raw)
                yield [w for w in BREAKS[1].split(line.raw) if w]


@cache
def _marks() -> tuple[frozenset[bytes], frozenset[bytes], frozenset[str], frozenset[str]]:
    """Hashes of judged runs and of judged whole lines that no solving part has, and the pages of both parts."""
    units = [manuscript_unit(x) for x in LAYOUTS]
    judged, solving = ({x.page for u in units for x in part(u)} for part in (lambda u: u.judged, lambda u: u.solving))
    runs = {h for x in _forms(judged) for h in _runs(x)} - {h for x in _forms(solving) for h in _runs(x)}
    lines = {_hash(x) for x in _forms(judged) if x} - {_hash(x) for x in _forms(solving)}
    return frozenset(runs), frozenset(lines), frozenset(judged), frozenset(solving)


def _text_leaks(name: str, text: str) -> list[str]:
    runs, lines, _, solving = _marks()
    out = []
    for n, row in enumerate(text.splitlines(), 1):
        if any(h in runs for cut in BREAKS for h in _runs([w for w in cut.split(row) if w])):
            out.append(f"{name}:{n}: holds a run of words of a judged part")
        if name.startswith("texts/") and _hash(row.split("\t")[-1].split(" ")) in lines:
            out.append(f"{name}:{n}: is a judged line")
        if not name.startswith("data/") and (other := set(PAGE.findall(row)) - solving):
            out.append(f"{name}:{n}: names a page outside the solving parts: {sorted(other)}")
        if m := PLACES.search(row):
            out.append(f"{name}:{n}: names a place of the project: {m.group(0)}")
    return out


def _image_leaks(folder: Path) -> list[str]:
    solving, shown = _marks()[3], {}
    for r in images.read_rows(ROOT / "data" / "image_pages.csv"):
        shown[f"{r.image}.jpg"] = set(f"{r.pages} {r.candidates}".split())
    out = []
    for path in sorted((folder / "images").glob("*")):
        if path.name != "pages.csv" and not (shown.get(path.name) and shown[path.name] <= solving):
            out.append(f"images/{path.name}: shows, or may show, a page outside the solving parts")
    return out


def leaks(folder: Path) -> list[str]:
    """Every fault found. The packages of the environment are not read, only its settings and its start files."""
    out = _image_leaks(folder)
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if not path.is_file() or "__pycache__" in name or name.startswith("logs/files-opened/"):
            continue
        if name.startswith(".venv/") and not re.fullmatch(
                r"\.venv/(?:pyvenv\.cfg|Scripts/[^/]+\.(?:bat|ps1|csh|fish|nu|py)|Scripts/activate"
                r"|Lib/site-packages/[^/]+\.(?:pth|py))", name):
            continue
        if path.suffix in (".npz", ".jpg"):
            continue                        # model files are copies of committed ones; photos are judged by name
        try:
            out += _text_leaks(name, path.read_text(encoding="utf-8"))
        except UnicodeDecodeError:
            out.append(f"{name}: is not a text, and this check does not know it")
    return out


def main(args: Sequence[str]) -> int:
    bad = leaks(Path(args[0]))
    print("\n".join(bad) or "nothing of the judged parts found")
    return 1 if bad else 0

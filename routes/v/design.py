"""Private addresses. Never give an observer this table or a target's text."""

from __future__ import annotations

import os
import random
import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from arena.core.files import read_csv
from arena.core.ivtff import read_pages
from routes.g import restart, text
from routes.i.lines import Line, composite, from_g
from routes.i.score import EDGE, Fit, fit

ROOT = Path(__file__).resolve().parents[2]
PHOTOS = Path(os.environ.get("VOYNICH_PHOTOS", ROOT / "data/open/images"))
# Split or staggered blocks, side lines, radial and foldout arrangements.
EXCEPTIONAL = {"f41r", "f41v", "f84v", "fRos", "f69r", "f75r", "f75v", "f83r", "f84r"}
PILOT = "f1r"
SEED = 151217
Row = dict[str, Any]
EXPAND = {v: k for k, v in text.COMPOSITES}


@dataclass(frozen=True)
class Site:
    """start is a zero-based offset in unspaced raw EVA, line is one-based among P lines."""

    sheet: str
    page: str
    line: int
    total: int
    text: str
    start: int
    pair: tuple[str, str]
    third: int = 0
    prediction: float = 0
    previous: str = ""
    before_y: str = ""


Groups = list[list[Site]]


def photos() -> dict[str, str]:
    """Only single, settled panels whose text and photo are open."""
    allowed = {r["page"] for r in read_csv(ROOT / "data/sheets.csv") if r["use"] == "open"}
    return {
        r["pages"]: r["image"] + ".jpg"
        for r in read_csv(ROOT / "data/image_pages.csv")
        if r["status"] == "known"
        and r["pages"] in allowed
        and r["image"][:3] not in {"165", "166", "167"}
        and re.fullmatch(r"[0-9]{3}_[a-zA-Z0-9-]+", r["image"])
    }


def clean(raw: str) -> tuple[str, set[int]]:
    """Keep first readings for address lengths, flag their positions and unusual ligatures."""
    raw = re.sub(r"<.*?>", "", raw).lower()
    raw = re.sub(r"@\d+;", "?", raw)
    bad: set[int] = set()
    result = ""
    for token in re.findall(r"\[[^]]+\]|\{[^}]+\}|[a-z?]", raw):
        letters = re.sub("[^a-z?]", "", token.split(":")[0])
        if token.startswith(("[", "{")) or token == "?":
            bad.update(range(len(result), len(result) + len(letters)))
        result += letters
    return result, bad


def index() -> dict[str, list[tuple[str, set[int]]]]:
    """Include the whole page for uniqueness checks, without word boundaries."""
    return {
        p.name: [clean(line.raw) for line in p.lines if line.kind.startswith("P") and text.split_line(line.raw)[0]]
        for p in read_pages(ROOT / "data/open/text/ZL3b-n.txt")
    }


def expand(s: str) -> str:
    return "".join(EXPAND.get(c, "?" if ord(c) > 127 else c) for c in s)


def herbal(known: dict[str, str], lines: dict[str, list[tuple[str, set[int]]]], counts: Row) -> Groups:
    """G's later lines for the proxy and disjoint triples, ordered case / close / spaced."""
    sample = [
        line
        for split in ("old", "new")
        for line in restart.load(ROOT, split)
        if line.section in {"H", "P"} and line.page in known
    ]
    herbs = [x for x in sample if x.section == "H"]
    counts.update(
        herbal_pages=len({x.page for x in herbs}),
        herbal_lines=len(herbs),
        herbal_sheets=len({x.sheet for x in herbs}),
    )
    rng = random.Random(SEED)
    proxy: Counter[str] = Counter()
    marks: Counter[tuple[str, str, int]] = Counter()
    spaces: Counter[tuple[str, str, int]] = Counter()
    numbers: Counter[str] = Counter()
    pool: dict[tuple[str, str, str], list[list[Site]]] = defaultdict(lambda: [[], [], []])
    for x in sample:
        numbers[x.page] += 1
        if x.opens:
            continue
        n = numbers[x.page]
        s, bad = lines[x.page][n - 1]
        if expand("".join(x.words)) != s:
            raise ValueError(f"inconsistent address {x.page} {n}")
        if x.section == "H" and restart.SPACE in x.kinds:
            proxy[x.sheet] += x.kinds.count(restart.MARK)
        offset = 0
        for i, (word, kind) in enumerate(zip(x.words, x.kinds, strict=True)):
            start = offset
            key_1b = x.sheet, x.page, 3 * start // len(s)
            if x.section == "H" and kind == restart.MARK:
                marks[key_1b] += 1
            if x.section == "H" and kind == restart.SPACE:
                spaces[key_1b] += 1
            offset += len(expand(word))
            if kind == restart.MARK and s[start : start + 2] in ("yk", "yt"):
                role = 0
            elif kind == restart.SPACE and word.startswith(("yk", "yt")):
                role = 1
            elif kind == restart.SPACE and x.words[i - 1].endswith("y") and word[0] in "kt":
                start -= 1
                role = 2
            else:
                continue
            if {start, start + 1} & bad:
                continue
            sign = s[start + 1]
            pool[x.section, x.sheet, sign][role].append(
                Site(
                    x.sheet,
                    x.page,
                    n,
                    len(lines[x.page]),
                    s,
                    start,
                    ("y", sign),
                    3 * start // len(s),
                    previous=expand(x.words[i - 1][-1]),
                    before_y=expand(x.words[i - 1 - (role == 2)][-1]) if i > (role == 2) else "start",
                )
            )
    matched: Counter[str] = Counter()
    for (sheet, _, _), count in (marks & spaces).items():
        matched[sheet] += count
    counts["later_marks"] = sum(marks.values())
    counts["room_proxy"] = dict(sorted(matched.items()))
    counts["proxy"] = dict(sorted((k, v) for k, v in proxy.items() if v))
    counts["pools"] = [sum(len(p[i]) for p in pool.values()) for i in range(3)]
    counts["double_reference_capacity"] = sum(min(len(a), len(b) // 2, len(c) // 2) for a, b, c in pool.values())
    triples: Groups = []
    for key in sorted(pool):
        for arm in pool[key]:
            rng.shuffle(arm)
        triples.extend(map(list, zip(*pool[key], strict=False)))
    return triples


def blocked_lines(lines: dict[str, list[tuple[str, set[int]]]]) -> set[tuple[str, int]]:
    """An unspaced superset of every possible triple address, even if the word breaks change."""
    numbers: Counter[str] = Counter()
    blocked = set()
    for split in ("old", "new"):
        for x in restart.load(ROOT, split):
            numbers[x.page] += 1
            n = numbers[x.page]
            if x.section in {"H", "P"} and not x.opens and re.search("y[kt]", lines[x.page][n - 1][0]):
                blocked.add((x.page, n))
    return blocked


def candidates(
    line: Line, n: int, lines: list[tuple[str, set[int]]], model: Fit, exclusions: Counter[str]
) -> Iterable[tuple[str, Site]]:
    s, bad = lines[n - 1]
    if expand(line.glyphs) != s:
        raise ValueError(f"inconsistent address {line.page} {n}")
    z = EDGE + line.glyphs + EDGE
    offset = 0
    for i in range(len(line.marks)):
        four = z[i : i + 4]
        pair = four[1:3]
        start = offset
        offset += len(expand(pair[0]))
        if "|" in line.marks[max(0, i - 1) : i + 2] or EDGE in four:
            exclusions["edge or interruption in context"] += 1
            continue
        span = range(start - len(expand(four[0])), offset + len(expand(four[2:])))
        if any(j in bad for j in span) or any(c in "INE" for c in pair):
            exclusions["uncertain reading or multi-sign central unit"] += 1
            continue
        p = model.predict(four)[1]
        if 0.3 < p < 0.7:
            exclusions["middle prediction"] += 1
            continue
        signs = (expand(pair[0]), expand(pair[1]))
        yield pair, Site(line.sheet, line.page, n, len(lines), s, start, signs, 3 * i // len(line.glyphs), p)


def contexts(known: dict[str, str], lines: dict[str, list[tuple[str, set[int]]]], counts: Row) -> Groups:
    """All ordinary boundary labels on the target sheet are invisible to its sampler."""
    blocked = blocked_lines(lines)
    counts["blocked_lines"] = sum(p in known for p, _ in blocked)
    groups: dict[tuple[str, str, int, str], list[list[Site]]] = defaultdict(lambda: [[], []])
    all_lines = text.load(ROOT)
    exclusions: Counter[str] = Counter()
    for language in "AB":
        data = [composite(from_g(x)) for x in all_lines if x.language == language and not x.page.startswith("f90")]
        by_sheet: dict[str, list[Line]] = defaultdict(list)
        for line in data:
            by_sheet[line.sheet].append(line)
        for sheet, part in sorted(by_sheet.items()):
            model = fit(tuple(z for z in data if z.sheet != sheet))
            numbers: Counter[str] = Counter()
            for line in part:
                page = line.page
                numbers[page] += 1
                n = numbers[page]
                if page not in known or page == PILOT or (page, n) in blocked:
                    exclusions["unavailable, donor or possible triple line"] += len(line.marks)
                    continue
                for pair, site in candidates(line, n, lines[page], model, exclusions):
                    groups[sheet, page, site.third, pair][int(site.prediction <= 0.3)].append(site)
    counts["gaps_left_out"] = dict(exclusions)
    counts["extremes"] = [sum(len(v[i]) for v in groups.values()) for i in range(2)]
    choices: dict[str, Groups] = defaultdict(list)
    for (sheet, _, _, _), (hi, lo) in sorted(groups.items()):
        choices[sheet].extend([a, b] for a in hi for b in lo if a.line != b.line)
    counts["possible_edges"] = sum(map(len, choices.values()))
    used: set[tuple[str, int]] = set()
    chosen: dict[str, Groups] = defaultdict(list)
    for sheet, links in sorted(choices.items()):
        random.Random(f"{SEED + 1}/{sheet}").shuffle(links)
        for g in links:
            keys = {(x.page, x.line) for x in g}
            if not used & keys:
                chosen[sheet].append(g)
                used.update(keys)
    counts["disjoint_lines"] = sum(map(len, chosen.values()))
    counts["capped"] = sum(min(16, len(v)) for v in chosen.values())
    # Independent streams and caps. No draw on a different sheet can displace a target.
    return [g for k in sorted(chosen) for g in chosen[k][:16]]


def select() -> tuple[dict[int, Groups], Row]:
    """Count and draw the two address sets without reading photographic outcomes."""
    counts: Row = {}
    known, lines = photos(), index()
    counts["excluded_layouts"] = {p: len(lines[p]) for p in sorted(EXCEPTIONAL)}
    counts["eligible_pages"] = known
    usable = {p: name for p, name in known.items() if p not in EXCEPTIONAL}
    triples = herbal(usable, lines, counts)
    pairs = contexts(usable, lines, counts)
    return {2: triples, 3: pairs}, counts


def descriptions(groups: Groups) -> Row:
    """Describe position and prior-word imbalance without reading any target gap."""
    arms = []
    for arm in zip(*groups, strict=True):
        arms.append(
            dict(
                n=len(arm),
                thirds=[sum(x.third == z for x in arm) for z in range(3)],
                mean_position=sum(x.start / len(x.text) for x in arm) / len(arm),
                mean_characters_left=sum(len(x.text) - x.start - len("".join(x.pair)) for x in arm) / len(arm),
                previous=dict(Counter(x.previous for x in arm if x.previous)),
                before_y=dict(Counter(x.before_y for x in arm if x.before_y)),
                clash=sum(x.previous in set("nrdsm") for x in arm),
            )
        )
    return dict(
        arms=arms,
        pages=len({x.page for g in groups for x in g}),
        different_pages=sum(len({x.page for x in g}) > 1 for g in groups),
    )


def recorded(addresses: Row) -> dict[str, str]:
    """Secondary only, called from scoring after the freeze. Raw offsets precede composition."""
    raw: dict[str, list[Line]] = defaultdict(list)
    for line in text.load(ROOT):
        raw[line.page].append(from_g(line))
    return {k: raw[p][n - 1].marks[offset] for k, (p, n, offset) in addresses.items()}

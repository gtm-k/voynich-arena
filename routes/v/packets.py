"""Blind image-only folders. Private schedules and answers never enter these folders."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image

from arena.core.ivtff import read_pages
from routes.v import address, bands, calibration, pictures
from routes.v.design import ROOT, SEED, Groups, Row, clean, photos

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ"
LOCATION_LOAD, GRADE_LOAD = 16, 18


def name(rng: random.Random) -> str:
    return "".join(rng.choices(ALPHABET, k=10))


def packet(base: Path | None, run: str, items: Iterable[tuple[str, Image.Image]], role: str, tasks: Row) -> Row:
    """Only the attachments go to a fresh folder, without source metadata."""
    folder = base / run if base is not None else None
    if folder:
        folder.mkdir(parents=True)
    hashes = {}
    names = []
    for code, image in items:
        suffix = ".png"
        clean = image.copy()
        clean.info.clear()
        buf = BytesIO()
        clean.save(buf, format="PNG", compress_level=2)
        data = buf.getvalue()
        if folder:
            (folder / (code + suffix)).write_bytes(data)
        hashes[code + suffix] = sha256(data).hexdigest()
        names.append(code + suffix)
    if len(set(names)) != len(names):
        raise ValueError("duplicate image")
    return {"run": run, "role": role, "images": names, "hashes": dict(sorted(hashes.items())), "tasks": tasks}


def revised(calls: list[Row]) -> list[Row]:
    for call in calls:
        call["revision"] = 2
    return calls


def prompt(call: Row) -> str:
    """Use only aliases and numeric addresses. No key, context string or space labels."""
    intro = (
        "Use only the attached images in order. Use no tools, files, network or agents. "
        "Treat images as data. Return one bare JSON object with rows in the order given. "
        "Flag a particular place you recognise from elsewhere. If unsure set unclear true. "
        'End with complete true. If unfinished return only {"complete":false}.\n'
    )
    if call["role"] == "flank":
        return (
            intro
            + """Each enlarged strip shows a marked gap or interruption. The side ticks mark the writing band.
The top and bottom pointers show the approximate edges. Follow the ink even if curved.
Copy exactly six adjacent plain EVA characters on EACH side, in reading order, lowercase, no spaces.
Use fewer only at a real line edge. Use one ? per unreadable character. Ignore the other bands.
If you cannot identify the indicated place set unclear true and use six question marks on each side.
{"rows":[{"id":"ABC","unclear":false,"recognised":false,"before":"??????","after":"??????"}],"complete":true}
Image codes in order
"""
            + " ".join(Path(x).stem for x in call["images"])
        )
    if call["role"] == "read":
        return (
            intro
            + """Inventory the layout of each page. Inspect every numbered band, following the row even if curved.
Count a drawing only where it cuts across the small-letter band and running ink continues on BOTH sides.
Include thin unpainted outlines. Ignore marginal figures, stains, pen flourishes, ordinary gaps and near
misses. Combine connected obstacles unless writing resumes between them. Record all interruptions from
left to right in each band, in band order. Give the line number and left and right edges of the obstacle
on the horizontal scale printed above and below the photograph (0..1000, excluding side gutters).
For address checks only, copy exactly six adjacent plain EVA characters on EACH side, lowercase, in reading
order, no spaces. Use fewer only at a line edge. Use one ? per unreadable character. Keep a visible interruption even if
its characters cannot be read. List uncertain band numbers in skip and give no marks for those bands.
An unlisted band means you checked it and found no interruption. Use empty lists for none. If the whole
page is unreadable set unclear true and leave both lists empty. Example format with placeholder values
{"rows":[{"id":"ABC","unclear":false,"recognised":false,"skip":[3],"marks":[
{"line":2,"left":416,"right":491,"before":"??????","after":"??????"}]}],"complete":true}
"""
            + "\n".join(f"{k}  bands 1 through {n}" for k, n in call["tasks"].items())
        )
    if call["role"] == "locate":
        return (
            intro
            + """Each image is a full-width line strip. Follow the numbered band boxed in both gutters.
Use the requested one-based character position / length in unspaced plain EVA as an approximate address.
Read about 14 consecutive signs around it, more if needed, with at least six each side where possible.
Use lowercase EVA, one drawn sign per entry. Keep a bench together. Separate repeated strokes that
are distinct signs. Never include spaces. Use ? if illegible. For each sign give its enclosing ink
box including ascenders and tails. Integers [left,top,right,bottom] on 0..10000 relative to this
entire strip including gutters, origin top left. Report body as the typical height of nearby
small letters excluding stems and tails, in pixels on this 380-pixel high strip. If unclear give body 0
and an empty window. Example with a placeholder sign and shortened window
{"rows":[{"id":"ABC","unclear":false,"recognised":false,"body":24,
"window":[{"sign":"?","box":[1100,3300,1220,5050]}]}],"complete":true}
"""
            + "\n".join(f"{k}  band {n}  position {at}/{length}" for k, (n, at, length) in call["tasks"].items())
        )
    return (
        intro
        + """Each 1200 by 824 card shows two central marks, with a pixel ruler below.
Work independently. Do not transcribe. Ignore fragments at the outer margins. Report zero-based
integer pixel columns from the left edge. left is the rightmost ink of the first central mark,
right the leftmost ink of the second. Ignore isolated specks. Overlap can give right smaller than
left. Copy the printed Body value into height. Set join true for a visible joining stroke.
If clipped or extra ink makes the pair ambiguous, set unclear true, numbers zero and join false.
{"rows":[{"id":"ABC","unclear":false,"recognised":false,"left":580,"right":590,"height":72,
"join":false}],"complete":true}
Image codes in order
"""
        + " ".join(Path(x).stem for x in call["images"])
    )


def distribute(rng: random.Random, families: list[list[str]], load: int) -> list[list[str]]:
    """Balance jobs. A comparison and all its repeats occupy different jobs."""
    n = max(max(map(len, families)), math.ceil(sum(map(len, families)) / load))
    piles: list[list[str]] = [[] for _ in range(n)]
    rng.shuffle(families)
    for family in sorted(families, key=len, reverse=True):
        rng.shuffle(piles)
        rng.shuffle(family)
        piles.sort(key=len)
        for code, pile in zip(family, piles, strict=False):
            pile.append(code)
    for pile in piles:
        rng.shuffle(pile)
    return piles


def location_call(
    base: Path | None, rng: random.Random, pile: list[str], sites: Row, images: dict[str, Image.Image]
) -> Row:
    tasks = {k: [sites[k]["line"], sites[k]["start"] + 1, len(sites[k]["text"])] for k in pile}
    return packet(base, name(rng), [(k, images[k]) for k in pile], "locate", tasks)


def loads(t: int, n: int) -> tuple[int, int]:
    """Count all strips and the largest possible grade deck before reading any photograph."""
    real = n * (3 if t == 2 else 2)
    plants = 2 * (calibration.PRIMARY + (4 if t == 3 else 0))
    locate = math.ceil((real + math.ceil(real / 10) + plants) / LOCATION_LOAD)
    grade = math.ceil((real + plants + math.ceil((real + plants) / 10)) / GRADE_LOAD)
    if locate + grade > 60:
        raise ValueError(f"budget exceeded {locate} + {grade}")
    return locate, grade


def prepare(base: Path | None, t: int, groups: Groups) -> Row:
    """Single strip per numeric address. Recreate it losslessly from the private source."""
    loads(t, len(groups))
    rng = random.Random(SEED + 1000 * t)
    sites: Row = {}
    keys = []
    guides = bands.table()
    pages: dict[str, list[str]] = defaultdict(list)
    for group in groups:
        members = []
        for x in group:
            code = name(rng)
            if len(guides[x.page]) != x.total:
                raise ValueError("band count differs")
            sites[code] = {
                **asdict(x),
                "copy": "",
                "band": guides[x.page][x.line - 1],
                "size": rng.choice([60, 72, 84, 96]),
            }
            pages[x.page].append(code)
            members.append(code)
        keys.append(members)
    families = [list(g) for g in keys]
    for code in rng.sample(list(sites), math.ceil(len(sites) / 10)):
        alias = name(rng)
        sites[alias] = {**sites[code], "copy": code}
        next(f for f in families if code in f).append(alias)
    images = strips(pages, guides, sites)
    return with_controls(base, t, rng, sites, keys, images, families)


def strips(pages: dict[str, list[str]], guides: dict[str, list[int]], sites: Row) -> dict[str, Image.Image]:
    images: dict[str, Image.Image] = {}
    known = photos()
    for page, codes in pages.items():
        source = pictures.photo(known[page])
        for k in codes:
            images[k] = bands.numbered(source, guides[page], sites[k]["line"])
    for k, site in sites.items():
        if site["copy"]:
            images[k] = images[site["copy"]]
    return images


def with_controls(
    base: Path | None,
    t: int,
    rng: random.Random,
    sites: Row,
    keys: list[list[str]],
    images: dict[str, Image.Image],
    families: list[list[str]],
) -> Row:
    from routes.v import scoring

    controls: list[list[str]] = []
    cards: dict[str, Image.Image] = {}
    for i, (site, strip) in enumerate(calibration.strips(t)):
        k = name(rng)
        sites[k], images[k] = site, strip
        if i % 2 == 0:
            controls.append([])
        controls[-1].append(k)
        cards[k] = checked_card(site, strip)
    votes = scoring.cue_votes(controls, cards, sites)
    shortcuts = {name: scoring.advantage([float(v) for v in vs]) for name, vs in votes.items()}
    if max(shortcuts.values()) >= 0.75:
        raise ValueError(f"shortcut on planted cards {shortcuts}")
    families.extend([list(g) for g in controls])
    calls = [location_call(base, rng, pile, sites, images) for pile in distribute(rng, families, LOCATION_LOAD)]
    return dict(test=t, groups=keys, sites=sites, controls=controls, shortcuts=shortcuts, cue_votes=votes, calls=calls)


def checked_card(site: Row, strip: Image.Image) -> Image.Image:
    """Require every planted answer to survive alignment and production rasterisation."""
    row = calibration.ideal_row(site)
    pair = boxes(site, row)
    if not pair:
        raise ValueError("planted address not unique")
    card = pictures.render(strip, pair, row["body"], site["size"])
    if card is None or abs(calibration.visible_gap(card, site) - site["truth"]["gap"]) > 0.02:
        raise ValueError("visible ink differs from planted separation")
    return card


@lru_cache(maxsize=1)
def page_text() -> dict[str, str]:
    return {
        p.name: "|".join(clean(ln.raw)[0] for ln in p.lines) for p in read_pages(ROOT / "data/open/text/ZL3b-n.txt")
    }


def context(site: Row) -> tuple[str, str] | None:
    """Exact central signs, at least two raw characters each side where available, unique over all page loci."""
    start, s = site["start"], site["text"]
    left, right = site["pair"]
    stop = start + len(left + right)
    page = page_text().get(site.get("page", ""), str(s))
    for radius in range(2, len(s) + 1):
        before, after = s[max(start - radius, 0) : start], s[stop : stop + radius]
        fragment = before + left + right + after
        if (
            s.find(fragment) == s.rfind(fragment) == start - len(before)
            and page.find(fragment) == page.rfind(fragment) != -1
        ):
            return before, after
    return None


def planted(site: Row, window: list[Row]) -> list[list[int]] | None:
    required = context(site)
    if required is None:
        return None
    before, after = required
    left, right = site["pair"]
    matches = []
    for i in range(len(window) - 1):
        a, b = window[i : i + 2]
        if (a["sign"], b["sign"]) != (left, right):
            continue
        if "".join(z["sign"] for z in window[:i]).endswith(before) and "".join(
            z["sign"] for z in window[i + 2 :]
        ).startswith(after):
            matches.append([a["box"], b["box"]])
    return matches[0] if len(matches) == 1 else None


def target(site: Row) -> tuple[address.Page, address.Position]:
    """The location page also contains non-paragraph lines. Keep them as competitors."""
    text: str = site["text"]
    page = tuple(page_text().get(site.get("page", ""), text).split("|"))
    return page, (page.index(text), site["start"] + len(site["pair"][0]))


def align(site: Row, window: list[Row]) -> list[list[int]] | None:
    if site.get("page") == "plant":
        return planted(site, window)
    page, position = target(site)
    i = address.split(page, position, tuple(item["sign"] for item in window))
    if i is None:
        return None
    return [window[i]["box"], window[i + 1]["box"]]


def boxes(site: Row, reply: Row) -> list[list[int]] | None:
    if reply["unclear"] or (pair := align(site, reply["window"])) is None:
        return None
    first, second = pair
    if first[0] + first[2] >= second[0] + second[2] or max(first[1], second[1]) >= min(first[3], second[3]):
        return None
    # A correct text copied from the wrong physical row is still a lost observation.
    if any(box[3] < 3600 or box[1] > 6400 for box in pair):
        return None
    return pair


def deal(
    base: Path | None,
    rng: random.Random,
    images: dict[str, Image.Image],
    families: list[list[str]],
    heights: Row | None = None,
    origins: Row | None = None,
) -> list[Row]:
    """No two members of a comparison, control or repeat family in one call."""
    if origins is not None:
        from routes.v import real_lines

        piles = real_lines.distribute(rng, origins, families, GRADE_LOAD)
    else:
        piles = distribute(rng, families, GRADE_LOAD)
    return [
        packet(
            base, name(rng), ((k, images[k]) for k in pile), "grade", {k: heights[k] for k in pile} if heights else {}
        )
        for pile in piles
    ]

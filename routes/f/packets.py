"""The 12 packets of Route F: 4 controls, 4 negatives and 4 manuscript extracts, the same texts for each model.

The manuscript has two text units, A and B. The solving part of each is cut in two at the page break nearest to the
middle, and each half is one extract. Both extracts of a unit share its judged part, which no packet shows. A control
and a negative are made for each of the four shapes, so shape and length say nothing about the kind of a packet.

Each model gets the packets in an order and with glyph signs of its own.
"""
from __future__ import annotations

import hashlib
import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from arena.controls import make_control, make_negative
from arena.core.units import count, manuscript_unit
from arena.judge.disguise import disguise
from arena.types import KeyJson, Line

MODELS = ("astra", "fable")
CONTROL, NEGATIVE, EXTRACT = "control", "negative", "extract"
SHAPES = (("A", 0), ("A", 1), ("B", 0), ("B", 1))
# One for each shape, in the order of SHAPES.
CONTROLS = (("simple", "latin"), ("verbose_hard", "latin"), ("homophonic", "italian"), ("nomenclator", "italian"))
NEGATIVES = ("twin", "copying", "markov", "scrambled")


@dataclass(frozen=True)
class Text:
    """One text before its glyphs get new signs. key and plain are known for a control only."""
    kind: str
    name: str
    layout: str
    half: int
    seed: int
    solving: tuple[Line, ...]
    judged: tuple[Line, ...]
    language: str = ""
    key: KeyJson | None = None
    plain: str = ""


@dataclass(frozen=True)
class Packet:
    """What one model gets under one number, and the table from its signs to the original glyphs."""
    number: int
    text: int                          # place in the list of texts
    lines: tuple[Line, ...]
    back: dict[str, str]


def derive(salt: str, *parts: object) -> int:
    label = ":".join(["voynich-route-f-v1", salt, *map(str, parts)])
    return int.from_bytes(hashlib.sha256(label.encode()).digest()[:6], "big") + 1000      # never a tuning seed


def middle(lines: Sequence[Line]) -> int:
    """The page break that leaves the most equal numbers of words on both sides."""
    breaks = [i for i in range(1, len(lines)) if lines[i].page != lines[i - 1].page]
    return min(breaks, key=lambda i: abs(2 * count(lines[:i]) - count(lines)))


def half_of(lines: Sequence[Line], layout: str, half: int) -> tuple[Line, ...]:
    """The lines of one half. The cut is worked out on the manuscript, so it is the same for every text of a layout."""
    cut = middle(manuscript_unit(layout).solving)
    return tuple(lines[:cut] if half == 0 else lines[cut:])


def control(shape: int, seed: int) -> Text:
    (layout, half), (family, language) = SHAPES[shape], CONTROLS[shape]
    c = make_control(family, language, layout, 0.0, seed)
    return Text(CONTROL, f"{family}, {language}", layout, half, seed, half_of(c.unit.solving, layout, half),
                c.unit.judged, language, c.key, "".join(c.plain_judged))


def negative(shape: int, seed: int) -> Text:
    layout, half = SHAPES[shape]
    unit = make_negative(NEGATIVES[shape], "simple", "latin", layout, 0.0, seed).unit
    return Text(NEGATIVE, NEGATIVES[shape], layout, half, seed, half_of(unit.solving, layout, half), unit.judged)


def extract(shape: int) -> Text:
    layout, half = SHAPES[shape]
    unit = manuscript_unit(layout)
    name, lines = f"{layout}, half {half + 1}", half_of(unit.solving, layout, half)
    return Text(EXTRACT, name, layout, half, 0, lines, unit.judged)


def texts(salt: str) -> list[Text]:
    shapes = range(len(SHAPES))
    return [*(control(i, derive(salt, CONTROL, i)) for i in shapes),
            *(negative(i, derive(salt, NEGATIVE, i)) for i in shapes), *(extract(i) for i in shapes)]


def packets(salt: str, model: str, made: Sequence[Text]) -> list[Packet]:
    """The packets of one model, numbered from 1."""
    order = list(range(len(made)))
    random.Random(derive(salt, model, "order")).shuffle(order)
    return [packet(n, i, made[i], derive(salt, model, "signs", i)) for n, i in enumerate(order, 1)]


def packet(number: int, place: int, text: Text, seed: int) -> Packet:
    lines, back = disguise(text.solving, seed)
    return Packet(number, place, lines, back)


def text_file(lines: Sequence[Line]) -> str:
    """One written line in each row, words apart by one space, an empty row between pages."""
    out = []
    for i, x in enumerate(lines):
        if i and x.page != lines[i - 1].page:
            out.append("")
        out.append(" ".join(x.words))
    return "\n".join(out) + "\n"


def about(text: Text) -> dict[str, Any]:
    """What a text is, for the record."""
    return {"kind": text.kind, "name": text.name, "layout": text.layout, "half": text.half + 1, "seed": text.seed,
            "solving_words": count(text.solving), "judged_words": count(text.judged)}

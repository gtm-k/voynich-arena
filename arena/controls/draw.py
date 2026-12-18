"""What all made texts share: the random stream, the plaintext, the glyph signs, the layout and the copying error."""
from __future__ import annotations

import hashlib
from collections.abc import Sequence

import numpy as np

from arena.lang import control_words
from arena.types import Line, TextUnit

# One pool for every family: letters and private characters. Each key takes a random sample, so a sign says nothing.
GLYPHS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz" + "".join(map(chr, range(0xE200, 0xE21C)))


def stream(*parts: object) -> np.random.Generator:
    """An independent random stream for each set of arguments, the same on every machine."""
    label = ":".join(["voynich-control-v1", *map(str, parts)])
    return np.random.default_rng(int.from_bytes(hashlib.sha256(label.encode()).digest()[:16], "big"))


def glyph_sample(n: int, rng: np.random.Generator) -> list[str]:
    return [GLYPHS[i] for i in rng.choice(len(GLYPHS), n, replace=False)]


def plaintext(language: str, words: int, rng: np.random.Generator) -> tuple[str, ...]:
    """Running text of the control works from a random start. Draws of different controls may overlap."""
    text = control_words(language)
    if len(text) < words:
        raise ValueError(f"{language}: the control works have {len(text)} words, and a text of {words} is needed")
    start = int(rng.integers(len(text) - words + 1))
    return text[start:start + words]


def fill(unit: TextUnit, lines: Sequence[Sequence[str]]) -> TextUnit:
    """The layout of this unit with other words. The number of words of every line must be the same."""
    old = unit.solving + unit.judged
    if [len(x.words) for x in old] != [len(x) for x in lines] or not all(w for x in lines for w in x):
        raise ValueError("the text does not have the lines and words of the layout")
    new = tuple(Line(a.sheet, a.page, tuple(b)) for a, b in zip(old, lines, strict=True))
    return TextUnit(unit.layout, new[:len(unit.solving)], new[len(unit.solving):])


def edit_glyph(word: str, glyphs: Sequence[str], rng: np.random.Generator) -> str:
    """One random edit: another glyph in a place, one glyph more, or one glyph less. It always changes the word."""
    kind = int(rng.integers(3 if len(word) > 1 else 2))
    if kind == 1:
        i = int(rng.integers(len(word) + 1))
        return word[:i] + glyphs[int(rng.integers(len(glyphs)))] + word[i:]
    i = int(rng.integers(len(word)))
    if kind == 2:
        return word[:i] + word[i + 1:]
    others = [g for g in glyphs if g != word[i]]
    return word[:i] + others[int(rng.integers(len(others)))] + word[i + 1:]


def copying_error(lines: Sequence[Sequence[str]], share: float, glyphs: Sequence[str],
                  rng: np.random.Generator) -> list[list[str]]:
    """This share of all written words gets one random glyph edit each."""
    out = [list(x) for x in lines]
    places = [(i, j) for i, x in enumerate(out) for j in range(len(x))]
    for k in rng.choice(len(places), round(share * len(places)), replace=False):
        i, j = places[int(k)]
        out[i][j] = edit_glyph(out[i][j], glyphs, rng)
    return out

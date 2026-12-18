"""A made-up world for the tests: two small languages, one cipher, four negatives and a text in the place of the
manuscript. It has the same functions as arena.runner, so a run can use it as its "sources". Nothing here reads
a file, so no test can compute a score on the manuscript.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np
import pytest

from arena import runner
from arena.types import Control, KeyJson, Line, Negative, TextUnit

ALPHABET = "abcdefghilmnopqrstuv"
GLYPHS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
UNKNOWN = float(np.log2(1 / 10000))
# first letters, vowels and last letters of a syllable; the first ones are the most frequent
SYLLABLES = {"tala": ("tlsdcrnpmbvgfq", "aeoiu", ("", "", "", "s", "n", "r", "l")),
             "mira": ("mrhnbgdfpclvst", "iueao", ("", "", "t", "m", "h", "c", "d"))}


def _syllable(language: str, rng: random.Random) -> str:
    first, vowels, last = SYLLABLES[language]
    return (rng.choices(first, [1 / (i + 1) for i in range(len(first))])[0]
            + rng.choices(vowels, [1 / (i + 1) for i in range(len(vowels))])[0] + rng.choice(last))


@lru_cache(None)
def vocabulary(language: str) -> tuple[str, ...]:
    rng = random.Random(f"words of {language}")
    out: dict[str, None] = {}
    while len(out) < 1500:
        out["".join(_syllable(language, rng) for _ in range(rng.choice((1, 2, 2, 3))))[:8]] = None
    return tuple(out)


def prose(language: str, words: int, seed: Any) -> list[str]:
    vocab = vocabulary(language)
    return random.Random(f"{language}:{seed}").choices(vocab, [1 / (i + 12) for i in range(len(vocab))], k=words)


def _train(text: str) -> np.ndarray:
    """Dense Witten-Bell 5-gram table of log2 probabilities; the last index is the boundary sign."""
    a = len(ALPHABET) + 1
    ids = np.array([a - 1] * 4 + [ALPHABET.index(c) for c in text])
    p = np.full(a, 1 / len(ALPHABET))
    p[a - 1] = 1e-9
    p = p[None, :]
    for order in range(5):
        ctx = np.zeros(len(ids) - 4, dtype=np.int64)
        for back in range(order, 0, -1):
            ctx = ctx * a + ids[4 - back:len(ids) - back]
        count = np.zeros((a**order, a))
        np.add.at(count, (ctx, ids[4:]), 1)
        kinds, total = (count > 0).sum(1, keepdims=True), count.sum(1, keepdims=True)
        lower = np.tile(p, (a, 1)) if order else p
        p = np.where(total > 0, (count + kinds * lower) / np.maximum(total + kinds, 1), lower)
    return np.log2(p).astype(np.float32)


@dataclass
class FakeModel:
    name: str
    alphabet: str
    words: tuple[str, ...]
    dense: np.ndarray
    t: float = 0.0

    def log2prob(self, text: str) -> float:
        a, total = len(self.alphabet) + 1, text.count("?") * UNKNOWN
        for piece in text.split("?"):
            if piece:
                ids = np.array([a - 1] * 4 + [self.alphabet.index(c) for c in piece])
                ctx = ((ids[:-4] * a + ids[1:-3]) * a + ids[2:-2]) * a + ids[3:-1]
                total += float(self.dense[ctx, ids[4:]].astype(float).sum())
        return total

    def table(self) -> np.ndarray:
        return self.dense

    def threshold(self, letters: int) -> float | None:
        return self.t if letters >= 1000 else None


@lru_cache(None)
def load(name: str) -> FakeModel:
    vocab = vocabulary(name)
    model = FakeModel(name, ALPHABET, vocab[:100], _train("".join(prose(name, 30000, "model"))))
    rng, scores = random.Random("T"), []
    long = "".join(prose(name, 4000, "calibration"))
    for _ in range(100):
        at = rng.randrange(len(long) - 1000)
        part = [rng.choice(long) if rng.random() < 0.2 else c for c in long[at:at + 1000]]
        scores.append(model.log2prob("".join(part)) / 1000)
    model.t = float(np.percentile(scores, 5))
    return model


def lines_of(words: list[str], sheet: str = "s1", width: int = 8) -> tuple[Line, ...]:
    return tuple(Line(sheet, sheet, tuple(words[i:i + width])) for i in range(0, len(words), width))


def simple_key(language: str, code: dict[str, str]) -> KeyJson:
    units = [{"glyphs": g, "out": c, "cost": 1, "pos": "any"} for c, g in code.items()]
    return {"schema_version": 2, "space_mode": "hard", "language": language, "units": units}


def _spoil(word: str, error: float, rng: random.Random) -> str:
    """One random glyph edit in the given share of the words."""
    if rng.random() >= error:
        return word
    at, g = rng.randrange(len(word)), rng.choice(GLYPHS[:len(ALPHABET)])
    kind = rng.choice("rid")
    if kind == "d" and len(word) > 1:
        return word[:at] + word[at + 1:]
    return word[:at] + g + word[at + (kind != "i"):]


def _unit(layout: str, words: list[str]) -> TextUnit:
    cut = len(words) * 2 // 3 // 8 * 8
    return TextUnit(layout, lines_of(words[:cut]), lines_of(words[cut:], "s2"))


def make_control(family: str, language: str, layout: str, error: float, seed: int, words: int = 1500) -> Control:
    rng = random.Random(f"control:{layout}:{seed}")
    code = dict(zip(ALPHABET, rng.sample(GLYPHS[:len(ALPHABET)], len(ALPHABET)), strict=True))
    plain = prose(language, words, f"{layout}:{seed}")
    unit = _unit(layout, [_spoil("".join(code[c] for c in w), error, rng) for w in plain])
    cut = sum(len(x.words) for x in unit.solving)
    rows = [tuple("".join(p[i:i + 8]) for i in range(0, len(p), 8)) for p in (plain[:cut], plain[cut:])]
    return Control(unit, language, family, error, simple_key(language, code), rows[0], rows[1], seed)


def gibberish(layout: str, seed: Any, words: int = 1500) -> TextUnit:
    """Words of a glyph chain of order 1 with a drawn table."""
    rng = random.Random(f"gibberish:{layout}:{seed}")
    glyphs = GLYPHS[:len(ALPHABET)]
    follow = {g: [rng.random() ** 2 for _ in glyphs] for g in glyphs}
    out, g = [], "A"
    for _ in range(words):
        word = ""
        for _ in range(rng.randint(2, 6)):
            g = rng.choices(glyphs, follow[g])[0]
            word += g
        out.append(word)
    return _unit(layout, out)


def make_negative(family: str, cell_family: str, language: str, layout: str, error: float, seed: int) -> Negative:
    return Negative(gibberish(layout, f"{family}:{seed}"), family, seed)


def manuscript_unit(layout: str) -> TextUnit:
    return gibberish(layout, "in the place of the manuscript")


@pytest.fixture(autouse=True)
def made_up_sources(monkeypatch: pytest.MonkeyPatch) -> None:
    """The runner accepts this module as sources, for the tests of a folder whose conftest.py names this fixture."""
    monkeypatch.setattr(runner, "KNOWN_SOURCES", (__name__,))
    monkeypatch.setattr(runner, "SOURCE_PLACES", ("tests",))

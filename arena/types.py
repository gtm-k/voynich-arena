"""Shared types of the arena: the contract between texts, language models, solvers and the judge.

A solver gets the lines of the solving part and a language model, and returns a key. It never gets the
judged part, and nothing in its arguments says whether the text is a control, a negative or the manuscript.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

KeyJson = dict[str, Any]          # a key as SPEC section 2 defines it
Settings = Mapping[str, Any]      # frozen solver settings, plain JSON values


@dataclass(frozen=True)
class Line:
    """One written line: words of glyphs, one character for each glyph, no space inside a word."""
    sheet: str
    page: str
    words: tuple[str, ...]


@dataclass(frozen=True)
class TextUnit:
    """One input of a cell. All inputs of a layout have the same sheets, lines and words per line."""
    layout: str                   # "A" or "B"
    solving: tuple[Line, ...]
    judged: tuple[Line, ...]


@dataclass(frozen=True)
class Control:
    """A positive control: a text with a known key and known plaintext (letters only, one string per line)."""
    unit: TextUnit
    language: str
    family: str
    error: float
    key: KeyJson
    plain_solving: tuple[str, ...]
    plain_judged: tuple[str, ...]
    seed: int


@dataclass(frozen=True)
class Negative:
    """A text with no meaning. family is twin, markov, copying or scrambled."""
    unit: TextUnit
    family: str
    seed: int


class LangModel(Protocol):
    """A frozen language model. arena.lang.load(name) returns one."""
    name: str
    alphabet: str                 # the letters, in a fixed order
    words: tuple[str, ...]        # the 100 most frequent words; a code's "entry" is an index of this

    def log2prob(self, text: str) -> float:
        """Sum of log2 letter probabilities of a line or text; "?" costs log2(1/10000) and restarts."""

    def table(self) -> Any:
        """Dense float32 array [a**4, a] of log2 P(letter | 4 letters before), for fast solvers.
        A context shorter than 4 letters is padded on the left with the index a-1, the boundary sign."""

    def threshold(self, letters: int) -> float | None:
        """T of SPEC section 3 for an output of this length; None under 1,000 letters."""


class Solver(Protocol):
    """A solver. Same arguments, same seed, same key, byte for byte."""

    def solve(self, lines: Sequence[Line], model: LangModel, seed: int, settings: Settings) -> KeyJson:
        ...


@dataclass
class Decoded:
    """What a key makes of some lines."""
    text: str                     # letters and "?"
    glyphs: int                   # glyphs in the input
    covered: int                  # glyphs used by units or codes
    empty: int                    # glyphs used by units with empty output
    by_unit: dict[str, int] = field(default_factory=dict)   # letters that each unit or code gave

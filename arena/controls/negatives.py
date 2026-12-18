"""Texts with no meaning (SPEC section 5), in the lines and word counts of a layout.

twin        the cell's cipher on the same kind of plaintext, with all its letters in random order; word lengths stay
markov      a glyph chain of order 3 with the space as a glyph and a reset at each line
copying     self-citation in the manner of Timm and Schinner: a word repeats a word of the 20 lines above, unchanged or
            with one small glyph change. The share of words that have no such source in the solving part (they differ
            by two changes or more) is invented with the chain of "markov"; without this inflow, one word and its
            copies take over the whole text
scrambled   the manuscript text, each word type replaced by one fixed random order of its own glyphs

markov and copying are fitted on the solving part of the layout that they imitate, never on the judged part.
"""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache

import numpy as np

from arena.controls.ciphers import Cipher, avoid_spellings, draw_cipher
from arena.controls.draw import copying_error, fill, plaintext, stream
from arena.controls.make import encipher, word_counts
from arena.core.units import manuscript_unit
from arena.lang import language as language_info
from arena.types import Negative

NEGATIVES = ("twin", "markov", "copying", "scrambled")
SPACE = " "
START = "^"         # fills the context at the start of a line
CHAIN = 3
LINES_BACK = 20     # how far above a word its source can be
TRIES = 30


def make_negative(family: str, cell_family: str, language: str, layout: str, error: float, seed: int) -> Negative:
    """One negative for a cell. Only the twin uses the cell's cipher, language and copying error."""
    rng = stream("negative", family, cell_family, language, layout, f"{error:g}", seed)
    if family == "twin":
        lines, _, _ = _twin(cell_family, language, layout, error, rng)
    elif family == "markov":
        lines = _markov(layout, rng)
    elif family == "copying":
        lines = _copying(layout, rng)
    elif family == "scrambled":
        lines = _scrambled(layout, rng)
    else:
        raise ValueError(f"no such negative family: {family}")
    return Negative(fill(manuscript_unit(layout), lines), family, seed)


def mixed_plaintext(language: str, words: int, rng: np.random.Generator) -> list[str]:
    """Control text with all its letters in random order; the word lengths stay."""
    plain = plaintext(language, words, rng)
    mixed = "".join(rng.permutation(list("".join(plain))))
    ends = np.cumsum([len(w) for w in plain])
    return [mixed[e - len(w):e] for e, w in zip(ends, plain, strict=True)]


def _twin(cell_family: str, language: str, layout: str, error: float,
          rng: np.random.Generator) -> tuple[list[list[str]], list[str], Cipher]:
    """Written lines, the mixed letters of each line, and the cipher. A negative keeps the first only."""
    unit = manuscript_unit(layout)
    cipher = draw_cipher(cell_family, language_info(language), rng)
    words = mixed_plaintext(language, sum(word_counts(unit)), rng)
    cipher = avoid_spellings(cipher, words, rng)
    written, plain = encipher(cipher, words, unit, rng)
    return copying_error(written, error, cipher.glyphs, rng), plain, cipher


Choice = tuple[list[str], list[float]]      # glyphs and their running share, up to 1


@cache
def _chain(layout: str) -> dict[str, Choice]:
    """What follows each context of 0 to 3 glyphs. The end of a line counts as a space."""
    after: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for line in manuscript_unit(layout).solving:
        text = START * CHAIN + SPACE.join(line.words) + SPACE
        for i in range(CHAIN, len(text)):
            for k in range(CHAIN + 1):
                after[text[i - k:i]][text[i]] += 1
    out = {}
    for context, counts in after.items():
        glyphs = sorted(counts)
        shares = np.cumsum([counts[g] for g in glyphs]) / counts.total()
        out[context] = (glyphs, [float(s) for s in shares])
    return out


def _next_word(chain: dict[str, Choice], before: str, rng: np.random.Generator) -> str:
    """The word that the chain writes after this text, up to the next space."""
    word = ""
    while True:
        context = (before + word)[-CHAIN:]
        while context not in chain:         # the end of a line made this context: use a shorter one
            context = context[1:]
        glyphs, shares = chain[context]
        g = glyphs[min(bisect_right(shares, rng.random()), len(glyphs) - 1)]
        if g != SPACE:
            word += g
        elif word:                          # no empty word
            return word


def _markov(layout: str, rng: np.random.Generator) -> list[list[str]]:
    chain = _chain(layout)
    out = []
    for k in word_counts(manuscript_unit(layout)):
        before, line = START * CHAIN, []
        for _ in range(k):
            line.append(_next_word(chain, before, rng))
            before += line[-1] + SPACE
        out.append(line)
    return out


@dataclass(frozen=True)
class CopyHabit:
    """How words of the solving part relate to the lines above them."""
    shares: tuple[float, float]     # words with an exact copy above; and those with one change at best
    back: tuple[int, ...]           # lines between a word and its nearest source, one for each word
    # By length of the source word, one (glyph before, glyph after) for each pair seen; "" is no glyph. The length
    # matters: long words mostly lose a glyph and short ones gain one. Without it, copied words grow without end.
    edits: dict[int, tuple[tuple[str, str], ...]]
    threes: frozenset[str]          # runs of three glyphs inside words, with the word ends


def one_change(old: str, new: str) -> tuple[str, str] | None:
    """The change that makes new from old, when it is exactly one glyph replaced, added or left out."""
    if old == new or abs(len(old) - len(new)) > 1:
        return None
    i = 0
    while i < min(len(old), len(new)) and old[i] == new[i]:
        i += 1
    if len(old) == len(new):
        return (old[i], new[i]) if old[i + 1:] == new[i + 1:] else None
    if len(old) < len(new):
        return ("", new[i]) if old[i:] == new[i + 1:] else None
    return (old[i], "") if old[i + 1:] == new[i:] else None


def threes(word: str) -> list[str]:
    t = START + word + SPACE
    return [t[i:i + 3] for i in range(len(t) - 2)]


@cache
def _habit(layout: str) -> CopyHabit:
    lines = [x.words for x in manuscript_unit(layout).solving]
    kinds: Counter[str] = Counter()
    back: list[int] = []
    edits: defaultdict[int, list[tuple[str, str]]] = defaultdict(list)
    for i in range(1, len(lines)):
        above = [(d, w) for d in range(1, min(i, LINES_BACK) + 1) for w in lines[i - d]]
        nearest: dict[str, int] = {}
        for d, w in above:
            nearest.setdefault(w, d)
        for w in lines[i]:
            if w in nearest:
                kinds["exact"] += 1
                back.append(nearest[w])
                continue
            for source, d in nearest.items():
                if change := one_change(source, w):
                    kinds["one"] += 1
                    back.append(d)
                    edits[len(source)].append(change)
                    break
            else:
                kinds["none"] += 1
    n = kinds.total()
    return CopyHabit((kinds["exact"] / n, kinds["one"] / n), tuple(back), {n: tuple(e) for n, e in edits.items()},
                     frozenset(t for x in lines for w in x for t in threes(w)))


def _changed(word: str, habit: CopyHabit, rng: np.random.Generator) -> str:
    """One small change that the solving part shows, with a result whose runs of three glyphs all occur there. When
    no try gives one, the word stays as it is."""
    edits = habit.edits.get(len(word))
    if not edits:
        return word
    for _ in range(TRIES):
        old, new = edits[int(rng.integers(len(edits)))]
        places = range(len(word) + 1) if not old else [i for i, g in enumerate(word) if g == old]
        if not places:
            continue
        i = places[int(rng.integers(len(places)))]
        made = word[:i] + new + word[i + len(old):]
        if made and habit.threes.issuperset(threes(made)):
            return made
    return word


def _copying(layout: str, rng: np.random.Generator, tally: Counter[str] | None = None) -> list[list[str]]:
    """The first line is invented. After it, a word is copied, copied with one change, or invented. The tally counts
    the copies that were to change, and those of them that stayed as they were because no try gave a change."""
    habit, chain = _habit(layout), _chain(layout)
    exact, one = habit.shares
    out: list[list[str]] = []
    for k in word_counts(manuscript_unit(layout)):
        line = []
        for _ in range(k):
            r = rng.random()
            if not out or r >= exact + one:
                line.append(_next_word(chain, SPACE, rng))
                continue
            d = min(habit.back[int(rng.integers(len(habit.back)))], len(out))
            word = out[-d][int(rng.integers(len(out[-d])))]
            new = word if r < exact else _changed(word, habit, rng)
            if tally is not None and r >= exact:
                tally.update(["to change"] if new != word else ["to change", "unchanged"])
            line.append(new)
        out.append(line)
    return out


def unchanged_share(layout: str, seeds: Sequence[int]) -> float:
    """Of the copies that were to get one change, the share that found none and is an exact copy instead."""
    tally: Counter[str] = Counter()
    for seed in seeds:
        _copying(layout, stream("negative", "copying", "none", "none", layout, "0", seed), tally)
    return tally["unchanged"] / tally["to change"]


def _scrambled(layout: str, rng: np.random.Generator) -> list[list[str]]:
    unit = manuscript_unit(layout)
    lines = [x.words for x in unit.solving + unit.judged]
    new = {w: "".join(rng.permutation(list(w))) for w in sorted({w for x in lines for w in x})}
    return [[new[w] for w in x] for x in lines]

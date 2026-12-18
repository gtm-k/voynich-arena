"""The five cipher families of phase 2 and their keys in the format of SPEC section 2.

simple         one sign for each letter
homophonic     2 to 4 signs for the 13 most frequent letters (4 for five, 3 for four, 2 for four), one for the others
verbose_hard   each letter has 1 to 3 glyph strings of 1 to 3 glyphs, from 20 glyphs; written spaces are word ends
verbose_free   the same keys, but written spaces say nothing: units run across them
nomenclator    100 whole-word codes of 2 to 4 glyphs for the word list, one sign for each letter of any other word

Unique reading: no glyph string of a key is the start of another one, so a text without errors has one reading that
uses every glyph. All units cost 1. A code word never equals the spelling of a word of the control works, nor of a word
of the text that is enciphered.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace

import numpy as np

from arena.controls.draw import glyph_sample
from arena.lang import Language, control_words
from arena.types import KeyJson

FAMILIES = ("simple", "homophonic", "verbose_hard", "verbose_free", "nomenclator")
SIGNS_BY_RANK = (4,) * 5 + (3,) * 4 + (2,) * 4
MOST_SIGNS = 60
VERBOSE_GLYPHS = 20
SHORT_STRINGS = 6       # at most this many strings of one glyph, so that room is left for the longer ones


@dataclass(frozen=True)
class Cipher:
    language: str
    free: bool
    units: dict[str, tuple[str, ...]]                        # letter to glyph strings
    codes: dict[str, str] = field(default_factory=dict)      # plain word to written word
    entries: dict[str, int] = field(default_factory=dict)    # plain word to its place in the word list

    @property
    def glyphs(self) -> list[str]:
        return sorted({g for strings in self.units.values() for s in strings for g in s})

    def spell(self, text: str, rng: np.random.Generator) -> list[str]:
        """The glyph string of each letter; a letter with several strings gets one at random."""
        draws = rng.random(len(text))
        return [self.units[c][int(r * len(self.units[c]))] for c, r in zip(text, draws, strict=True)]

    def write(self, word: str, rng: np.random.Generator) -> str:
        return self.codes.get(word) or "".join(self.spell(word, rng))

    def key(self) -> KeyJson:
        units = [{"glyphs": s, "out": c, "cost": 1.0, "pos": "any"} for c, strings in self.units.items()
                 for s in strings]
        key: KeyJson = {"schema_version": 2, "space_mode": "free" if self.free else "hard",
                        "language": self.language, "units": sorted(units, key=lambda u: str(u["glyphs"]))}
        if self.codes:
            codes = [{"word": w, "entry": self.entries[plain]} for plain, w in self.codes.items()]
            key["codes"] = sorted(codes, key=lambda c: str(c["word"]))
        return key


def prefix_free(n: int, glyphs: Sequence[str], rng: np.random.Generator) -> list[str]:
    """n glyph strings of 1 to 3 glyphs; none is the start of another."""
    out: list[str] = []
    while len(out) < n:
        size = int(rng.choice([1, 2, 3], p=[0.1, 0.5, 0.4]))
        s = "".join(glyphs[int(i)] for i in rng.integers(len(glyphs), size=size))
        if size == 1 and sum(len(x) == 1 for x in out) == SHORT_STRINGS:
            continue
        if not any(x.startswith(s) or s.startswith(x) for x in out):
            out.append(s)
    return out


def draw_cipher(family: str, info: Language, rng: np.random.Generator) -> Cipher:
    """A random key of the family for this language."""
    letters = info.alphabet
    if family in ("simple", "nomenclator"):
        signs = glyph_sample(len(letters), rng)
        units: dict[str, tuple[str, ...]] = {c: (g,) for c, g in zip(letters, signs, strict=True)}
        if family == "simple":
            return Cipher(info.name, False, units)
        return Cipher(info.name, False, units, _codes(info, units, rng), {w: i for i, w in enumerate(info.words)})
    if family == "homophonic":
        ranked = sorted(letters, key=lambda c: (-info.letter_counts[letters.index(c)], c))
        sizes = dict.fromkeys(letters, 1) | dict(zip(ranked, SIGNS_BY_RANK, strict=False))
        if sum(sizes.values()) > MOST_SIGNS:
            raise ValueError(f"{info.name}: a homophonic key for {len(letters)} letters needs {sum(sizes.values())} "
                             f"signs, and the limit is {MOST_SIGNS}")
        pool = glyph_sample(sum(sizes.values()), rng)
    elif family in ("verbose_hard", "verbose_free"):
        sizes = {c: int(rng.integers(1, 4)) for c in letters}
        pool = prefix_free(sum(sizes.values()), glyph_sample(VERBOSE_GLYPHS, rng), rng)
    else:
        raise ValueError(f"no such cipher family: {family}")
    return Cipher(info.name, family == "verbose_free", {c: tuple(pool.pop() for _ in range(sizes[c])) for c in letters})


def _codes(info: Language, units: dict[str, tuple[str, ...]], rng: np.random.Generator) -> dict[str, str]:
    """A written word for each word of the list. It uses the same signs as the letters, so it does not stand out."""
    known = set(control_words(info.name))
    out: dict[str, str] = {}
    for word in info.words:
        out[word] = _new_code(units, set(out.values()), known, rng)
    return out


def _new_code(units: dict[str, tuple[str, ...]], used: set[str], known: set[str], rng: np.random.Generator) -> str:
    """2 to 4 signs that are no other code and do not spell a known word."""
    letter = {strings[0]: c for c, strings in units.items()}
    signs = sorted(letter)
    while True:
        code = "".join(signs[int(i)] for i in rng.integers(len(signs), size=int(rng.integers(2, 5))))
        if code not in used and "".join(letter[g] for g in code) not in known:
            return code


def avoid_spellings(cipher: Cipher, text: Sequence[str], rng: np.random.Generator) -> Cipher:
    """The cipher with a new code for each one that spells a word of this text. Control text needs none, because its
    words were avoided from the start; a text of mixed letters has words that no control work holds."""
    spelled = {cipher.write(w, rng): w for w in sorted(set(text)) if w not in cipher.codes} if cipher.codes else {}
    codes, known = dict(cipher.codes), set(control_words(cipher.language)) | set(text)
    for plain, code in cipher.codes.items():
        if code in spelled:
            codes[plain] = _new_code(cipher.units, set(codes.values()), known, rng)
    return replace(cipher, codes=codes)

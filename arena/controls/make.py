"""Positive controls: control text, enciphered with a random key, in the lines and word counts of a layout."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from arena.controls.ciphers import Cipher, draw_cipher
from arena.controls.draw import copying_error, fill, plaintext, stream
from arena.core.units import manuscript_unit
from arena.lang import language as language_info
from arena.types import Control, TextUnit


def make_control(family: str, language: str, layout: str, error: float, seed: int) -> Control:
    """One control. Every argument changes the draw of the start, the key and the errors."""
    rng = stream("control", family, language, layout, f"{error:g}", seed)
    unit = manuscript_unit(layout)
    cipher = draw_cipher(family, language_info(language), rng)
    words = plaintext(language, sum(word_counts(unit)), rng)
    written, plain = encipher(cipher, words, unit, rng)
    lines = copying_error(written, error, cipher.glyphs, rng)
    n = len(unit.solving)
    return Control(fill(unit, lines), language, family, error, cipher.key(), tuple(plain[:n]), tuple(plain[n:]), seed)


def word_counts(unit: TextUnit) -> list[int]:
    return [len(x.words) for x in unit.solving + unit.judged]


def encipher(cipher: Cipher, words: Sequence[str], unit: TextUnit,
             rng: np.random.Generator) -> tuple[list[list[str]], list[str]]:
    """Written lines, and the plain letters of each line."""
    if cipher.free:
        return _free_lines(cipher, "".join(words), unit, rng)
    written, plain, at = [], [], 0
    for k in word_counts(unit):
        part = words[at:at + k]
        at += k
        written.append([cipher.write(w, rng) for w in part])
        plain.append("".join(part))
    return written, plain


def _free_lines(cipher: Cipher, letters: str, unit: TextUnit,
                rng: np.random.Generator) -> tuple[list[list[str]], list[str]]:
    """Units run on inside a line; a line always starts a new unit. The word lengths of a line are drawn from the word
    lengths of the manuscript's solving part. The line takes letters until these lengths are full; the last unit can
    pass that by one or two glyphs, and each of them makes a random word of the line one glyph longer."""
    known = np.array([len(w) for x in unit.solving for w in x.words])
    units = cipher.spell(letters, rng)
    written, plain, at = [], [], 0
    for k in word_counts(unit):
        lengths = rng.choice(known, k)
        need, start, size = int(lengths.sum()), at, 0
        while size < need:
            size += len(units[at])
            at += 1
        for i in rng.integers(k, size=size - need):
            lengths[i] += 1
        glyphs, ends = "".join(units[start:at]), np.cumsum(lengths)
        written.append([glyphs[e - n:e] for e, n in zip(ends, lengths, strict=True)])
        plain.append(letters[start:at])
    return written, plain

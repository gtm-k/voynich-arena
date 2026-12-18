"""Made-up texts with a known key, on a made-up layout. Seeds are below 1000."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from arena.controls.ciphers import Cipher, draw_cipher
from arena.controls.draw import copying_error, plaintext
from arena.lang import language
from arena.types import Line

IN_LINE = 8


@dataclass(frozen=True)
class Known:
    lines: tuple[Line, ...]
    cipher: Cipher
    plain: str


def known_text(family: str, words: int, error: float, seed: int, name: str = "hebrew") -> Known:
    rng = np.random.default_rng(seed)
    cipher, plain = draw_cipher(family, language(name), rng), plaintext(name, words, rng)
    written = [cipher.write(w, rng) for w in plain]
    rows = copying_error([written[i:i + IN_LINE] for i in range(0, words, IN_LINE)], error, cipher.glyphs, rng)
    return Known(as_lines(rows), cipher, "".join(plain))


def as_lines(rows: list[list[str]]) -> tuple[Line, ...]:
    return tuple(Line("S1", "p1", tuple(r)) for r in rows)


def noise_text(words: int, glyphs: str, seed: int) -> tuple[Line, ...]:
    """Words of random glyphs, 1 to 8 long."""
    rng = np.random.default_rng(seed)
    found = ["".join(rng.choice(list(glyphs), int(rng.integers(1, 9)))) for _ in range(words)]
    return as_lines([found[i:i + IN_LINE] for i in range(0, words, IN_LINE)])

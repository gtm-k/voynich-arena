"""A made-up verbose cipher on the made-up languages of tests/judge/fakes.py. Nothing here reads a file."""
from __future__ import annotations

import random

from arena.types import KeyJson, Line
from tests.judge import fakes

GLYPHS = "ABCDEFGHIJKLMNOP"


def strings(n: int, rng: random.Random, sizes: tuple[int, ...] = (1, 2, 2, 2, 3, 3)) -> list[str]:
    """n glyph strings with these sizes; none is the start of another."""
    out: list[str] = []
    while len(out) < n:
        s = "".join(rng.choice(GLYPHS) for _ in range(rng.choice(sizes)))
        if len(s) == 1 and sum(len(x) == 1 for x in out) == 3:
            continue
        if not any(x.startswith(s) or s.startswith(x) for x in out):
            out.append(s)
    return out


def verbose(seed: int, words: int = 3000,
            sizes: tuple[int, ...] = (1, 2, 2, 2, 3, 3)) -> tuple[tuple[Line, ...], str, KeyJson]:
    """Lines whose written spaces say nothing, the plain letters, and the true key."""
    rng = random.Random(f"verbose:{seed}")
    pool = strings(2 * len(fakes.ALPHABET), rng, sizes)
    code = {c: (pool[2 * i], pool[2 * i + 1]) for i, c in enumerate(fakes.ALPHABET)}
    plain = "".join(fakes.prose("tala", words, seed))
    lines = []
    for i in range(0, len(plain), 20):
        glyphs, row = "".join(rng.choice(code[c]) for c in plain[i:i + 20]), []
        while glyphs:
            n = rng.randint(2, 7)
            row.append(glyphs[:n])
            glyphs = glyphs[n:]
        lines.append(Line("s", "p", tuple(row)))
    units = [{"glyphs": s, "out": c, "cost": 1, "pos": "any"} for c, two in code.items() for s in two]
    return tuple(lines), plain, {"schema_version": 2, "space_mode": "free", "language": "tala", "units": units}

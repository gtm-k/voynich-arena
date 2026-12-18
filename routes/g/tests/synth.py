"""Made-up texts whose structure is known. Seeds are below 1000."""
from __future__ import annotations

import numpy as np

from routes.g.segmental import LENGTH_SHARE, Segmental
from routes.g.text import CERTAIN, GAP, UNCERTAIN, GLine

EDGE = "adlnorsy"


def linked_text(seed: int, linked: frozenset[str], strength: float = 0.6, sheets: int = 24,
                odd_uncertain: bool = False) -> list[GLine]:
    """Lines of 8 words. At a gap of a linked kind, the next first glyph copies the last glyph with the given
    chance; elsewhere it is free. odd_uncertain: words before an uncertain space end in other proportions."""
    rng, out = np.random.default_rng(seed), []
    for s in range(sheets):
        for i in range(40):
            gaps = [(CERTAIN, UNCERTAIN, GAP)[k] for k in rng.choice(3, 7, p=[0.7, 0.2, 0.1])]
            words, first = [], str(rng.choice(list(EDGE)))
            for gap in [*gaps, None]:
                skew = np.arange(1, 9) ** 2 if odd_uncertain and gap == UNCERTAIN else np.ones(8)
                last = str(rng.choice(list(EDGE), p=skew / skew.sum()))
                words.append(first + "e" + last)
                free = str(rng.choice(list(EDGE)))
                first = last if gap in linked and rng.random() < strength else free
            out.append(GLine(f"S{s}", f"p{s}", "H/A", "H/A", "A", "1", "fit" if s % 3 else "validation",
                             tuple(words), tuple(gaps), i < 39))
    return out


def as_lines(streams: list[str], sheets: int) -> list[GLine]:
    """Plain symbol strings as lines of one word, dealt to sheets in turn."""
    return [GLine(f"S{i % sheets}", f"p{i % sheets}", "H/A", "H/A", "A", "1",
                  "fit" if (i % sheets) % 3 else "validation", (t,), (), False) for i, t in enumerate(streams)]


def unit_text(seed: int, lines: int = 900) -> list[str]:
    """Units of 2 to 4 glyphs in two classes that persist: which class is on is not visible in four glyphs."""
    rng = np.random.default_rng(seed)
    pools = [["".join(rng.choice(list("acehikoy"), int(rng.integers(2, 5)))) for _ in range(40)] for _ in range(2)]
    out = []
    for _ in range(lines):
        state, text = int(rng.integers(2)), ""
        for _ in range(12):
            text += pools[state][int(rng.integers(40))]
            state = state if rng.random() < 0.9 else 1 - state
        out.append(text)
    return out


def chain_text(seed: int, lines: int = 900) -> list[str]:
    """A plain chain of order 3: the n-gram is the right model for it."""
    rng, glyphs = np.random.default_rng(seed), "acehikoy"
    chance = rng.dirichlet(np.full(8, 0.3), (8, 8))
    out = []
    for _ in range(lines):
        a, b, text = 0, 0, ""
        for _ in range(36):
            a, b = b, int(rng.choice(8, p=chance[a, b]))
            text += glyphs[b]
        out.append(text)
    return out


def sample(model: Segmental, seed: int, lines: int = 900) -> list[str]:
    """Lines drawn from the fitted model itself: class after class, unit after unit, until a line end."""
    rng, units = np.random.default_rng(seed), list(model.counts)
    counts = np.array(list(model.counts.values()))
    letters = list(model.symbol)
    chance = np.array(list(model.symbol.values()))
    inner = np.where([c == "\n" for c in letters], 0, chance)
    out = []
    for _ in range(lines):
        state, text = 0, ""
        while not text.endswith("\n"):
            if rng.random() < model.strength / (model.size[state] + model.strength):
                before = int(rng.choice(4, p=LENGTH_SHARE))
                text += "".join(rng.choice(letters, before, p=inner / inner.sum())) + str(rng.choice(letters, p=chance))
            else:
                text += units[int(rng.choice(len(units), p=counts[:, state] / counts[:, state].sum()))]
            state = int(rng.choice(model.states, p=model.link[state]))
        out.append(text[:-1])
    return out

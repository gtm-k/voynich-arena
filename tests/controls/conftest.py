"""No test in this folder can score any text: the scoring model cannot be loaded here."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import cache

import pytest

from arena import lang
from arena.lang.model import LetterModel
from arena.types import KeyJson, Line


@pytest.fixture(autouse=True)
def no_scores(monkeypatch: pytest.MonkeyPatch) -> None:
    def closed(*_: object) -> None:
        raise AssertionError("a test of the controls asked for a score")
    monkeypatch.setattr(lang, "load", closed)
    monkeypatch.setattr(LetterModel, "log2prob", closed)
    monkeypatch.setattr(LetterModel, "table", closed)


def decode(key: KeyJson, lines: Sequence[Line], words: Sequence[str]) -> list[str]:
    """A small reader of keys after SPEC section 2, apart from the one in arena/judge: lowest cost, then the longer
    first unit. An unknown glyph costs 1000 and gives "?"."""
    units = {u["glyphs"]: (u["cost"], u["out"]) for u in key["units"]}
    codes = {c["word"]: words[c["entry"]] for c in key.get("codes", [])}
    longest = max(map(len, units))

    @cache
    def read(text: str) -> str:
        best: list[tuple[float, str]] = [(0.0, "")] * (len(text) + 1)
        for i in range(len(text) - 1, -1, -1):
            found = [(1000 + best[i + 1][0], 0, "?" + best[i + 1][1])]
            for n in range(1, min(longest, len(text) - i) + 1):
                if text[i:i + n] in units:
                    cost, out = units[text[i:i + n]]
                    found.append((cost + best[i + n][0], -n, out + best[i + n][1]))
            cost, _, out = min(found)
            best[i] = (cost, out)
        return best[0][1]

    if key["space_mode"] == "free":
        return [read("".join(x.words)) for x in lines]
    return ["".join(codes[w] if w in codes else read(w) for w in x.words) for x in lines]


@pytest.fixture
def decoder() -> Callable[[KeyJson, Sequence[Line], Sequence[str]], list[str]]:
    return decode

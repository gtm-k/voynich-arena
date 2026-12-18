"""Section 2 of the contract: what a key makes of a text."""
from __future__ import annotations

import random
import time
from collections.abc import Iterator
from typing import Any

from arena.judge.decode import decode
from arena.judge.keys import parse
from arena.types import Decoded, Line
from tests.judge import fakes

MODEL = fakes.load("tala")


def run(units: list[tuple[Any, ...]], text: str, mode: str = "hard", codes: dict[str, int] | None = None) -> Decoded:
    """Units as (glyphs, out, cost) or (glyphs, out, cost, pos). Lines are cut at "/"."""
    raw = {"schema_version": 2, "space_mode": mode, "language": "tala",
           "units": [dict(zip(("glyphs", "out", "cost", "pos"), (*u, "any")[:4], strict=True)) for u in units],
           "codes": [{"word": w, "entry": e} for w, e in (codes or {}).items()]}
    return decode(parse(raw, MODEL), [Line("s", "p", tuple(x.split())) for x in text.split("/")])


ONE = [("a", "a", 1), ("ab", "b", 1), ("b", "c", 1)]


def test_worked_examples() -> None:
    assert run(ONE, "ab").text == "b"
    assert run([("a", "a", 1), ("b", "c", 1), ("ab", "b", 2)], "ab").text == "b"      # a tie: the longer unit
    assert run(ONE, "a b", "free").text == "b"
    assert run(ONE, "a b", "hard").text == "ac"


def test_line_ends_are_boundaries_in_both_modes() -> None:
    assert run(ONE, "a/b", "free").text == run(ONE, "a/b", "hard").text == "ac"


def test_lowest_cost_wins_over_length() -> None:
    assert run([("a", "a", 1), ("b", "c", 1), ("ab", "b", 2.000001)], "ab").text == "ac"


def test_costs_are_compared_without_rounding_faults() -> None:
    # 0.1 + 0.2 is more than 0.3 in floating point; as whole numbers it is a tie
    assert run([("a", "a", 0.1), ("b", "c", 0.2), ("ab", "b", 0.3)], "ab").text == "b"


def test_a_tie_goes_to_the_next_unit_when_the_first_is_equal() -> None:
    units = [("a", "a", 1), ("b", "b", 1), ("c", "c", 1), ("bc", "d", 2)]
    assert run(units, "abc").text == "ad"


def test_the_earlier_unit_wins_between_two_of_one_length() -> None:
    word, plain = ("ab", "a", 1, "word"), ("ab", "b", 1, "any")
    assert run([word, plain], "ab").text == "a"
    assert run([plain, word], "ab").text == "b"


def test_unknown_glyph() -> None:
    got = run([("a", "a", 1)], "axa")
    assert (got.text, got.glyphs, got.covered) == ("a?a", 3, 2)
    assert run([("ab", "b", 1)], "abb").text == "b?"                      # "b" is known only inside "ab"
    assert run([("x", "a", 1000)], "x").text == "a"                       # a unit wins a tie
    assert run([("x", "a", 1000.000001)], "x").text == "?"


def test_positions() -> None:
    units = [("ab", "a", 1, "start"), ("cd", "b", 1, "end"), ("xy", "c", 1, "word"), ("e", "d", 5)]
    assert run(units, "abcd xy").text == "abc"
    assert run(units, "ab cd").text == "????"                              # the end unit must be in the same word
    assert run(units, "cd").text == "??"
    assert run(units, "xyxy").text == "????"
    assert run(units, "abecd").text == "??d??"                             # the end unit must come next
    assert run(units, "eabcd").text == "d????"                             # a start unit begins the word


def test_codes_come_before_units_and_stand_for_whole_words() -> None:
    got = run([("a", "a", 0), ("b", "b", 0)], "ab aba", codes={"ab": 7})
    assert got.text == MODEL.words[7] + "aba"
    assert got.by_unit == {"code 0": len(MODEL.words[7]), "unit 0": 2, "unit 1": 1}


def test_a_coded_word_of_five_or_more_letters() -> None:
    for name in ("tala", "mira"):
        words = fakes.load(name).words
        assert len(words[next(i for i, w in enumerate(words) if len(w) >= 5)]) > 4
    long = next(i for i, w in enumerate(MODEL.words) if len(w) >= 5)
    assert run([], "q", codes={"q": long}).text == MODEL.words[long]


def test_empty_output_is_counted() -> None:
    got = run([("a", "", 1), ("bb", "b", 1)], "aabb")
    assert (got.text, got.covered, got.empty) == ("b", 4, 2)


def test_empty_text() -> None:
    assert run(ONE, "") == Decoded("", 0, 0, 0, {})


def ways(text: str, units: list[tuple[Any, ...]], hard: bool) -> Iterator[tuple[int, list[tuple[int, int]], str]]:
    """Every legal way to cut a text: total cost, (-length, place) of each step, and output."""
    def rows(rest: str) -> Iterator[list[int]]:
        if not rest:
            yield []
            return
        for i, u in enumerate([*units, (rest[0], "?", 1000, "any")]):
            if u[3] == "any" and rest.startswith(u[0]):
                for tail in rows(rest[len(u[0]):]):
                    yield [i, *tail]
    steps = list(rows(text))
    if hard and text:
        steps += [[i] for i, u in enumerate(units) if u[3] == "word" and u[0] == text]
        steps += [[i, j] for i, u in enumerate(units) for j, v in enumerate(units)
                  if (u[3], v[3]) == ("start", "end") and u[0] + v[0] == text]
    for path in steps:
        size = [len(units[i][0]) if i < len(units) else 1 for i in path]
        cost = sum(round(units[i][2] * 1_000_000) if i < len(units) else 1_000_000_000 for i in path)
        yield cost, [(-n, i) for n, i in zip(size, path, strict=True)], \
            "".join(units[i][1] if i < len(units) else "?" for i in path)


def test_against_every_way_to_cut_500_random_texts() -> None:
    rng, mixed = random.Random(1), 0
    for _ in range(500):
        hard = rng.random() < 0.6
        units: dict[tuple[str, str], tuple[Any, ...]] = {}
        for _ in range(rng.randint(1, 10)):
            g = "".join(rng.choices("abc", k=rng.randint(1, 3)))
            pos = rng.choice(("any", "any", "word", "start", "end")) if hard else "any"
            units[g, pos] = (g, rng.choice(("", "a", "b", "cd")), rng.choice((0, 0.5, 1, 1, 1.5, 2, 1000)), pos)
        listed = list(units.values())
        rng.shuffle(listed)
        words = ["".join(rng.choices("abcd", [5, 5, 5, 1], k=rng.randint(1, 4))) for _ in range(rng.randint(1, 3))]
        parts = words if hard else ["".join(words)]
        want = "".join(min(ways(p, listed, hard), key=lambda w: (w[0], w[1]))[2] for p in parts)
        assert run(listed, " ".join(words), "hard" if hard else "free").text == want, (listed, words, hard)
        mixed += "?" in want
    assert mixed > 50


def test_speed_for_8000_words() -> None:
    rng = random.Random(2)
    grams = {"".join(rng.choices(fakes.GLYPHS, k=rng.randint(1, 4))): None for _ in range(700)}
    units = [(g, "a", rng.randint(0, 5)) for g in list(grams)[:450]]
    text = "/".join(" ".join("".join(rng.choices(fakes.GLYPHS, k=5)) for _ in range(8)) for _ in range(1000))
    for mode in ("free", "hard"):
        start = time.perf_counter()
        run(units, text, mode)
        assert time.perf_counter() - start < 2

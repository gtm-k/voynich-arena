"""The simple solver: it finds known keys, and gives the same bytes for the same seed."""
from __future__ import annotations

import json
import random

import pytest

from arena.judge.decode import decode
from arena.judge.keys import faults, parse
from arena.judge.rule import close_enough
from arena.types import Line
from routes.base.simple import solve
from tests.judge import fakes

MODEL = fakes.load("tala")
SETTINGS = {"restarts": 5}


def opened(lines: tuple[Line, ...], key: object) -> str:
    assert faults(key, MODEL) == []
    return decode(parse(key, MODEL), lines).text


def test_reads_a_control_and_repeats_itself() -> None:
    c = fakes.make_control("simple", "tala", "A", 0.0, 3)
    key = solve(c.unit.solving, MODEL, 1, SETTINGS)
    assert close_enough(opened(c.unit.judged, key), "".join(c.plain_judged))
    assert key["space_mode"] == "hard"
    assert json.dumps(key) == json.dumps(solve(c.unit.solving, MODEL, 1, SETTINGS))


def test_reads_a_control_with_copying_errors() -> None:
    c = fakes.make_control("simple", "tala", "B", 0.05, 4)
    assert close_enough(opened(c.unit.judged, solve(c.unit.solving, MODEL, 1, SETTINGS)), "".join(c.plain_judged))


def test_more_glyph_types_than_letters() -> None:
    c = fakes.make_control("simple", "tala", "A", 0.0, 5, words=3000)
    rng = random.Random(1)

    def split(lines: tuple[Line, ...]) -> tuple[Line, ...]:            # five signs get a second form
        return tuple(Line(x.sheet, x.page, tuple("".join(
            g.lower() if g in "ABCDE" and rng.random() < 0.5 else g for g in w) for w in x.words)) for x in lines)

    solving, judged = split(c.unit.solving), split(c.unit.judged)
    assert len({g for x in solving for w in x.words for g in w}) > len(MODEL.alphabet)
    key = solve(solving, MODEL, 1, SETTINGS)
    assert close_enough(opened(judged, key), "".join(c.plain_judged))


def test_fewer_glyph_types_than_letters() -> None:
    words = [w for w in fakes.prose("tala", 4000, "few") if not set(w) & set("vqgfb")]
    lines = fakes.lines_of([w.upper() for w in words])
    key = solve(lines, MODEL, 1, SETTINGS)
    outs = [u["out"] for u in key["units"]]
    assert len(outs) < len(MODEL.alphabet) and len(set(outs)) == len(outs)
    assert close_enough(opened(lines, key), "".join(words))


def test_a_text_of_one_glyph() -> None:
    assert len(solve((Line("s", "p", ("A",)),), MODEL, 1, SETTINGS)["units"]) == 1


def test_an_empty_text_or_no_restart_is_an_error() -> None:
    for empty in ((), (Line("s", "p", ()),)):
        with pytest.raises(ValueError, match="no text"):
            solve(empty, MODEL, 1, SETTINGS)
    for bad in (0, -1, 1.5, "20", True):
        with pytest.raises(ValueError, match="restarts"):
            solve((Line("s", "p", ("A",)),), MODEL, 1, {"restarts": bad})

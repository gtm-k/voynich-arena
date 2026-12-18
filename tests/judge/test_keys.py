"""Section 2 of the contract: which keys are invalid."""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from arena.judge.keys import InvalidKey, faults, parse
from tests.judge import fakes

MODEL = fakes.load("tala")


def unit(glyphs: Any = "A", out: Any = "a", cost: Any = 1, pos: Any = "any") -> dict[str, Any]:
    return {"glyphs": glyphs, "out": out, "cost": cost, "pos": pos}


def key(units: Any = None, **other: Any) -> dict[str, Any]:
    return {"schema_version": 2, "space_mode": "hard", "language": "tala",
            "units": [unit()] if units is None else units, **other}


def test_the_guard_works() -> None:
    with pytest.raises(AssertionError, match="manuscript"):
        (Path("data") / "open" / "text" / "ZL3b-n.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize("good", [
    key(), key(units=[]), key([unit(out="")]), key([unit(out="abcd")]), key([unit(cost=0)]),
    key([unit(cost=0.000001)]), key([unit(cost=1.5)]), key([unit("A", pos=p) for p in ("any", "word", "start", "end")]),
    key([unit(f"{'A' * i}B") for i in range(450)]), key(space_mode="free"), key(codes=[]),
    key(codes=[{"word": "A", "entry": 0}, {"word": "B", "entry": 99}]),
    key(codes=[{"word": "A" * (i + 1), "entry": 5} for i in range(100)]), key(space_mode="free", codes=[]),
])
def test_valid(good: dict[str, Any]) -> None:
    assert faults(good, MODEL) == []


@pytest.mark.parametrize("bad, why", [
    (key(schema_version=1), "schema_version"), (key(schema_version="2"), "schema_version"),
    (key(schema_version=True), "schema_version"),
    (key([unit(cost=-1)]), "cost"), (key([unit(cost=float("inf"))]), "cost"), (key([unit(cost=float("nan"))]), "cost"),
    (key([unit(cost=10**400)]), "cost"), (key([unit(cost=10**5000)]), "cost"), (key([unit(cost=10**9 + 1)]), "at most"),
    (key([unit(cost=Decimal("1.0000000000000001"))]), "decimals"), (key([unit(cost=Decimal("-1e-400"))]), "0 or more"),
    (key([unit(cost=Decimal("1." + "0" * 40 + "1"))]), "decimals"),
    (key([unit(cost=1e-7)]), "decimals"), (key([unit(cost=1.1234567)]), "decimals"), (key([unit(cost="1")]), "cost"),
    (key([unit(cost=True)]), "cost"), (key([unit(cost=None)]), "cost"),
    (key([unit(f"{'A' * i}B") for i in range(451)]), "450"),
    (key([unit("AB"), unit("AB", "b")]), "twice"),
    (key([unit(pos="start")], space_mode="free"), "pos"), (key([unit(pos="word")], space_mode="free"), "pos"),
    (key([unit(pos="middle")]), "pos"),
    (key(codes=[{"word": "A", "entry": 0}, {"word": "A", "entry": 1}]), "twice"),
    (key(codes=[{"word": "A", "entry": 0}], space_mode="free"), "codes"),
    (key(codes=[{"word": "A" * (i + 1), "entry": 5} for i in range(101)]), "100"),
    (key(codes=[{"word": "A", "entry": 100}]), "entry"), (key(codes=[{"word": "A", "entry": -1}]), "entry"),
    (key(codes=[{"word": "", "entry": 1}]), "word"), (key(codes=[{"word": "A B", "entry": 1}]), "space"),
    (key(codes=[{"word": "A"}]), "fields"), (key(codes={}), "lists"),
    (key([unit("")]), "glyphs"), (key([unit("A B")]), "space"), (key([unit("A\t")]), "space"),
    (key([unit(5)]), "glyphs"),
    (key([unit(out="abcde")]), "out"), (key([unit(out="A")]), "alphabet"), (key([unit(out="1")]), "alphabet"),
    (key([unit(out="?")]), "alphabet"), (key([unit(out="z")]), "alphabet"), (key([unit(out=None)]), "out"),
    (key([{**unit(), "note": "x"}]), "fields"), (key([{"glyphs": "A"}]), "fields"), (key(["A"]), "fields"),
    (key(units="A"), "lists"), (key(language="mira"), "language"), (key(space_mode="loose"), "space_mode"),
    (key(space_mode=None), "space_mode"), (key(extra=1), "fields"), ({"units": []}, "fields"), (None, "object"),
    ([], "object"),
])
def test_invalid(bad: Any, why: str) -> None:
    with pytest.raises(InvalidKey, match=why):
        parse(bad, MODEL)


def test_costs_become_whole_numbers() -> None:
    got = parse(json.loads(json.dumps(key([unit(cost=0.1), unit("B", cost=0.000001), unit("C", cost=3)]))), MODEL)
    assert [u.cost for u in got.units] == [100_000, 1, 3_000_000]
    exact = key([unit(cost=Decimal("999999999.999999")), unit("B", cost=10**9), unit("C", cost=Decimal("1.500000000")),
                 unit("D", cost=Decimal("0E-9"))])
    assert [u.cost for u in parse(exact, MODEL).units] == [999_999_999_999_999, 10**15, 1_500_000, 0]

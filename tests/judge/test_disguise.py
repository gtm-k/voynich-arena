"""What a solver sees says nothing about the role of a text, and the translation back changes no result."""
from __future__ import annotations

import json
from typing import Any

from arena.judge import rule
from arena.judge.decode import decode
from arena.judge.disguise import NOWHERE, SIGNS, disguise, restore
from arena.judge.keys import faults, parse
from arena.types import Line
from tests.judge import fakes

MODEL = fakes.load("tala")
CONTROL = fakes.make_control("simple", "tala", "A", 0.05, 7, words=3000)


def signs(lines: tuple[Line, ...]) -> set[str]:
    return {g for x in lines for w in x.words for g in w}


def test_signs_come_from_one_list_and_names_are_numbers() -> None:
    lines = (Line("f1", "f1r", ("\ue0ab", "ab")), Line("f1", "f1v", ("b",)), Line("f9", "f1v", ("a?",)))
    seen, back = disguise(lines, 5)
    assert signs(seen) == set(SIGNS[:4]) and sorted(back.values()) == ["?", "a", "b", "\ue0ab"]
    assert [(x.sheet, x.page) for x in seen] == [("s1", "p1"), ("s1", "p2"), ("s2", "p3")]
    assert [tuple("".join(back[g] for g in w) for w in x.words) for x in seen] == [x.words for x in lines]


def test_the_order_follows_from_the_seed_alone() -> None:
    lines = CONTROL.unit.solving
    assert disguise(lines, 1) == disguise(lines, 1)
    orders = {tuple(disguise(lines, s)[1].values()) for s in range(20)}
    assert len(orders) == 20
    more = (*lines, *([Line("s1", "s1", (lines[0].words[0][0] * 50,))] * 50))       # other frequencies, same order
    assert disguise(more, 1)[1] == disguise(lines, 1)[1]


def hidden(key: Any, back: dict[str, str]) -> Any:
    new = {g: s for s, g in back.items()}
    return {**key, "units": [{**u, "glyphs": "".join(new[g] for g in u["glyphs"])} for u in key["units"]]}


def test_judging_after_the_translation_gives_the_same_result() -> None:
    _, back = disguise(CONTROL.unit.solving, 3)
    key = json.loads(json.dumps(CONTROL.key))
    key["units"] = [u for u in key["units"] if u["glyphs"] in back.values()]
    again = restore(hidden(key, back), back)
    assert again == key
    assert rule.single(again, CONTROL.unit.judged, MODEL) == rule.single(key, CONTROL.unit.judged, MODEL)


def test_codes_are_translated_too() -> None:
    raw = {"schema_version": 2, "space_mode": "hard", "language": "tala", "units": [],
           "codes": [{"word": "AB", "entry": 3}]}
    key = restore(raw, {"A": "x", "B": "y"})
    assert decode(parse(key, MODEL), [Line("s", "p", ("xy",))]).text == MODEL.words[3]


def test_a_sign_that_the_solver_never_saw_matches_nothing() -> None:
    key = restore(fakes.simple_key("tala", {"a": "A", "b": "x", "c": "y"}), {"A": "x"})
    assert [u["glyphs"] for u in key["units"]] == ["x", chr(NOWHERE), chr(NOWHERE + 1)]
    assert faults(key, MODEL) == []                              # two unseen signs are not a repeated pair
    assert decode(parse(key, MODEL), [Line("s", "p", ("xA",))]).text == "a?"


def test_a_broken_key_stays_broken() -> None:
    good = fakes.simple_key("tala", {"a": "A"})
    unit = good["units"][0]
    for bad in (None, [], {}, {**good, "units": None}, {**good, "units": [5]}, {**good, "units": [{}]},
                {**good, "units": [{**unit, "glyphs": 5}]}, {**good, "units": [{**unit, "glyphs": ""}]},
                {**good, "units": [{**unit, "glyphs": "A A"}]}, {**good, "units": [unit, unit]},
                {**good, "codes": 5}, {**good, "codes": [{"word": 1, "entry": 1}]}):
        assert faults(bad, MODEL) and faults(restore(bad, {"A": "x"}), MODEL)

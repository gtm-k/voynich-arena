"""Section 3 of the contract: rule D on its limits."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any

import pytest

from arena.judge import rule
from arena.judge.decode import decode
from arena.judge.keys import parse
from arena.types import Decoded, Line


@dataclass
class Flat:
    """A model in which every letter has the same score f."""
    name: str
    f: float = -3.0
    t: float = -3.0
    alphabet: str = "abcdefghijklmnopqrst"
    words: tuple[str, ...] = ("a",)

    def log2prob(self, text: str) -> float:
        return self.f * len(text)

    def table(self) -> Any:
        raise NotImplementedError

    def threshold(self, letters: int) -> float | None:
        return self.t if letters >= 1000 else None


MODEL = Flat("x")


def mixed(n: int) -> str:
    return "".join(random.Random(n).choices(MODEL.alphabet, k=n))


def decoded(n: int = 1000, glyphs: int = 1000, covered: int | None = None, empty: int = 0, top: int = 10) -> Decoded:
    return Decoded(mixed(n), glyphs, glyphs if covered is None else covered, empty, {"unit 0": top})


def failed(d: Decoded, model: Flat = MODEL, codes: bool = False) -> set[str]:
    got = rule.measure(d, model, codes, model.threshold(len(d.text)))
    return {name[0] for name, ok in got.conditions.items() if not ok}


def test_all_conditions_hold() -> None:
    assert failed(decoded()) == set()


def test_condition_1() -> None:
    assert failed(decoded(), Flat("x", -3.0, -3.0)) == set()
    assert failed(decoded(), Flat("x", -3.0000001, -3.0)) == {"1"}
    assert failed(decoded(999)) == {"1"}


@pytest.mark.parametrize("covered, empty, bad", [(950, 100, set()), (949, 0, {"2"}), (1000, 101, {"2"})])
def test_condition_2(covered: int, empty: int, bad: set[str]) -> None:
    assert failed(decoded(covered=covered, empty=empty)) == bad


@pytest.mark.parametrize("n, glyphs, codes, bad", [
    (1000, 5000, False, set()), (1000, 5001, False, {"3"}), (1500, 1000, False, set()), (1501, 1000, False, {"3"}),
    (1501, 1000, True, set()), (3000, 1000, True, set()), (3001, 1000, True, {"3"}), (1000, 5001, True, {"3"})])
def test_condition_3(n: int, glyphs: int, codes: bool, bad: set[str]) -> None:
    assert failed(decoded(n, glyphs), codes=codes) == bad


def test_condition_4_share_of_one_unit() -> None:
    assert failed(decoded(top=250)) == set()
    assert failed(decoded(top=251)) == {"4"}


def test_condition_4_repeated_string() -> None:
    def text(copies: int) -> str:
        # 1007 letters have 1000 windows; the string stands apart, so it fills exactly that many windows
        filler = mixed(1007 - 8 * copies).replace("t", "s")
        step = len(filler) // copies
        parts = [filler[i * step:(i + 1) * step] + "tttttttt" for i in range(copies)]
        return "".join(parts) + filler[copies * step:]
    for copies, bad in ((20, set()), (21, {"4"})):
        s = text(copies)
        assert len(s) == 1007 and sum(s[i:i + 8] == "t" * 8 for i in range(1000)) == copies
        assert failed(Decoded(s, 1007, 1007, 0, {})) == bad


def test_empty_output_fails() -> None:
    got = rule.measure(Decoded("", 1000, 1000, 1000, {}), MODEL, False, None)
    assert (got.f, got.t, got.passed) == (None, None, False)
    assert not rule.measure(Decoded("", 0, 0, 0, {}), MODEL, False, None).passed


def test_a_model_that_gives_no_number_is_an_error() -> None:
    with pytest.raises(ValueError, match="gave nan"):
        rule.measure(decoded(), Flat("x", float("nan")), False, -3.0)


def test_the_official_rule_comes_first_and_is_the_only_official_one() -> None:
    assert rule.RULES[0] is rule.OFFICIAL and [r.name for r in rule.RULES] == ["2.2", "2.1"]
    assert rule.RULES[1].standing == "first rule, replaced"
    assert [r.standing for r in rule.RULES].count("official") == 1
    assert len({r.name for r in rule.RULES}) == len(rule.RULES)


def test_the_threshold_of_the_official_rule() -> None:
    """Two signs that both give "ab" share one count, a code is one item, an empty unit is none, "?" is one."""
    model = Flat("x", words=("abcd",))
    raw = {"schema_version": 2, "space_mode": "hard", "language": "x", "codes": [{"word": "KK", "entry": 0}], "units": [
        {"glyphs": g, "out": o, "cost": 1, "pos": "any"} for g, o in (("A", "ab"), ("B", "ab"), ("C", "c"), ("D", ""))]}
    key = parse(raw, model)
    got = decode(key, [Line("s", "p", ("AB", "A", "C", "DD", "KK", "KK", "x", "B"))])
    assert got.text == "ababab" + "c" + "abcdabcd" + "?" + "ab"
    # 8 items: ab 4 times, abcd 2 times, c and ? once
    want = (4 * math.log2(4 / 8) + 2 * math.log2(2 / 8) + 2 * math.log2(1 / 8)) / 18
    assert rule.OFFICIAL.threshold(got, key, model) == pytest.approx(want, abs=1e-12)
    assert rule.OFFICIAL.threshold(Decoded("", 5, 5, 5, {"unit 3": 0}), key, model) is None


def test_the_official_rule_ranks_by_its_own_gain_and_keeps_the_other_conditions() -> None:
    one, two = Flat("x", -4.3, -9), Flat("y", -4.2, -4)        # 20 letters, nearly uniform: the new T is about -4.3
    old = rule.ranked({m.name: key(m.name) for m in (one, two)}, LINES, [one, two], rule.RULES[1])
    new = rule.ranked({m.name: key(m.name) for m in (one, two)}, LINES, [one, two])
    assert (old.language, new.language, new.d) == ("x", "y", True)
    assert new.margin == pytest.approx(0.1)
    assert new.parts[0].t == new.parts[1].t == pytest.approx(-math.log2(20), abs=0.02)
    nulls = rule.single(key("y", drop=3), LINES, Flat("y", -1))
    assert nulls.d is False and [k[0] for k, ok in nulls.parts[0].conditions.items() if not ok] == ["2"]
    short = rule.single(key("y", drop=8), LINES, Flat("y", -1))
    assert short.d is False and short.over is None                            # under 1,000 letters


# --- ranking of languages ---

LINES = [Line("s", "p", (mixed(1200),))]


def key(language: str, drop: int = 0, **other: Any) -> dict[str, Any]:
    """Every letter stands for itself; the first `drop` letters of the alphabet give nothing."""
    units = [{"glyphs": c, "out": "" if i < drop else c, "cost": 1, "pos": "any"}
             for i, c in enumerate(MODEL.alphabet)]
    return {"schema_version": 2, "space_mode": "free", "language": language, "units": units, **other}


def rank(*models: Flat, **keys: Any) -> rule.Verdict:
    return rule.ranked({m.name: keys.get(m.name, key(m.name)) for m in models}, LINES, models)


def test_the_largest_lead_wins_and_the_margin_is_over_the_next() -> None:
    got = rank(Flat("x", -3), Flat("y", -2.5), Flat("z", -4))
    assert (got.d, got.language, got.margin) == (True, "y", 0.5)
    assert got.over == pytest.approx(-2.5 - got.parts[1].t)


def test_a_tie_goes_to_the_first_language_of_the_cell() -> None:
    assert rank(Flat("y"), Flat("x")).language == "y"
    assert rank(Flat("x"), Flat("y")).language == "x"
    assert rank(Flat("x"), Flat("y")).margin == 0


def test_d_is_judged_on_the_best_language_only() -> None:
    got = rank(Flat("x", -3, -3), Flat("y", -1, -4), y=key("y", drop=3))        # y leads, but has too many nulls
    assert (got.d, got.language) == (False, "y")


def test_a_short_language_is_left_out() -> None:
    got = rank(Flat("x", -3, -3), Flat("y", -3, -9), y=key("y", drop=8))
    assert (got.d, got.language, got.margin) == (True, "x", None)
    assert len(got.parts) == 2


def test_all_languages_short() -> None:
    got = rank(Flat("x"), Flat("y"), x=key("x", drop=8), y=key("y", drop=20))
    assert (got.valid, got.d, got.language, got.over, got.margin) == (True, False, "none", None, None)


def test_one_invalid_or_absent_key_makes_the_run_invalid() -> None:
    got = rank(Flat("x"), Flat("y"), y=key("y", schema_version=1))
    assert (got.valid, got.d, got.language) == (False, None, "none")
    assert "y: schema_version" in got.faults[0]
    assert not rule.ranked({"x": key("x")}, LINES, [Flat("x"), Flat("y")]).valid


def test_single_key_form() -> None:
    got = rule.single(key("x"), LINES, Flat("x"))
    assert (got.valid, got.d, got.language, got.margin) == (True, True, "x", None)
    assert rule.single(key("x", drop=8), LINES, Flat("x")).d is False                  # under 1,000 letters
    bad = rule.single(key("y"), LINES, Flat("x"))
    assert (bad.valid, bad.d) == (False, None)


# --- a control is read ---

def slow_distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


def test_edit_distance() -> None:
    rng = random.Random(3)
    for _ in range(400):
        a, b = ("".join(rng.choices("abc?", k=rng.randint(0, 90))) for _ in range(2))
        assert rule.edit_distance(a, b) == slow_distance(a, b)


def test_distance_limit() -> None:
    true = "a" * 1000
    assert rule.close_enough("b" * 300 + "a" * 700, true)
    assert not rule.close_enough("b" * 301 + "a" * 699, true)
    assert not rule.close_enough("", "")


def test_a_control_is_read_only_in_its_own_language_and_near_its_plaintext() -> None:
    x, y, plain = Flat("x", -3, -4), Flat("y", -3, -3.5), LINES[0].words[0]
    keys = {"x": key("x"), "y": key("y")}
    verdict = rule.ranked(keys, LINES, [x, y])
    assert verdict.d and verdict.language == "x"
    assert rule.is_read(verdict, keys, LINES, x, plain)
    assert not rule.is_read(verdict, keys, LINES, y, plain)
    assert not rule.is_read(verdict, keys, LINES, x, plain[::-1])
    low = rule.ranked(keys, LINES, [Flat("x", -5, -4)])
    assert not rule.is_read(low, keys, LINES, x, plain)


@pytest.mark.parametrize("empty", [[], LINES])
def test_zero_letters_fails_both_rules(empty: list[Line], monkeypatch: pytest.MonkeyPatch) -> None:
    def unused(*args: object) -> None:
        pytest.fail("an empty output must fail before any model lookup")

    monkeypatch.setattr(MODEL, "log2prob", unused)
    monkeypatch.setattr(MODEL, "threshold", unused)
    for by in rule.RULES:
        raw = key("x", drop=20)
        one = rule.single(raw, empty, MODEL, by)
        assert one.valid and one.d is False and one.parts[0].f is one.parts[0].t is None
        many = rule.ranked({"x": raw}, empty, [MODEL], by)
        assert (many.valid, many.d, many.language, many.margin) == (True, False, "none", None)

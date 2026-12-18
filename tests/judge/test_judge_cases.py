"""Section 7 of the contract: keys that D has to refuse, and the true key that it has to accept."""
from __future__ import annotations

import math
import random
from collections import Counter
from functools import cache
from typing import Any

import pytest

from arena import runner
from arena.judge import rule
from arena.judge.decode import _Cutter, decode
from arena.judge.keys import parse
from arena.types import LangModel, Line
from tests.judge import fakes

MODEL = fakes.load("tala")
CONTROL = fakes.make_control("simple", "tala", "A", 0.0, 7, words=3000)
LINES = CONTROL.unit.judged
TRUE = {u["glyphs"]: u["out"] for u in CONTROL.key["units"]}


def failed(key: Any, model: fakes.FakeModel = MODEL) -> set[str]:
    got = rule.single(key, LINES, model)
    assert got.valid, got.faults
    assert got.d == all(got.parts[0].conditions.values())
    return {name[0] for name, ok in got.parts[0].conditions.items() if not ok}


def key(table: dict[str, str]) -> dict[str, Any]:
    return fakes.simple_key("tala", {}) | {
        "units": [{"glyphs": g, "out": o, "cost": 1, "pos": "any"} for g, o in table.items()]}


def rarest(share: float) -> list[str]:
    """Glyph types that together make up at least this share of the judged part."""
    count = Counter("".join(w for x in LINES for w in x.words)).most_common()
    out, total = [], 0
    for g, n in count:
        if total < share * sum(n for _, n in count):
            out.append(g)
            total += n
    return out


def test_true_key_is_accepted() -> None:
    assert failed(CONTROL.key) == set()


@pytest.mark.parametrize("language", ["tala", "mira"])
@pytest.mark.parametrize("by", rule.RULES, ids=lambda r: r.name)
def test_true_key_of_a_control_with_5_percent_copying_error(language: str, by: rule.Rule) -> None:
    for seed in range(1, 6):
        c = fakes.make_control("simple", language, "B", 0.05, seed, words=3000)
        assert rule.single(c.key, c.unit.judged, fakes.load(language), by).d


def test_constant_output() -> None:
    assert "4" in failed(key(dict.fromkeys(TRUE, "a")))


def test_stock_phrase_from_one_unit() -> None:
    top = rarest(0.01)[0]
    word = next(w for w in MODEL.words if len(w) == 4)
    assert "4" in failed(key({**TRUE, top: word}))


def test_thirty_percent_nulls() -> None:
    assert "2" in failed(key({**TRUE, **dict.fromkeys(rarest(0.3), "")}))


def test_eighty_percent_coverage() -> None:
    gone = rarest(0.2)
    assert "2" in failed(key({g: o for g, o in TRUE.items() if g not in gone}))


def test_f_just_below_t(monkeypatch: pytest.MonkeyPatch) -> None:
    # In 2.2 the uses of the key fix T. Vary F alone, by one step in floating point.
    parts = rule.single(CONTROL.key, LINES, MODEL).parts[0]
    assert parts.t is not None and rule.OFFICIAL.name == "2.2"
    total = parts.t * parts.letters
    monkeypatch.setattr(type(MODEL), "log2prob", lambda self, text: total)
    assert failed(CONTROL.key) == set()
    total = math.nextafter(total, -math.inf)
    assert failed(CONTROL.key) == {"1"}


def test_empty_output() -> None:
    assert {"1", "2", "3", "4"} == failed(key(dict.fromkeys(TRUE, "")))


def test_all_unknown() -> None:
    assert {"1", "2"} <= failed(key({}))


def model_of(name: str) -> LangModel:
    return fakes.load(name) if name == "tala" else runner.load(name)


@cache
def fitted(name: str) -> tuple[dict[str, Any], tuple[Line, ...]]:
    """A key of 450 units for a meaningless text, fitted on the solving part by changing one unit at a time, and the
    judged part of that text."""
    model = model_of(name)
    unit = fakes.gibberish("A", "fit", words=3000)
    rng = random.Random(5)
    text = ["".join(x.words) for x in unit.solving]
    grams = Counter(x[i:i + n] for x in text for n in (1, 2, 3) for i in range(len(x) - n + 1))
    chosen = [g for g in grams if len(g) == 1]
    chosen += [g for g, _ in grams.most_common() if len(g) > 1][:450 - len(chosen)]
    assert len(chosen) == 450
    sample = "".join(rng.choices(model.words, k=4000))
    units = [{"glyphs": g, "out": "", "cost": round(1 / len(g), 6), "pos": "any"} for g in chosen]
    raw = {"schema_version": 2, "space_mode": "free", "language": name, "units": units}

    def draw(i: int) -> str:
        at = rng.randrange(len(sample) - 4)
        return sample[at:at + min(len(chosen[i]), 4)]

    # the outputs do not change how the text is cut, so it is cut once
    cutter = _Cutter(parse(raw, model))
    path = [i for x in text for i in cutter.path(x)]
    outs = [draw(i) for i in range(450)]

    def score() -> float:
        got = "".join([outs[i] for i in path])
        return model.log2prob(got) / len(got)

    first = best = score()
    for _ in range(15):
        for i in sorted(set(path)):
            old, outs[i] = outs[i], draw(i)
            if (now := score()) > best:
                best = now
            else:
                outs[i] = old
    for u, o in zip(units, outs, strict=True):
        u["out"] = o
    assert best > first + 1                                             # the fit on the solving part is a good one
    return raw, unit.judged


too_low = pytest.mark.xfail(strict=True, reason="known limit: T of version 2.1 (20% random letters) "
                                                "lies below the F of a fitted key, so D is true where section 7 asks "
                                                "for false")


@pytest.mark.parametrize("name", ["tala", "latin"])
@pytest.mark.parametrize("by", [pytest.param(rule.RULES[1], marks=too_low, id="2.1"),
                                pytest.param(rule.OFFICIAL, id="2.2")])
def test_a_key_of_450_units_fitted_to_a_markov_text(name: str, by: rule.Rule) -> None:
    """It scores well on its own part, and D refuses it."""
    raw, judged = fitted(name)
    got = rule.single(raw, judged, model_of(name), by)
    assert got.valid and got.d is False
    assert not got.parts[0].conditions["1 F is at least T"]


@pytest.mark.parametrize("name", ["tala", "latin"])
def test_the_same_letters_can_get_different_decisions_under_the_official_rule(name: str) -> None:
    """A known limit of version 2.2, kept here so that nobody is surprised by it.

    The text is 2,000 words drawn one by one from the word list. One key spells it letter by letter, the other has a
    code for each word. Both give the same letters. Version 2.1 treats them alike. Version 2.2 gives no credit for
    the words that the codes bring with them, so it accepts the first key and refuses the second.
    """
    model = model_of(name)
    signs = dict(zip(model.alphabet, fakes.GLYPHS, strict=False))
    words = list(dict.fromkeys(model.words))
    text = random.Random(501).choices(words, k=2000)
    lines = fakes.lines_of(["".join(signs[c] for c in w) for w in text])
    spells = fakes.simple_key(name, signs)
    coded = {**spells, "codes": [{"word": "".join(signs[c] for c in w), "entry": model.words.index(w)} for w in words]}
    assert decode(parse(spells, model), lines).text == decode(parse(coded, model), lines).text == "".join(text)
    new, old = ([rule.single(k, lines, model, by) for k in (spells, coded)] for by in rule.RULES)
    assert [v.d for v in old] == [True, True] and old[0].over == old[1].over
    assert [v.d for v in new] == [True, False]

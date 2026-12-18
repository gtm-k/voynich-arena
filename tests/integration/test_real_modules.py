"""The judge and the runner with the real languages, text units and controls.

The shape of every input comes from the manuscript, so these tests may load it. They decode only through rule.decode,
where a guard refuses every manuscript line of three or more words. Shorter lines are not guarded, since a made text can
hold the same one. Seeds are tuning seeds.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from arena import runner
from arena.controls import FAMILIES, NEGATIVES
from arena.judge import records, rule
from arena.judge.cell import Cell, cell_from, check_pair, final_jobs
from arena.judge.disguise import SIGNS, disguise
from arena.judge.keys import Key, parse
from arena.judge.status import MANUSCRIPT
from arena.types import Decoded, Line


@pytest.fixture(autouse=True)
def manuscript_is_never_decoded(monkeypatch: pytest.MonkeyPatch) -> None:
    units = [runner.manuscript_unit(x) for x in "AB"]
    closed = {x.words for u in units for x in (*u.solving, *u.judged) if len(x.words) > 2}

    real = rule.decode

    def guarded(key: Key, lines: Sequence[Line]) -> Decoded:
        assert not any(x.words in closed for x in lines), "a test tried to decode the manuscript"
        return real(key, lines)
    monkeypatch.setattr(rule, "decode", guarded)


def test_the_guard_works() -> None:
    key = runner.make_control("simple", "latin", "A", 0.0, 1).key
    with pytest.raises(AssertionError, match="decode the manuscript"):
        rule.single(key, runner.manuscript_unit("A").solving, runner.load("latin"))


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("language", ["latin", "italian"])
def test_the_true_key_gives_the_plaintext(family: str, language: str) -> None:
    model = runner.load(language)
    for layout in "AB":
        for seed in (1, 2):
            c = runner.make_control(family, language, layout, 0.0, seed)
            key = parse(c.key, model)
            assert rule.decode(key, c.unit.solving).text == "".join(c.plain_solving)
            assert rule.decode(key, c.unit.judged).text == "".join(c.plain_judged)


@pytest.mark.parametrize("by", rule.RULES, ids=lambda r: r.name)
@pytest.mark.parametrize("family", FAMILIES)
def test_d_accepts_the_true_key_at_5_percent_error(family: str, by: rule.Rule) -> None:
    for layout in "AB":
        c = runner.make_control(family, "latin", layout, 0.05, 1)
        assert rule.single(c.key, c.unit.judged, runner.load("latin"), by).d


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("language", ["latin", "italian"])
def test_1500_judged_words_give_at_least_1000_letters(family: str, language: str) -> None:
    for layout in "AB":
        c = runner.make_control(family, language, layout, 0.0, 1)
        lines, words = [], 0
        for x in c.unit.judged:
            lines.append(Line(x.sheet, x.page, x.words[:1500 - words]))
            words += len(lines[-1].words)
        assert words == 1500
        assert len(rule.decode(parse(c.key, runner.load(language)), lines).text) >= 1000


def test_solver_input_looks_the_same_for_every_role() -> None:
    for layout in "AB":
        units = [runner.make_control("simple", "latin", layout, 0.0, 1).unit, runner.manuscript_unit(layout)]
        units += [runner.make_negative(f, "simple", "latin", layout, 0.0, 1).unit for f in NEGATIVES]
        names = set()
        for unit in units:
            seen, back = disguise(unit.solving, 7)
            shown = {g for x in seen for w in x.words for g in w}
            assert shown == set(SIGNS[:len(shown)]) and set(back) == shown
            names.add(tuple((x.sheet, x.page, len(x.words)) for x in seen))
        assert len(names) == 1                                   # same sheets, pages and words in each line


def test_a_pair_with_zero_and_minus_zero_error_gets_the_same_100_inputs() -> None:
    raw = json.loads((Path(__file__).resolve().parents[2] / "examples" / "cell-simple-latin.json").read_text("utf-8"))
    one, two = cell_from({**raw, "error": 0.0}), cell_from({**raw, "name": "other", "error": -0.0})
    check_pair(one, two)

    def hashes(cell: Cell) -> list[tuple[str, str]]:
        out = []
        for job in final_jobs(cell, "a salt of this test"):
            if job.group != MANUSCRIPT:
                unit, known = runner._make_input(job, cell, runner, "final")
                out.append((records.digest(records.pack(unit.solving)),
                            records.digest(records.input_of(job, unit.judged, known))))
        return out
    first = hashes(one)
    assert len(first) == len(set(first)) == 100
    assert first == hashes(two)


def test_models_of_the_solver_and_of_the_judge_agree() -> None:
    model: Any = runner.load("latin")
    text = "".join(runner.make_control("simple", "latin", "A", 0.0, 3).plain_judged)[:2000]
    a, table = len(model.alphabet) + 1, model.table()
    ids = [a - 1] * 4 + [model.alphabet.index(c) for c in text]
    total = sum(float(table[((ids[i] * a + ids[i + 1]) * a + ids[i + 2]) * a + ids[i + 3], ids[i + 4]])
                for i in range(len(text)))
    assert table.shape == (a**4, a)
    assert total == pytest.approx(model.log2prob(text), abs=0.01)

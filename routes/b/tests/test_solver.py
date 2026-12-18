"""The sign step, the letter search and the two solvers, on made texts with a known key."""
from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from arena.judge import rule
from arena.judge.disguise import disguise, restore
from arena.judge.keys import parse
from arena.types import Line
from routes.b import known, solver, sources
from routes.b.align import align
from routes.b.cipher import KNOWN, RANDOM, draw_tables
from routes.b.coverage import coverage
from routes.b.search import _anneal, first_guess, full_score, keep_tie, search, short_table
from routes.b.tables import SLOTS, grammar

SETTINGS = {"starts": 2, "trials": [40000, 30000, 20000], "sign_starts": 5}
ROOT = Path(__file__).resolve().parents[3]


def test_the_sign_step_finds_the_signs_of_a_control() -> None:
    c = sources.make_control(RANDOM, "latin", "B", 0.0, 3)
    seen, back = disguise(c.unit.solving, 3)
    found = align([x.words for x in seen], 3, 5)
    table = str.maketrans(found)
    assert all(w.translate(table) in grammar().reading for x in seen for w in x.words)
    uses = {s: sum(w.count(s) for x in seen for w in x.words) for s in back}
    assert all(found[s] == back[s] for s in back if uses[s] > 50)


def test_the_sign_step_takes_texts_with_more_or_fewer_signs_than_the_list() -> None:
    many = align([["".join(map(chr, range(65, 65 + 40)))], ["AB", "BC"]], 1, 2)
    assert len(many) == 40 and len(set(many.values())) == 40
    assert set(many.values()) >= set(grammar().glyphs)
    assert len(align([["AB", "A"]], 1, 2)) == 2


def test_the_short_tables_are_the_shorter_orders_of_the_model() -> None:
    model = sources.load("italian")
    a, place = len(model.alphabet) + 1, model.alphabet.index
    for order, text in ((2, "ch"), (3, "che")):
        z = 0
        for c in text:
            z = z * a + place(c)
        want = model.log2prob(text) - model.log2prob(text[:-1])
        assert short_table(model.table(), order)[z] == pytest.approx(want, abs=1e-5)


def test_the_score_is_the_judges_score_and_the_kept_sum_is_exact() -> None:
    model, g = sources.load("italian"), grammar()
    a, rng = len(model.alphabet) + 1, np.random.default_rng(1)
    ids = rng.integers(0, 415, 3000).astype(np.int32)
    drawn = draw_tables(RANDOM, "italian", model.alphabet, rng)
    letters = np.array([*drawn.letters, a - 1], dtype=np.int32)
    text = "".join((model.alphabet + "?")[letters[i]] for i in ids)
    flat = np.asarray(model.table()).ravel()
    assert full_score(ids, letters, flat, a, 5) == pytest.approx(model.log2prob(text), abs=0.01)
    for order in (2, 3, 5):
        table = short_table(model.table(), order)
        got = _anneal(ids, letters, table, a, order, 5000, 5.0, 0.5, np.array(g.tied), SLOTS, 18, 7)
        assert got == pytest.approx(full_score(ids, letters, table, a, order), abs=0.01)
        assert letters[g.tied[0]] == letters[g.tied[1]] and letters[414] == a - 1
        for k in range(0, 414, SLOTS):
            assert sorted(letters[k:k + SLOTS]) == [*range(21), 21, 21]


def test_the_first_guess_keeps_the_rules() -> None:
    letters = first_guess(np.arange(414, dtype=np.int32), np.log2(np.linspace(1, 2, 23)))
    keep_tie(letters)
    assert all(sorted(letters[k:k + SLOTS]) == list(range(23)) for k in range(0, 414, SLOTS))
    assert letters[grammar().tied[0]] == letters[grammar().tied[1]]


def _solved(language: str, searched: str, text: str = "control") -> tuple[Any, str, str]:
    """The key on the original signs, the judged part that it gives, and the true one."""
    make = sources.make_control(RANDOM, language, "A", 0.0, 4)
    seen, back = disguise(make.unit.solving, 4)
    key = restore(solver.solve(seen, sources.load(searched), 4, SETTINGS), back)
    return key, rule.decode(parse(key, sources.load(searched)), make.unit.judged).text, "".join(make.plain_judged)


@pytest.mark.parametrize("language", ["latin", "italian"])
def test_recovery_at_0_percent_error(language: str) -> None:
    _, got, true = _solved(language, language)
    assert rule.edit_distance(got, true) <= 0.03 * len(true)


def test_shuffled_plaintext_is_not_recovered() -> None:
    twin = sources.make_negative("twin", RANDOM, "latin", "A", 0.0, 4)
    seen, back = disguise(twin.unit.solving, 4)
    model = sources.load("latin")
    key = restore(solver.solve(seen, model, 4, SETTINGS), back)
    part = rule.single(key, twin.unit.judged, model).parts[0]
    assert part.f is not None and part.f < -6


def test_the_same_arguments_give_the_same_key_and_no_data_file_is_opened(monkeypatch: pytest.MonkeyPatch) -> None:
    seen, _ = disguise(sources.make_control(RANDOM, "latin", "A", 0.0, 5).unit.solving, 5)
    model = sources.load("latin")
    model.table()
    real = io.open

    def guarded(file: Any, *args: Any, **kwargs: Any) -> Any:
        name = str(file).replace("\\", "/")
        assert not any(x in name for x in ("/corpora/", "controls.npz", "/open/", "/results/")), name
        return real(file, *args, **kwargs)
    monkeypatch.setattr("builtins.open", guarded)
    monkeypatch.setattr(io, "open", guarded)
    small = {"starts": 1, "trials": [2000, 2000, 2000], "sign_starts": 2}
    a, b = (json.dumps(solver.solve(seen, model, 9, small)) for _ in range(2))
    assert a == b


def test_the_solver_never_loads_the_published_letters() -> None:
    code = "import sys, routes.b.solver; print([m for m in sys.modules if m.startswith('routes.b.')])"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, check=True).stdout
    assert "routes.b.solver" in out and "published" not in out and "cipher" not in out and "sources" not in out


@pytest.mark.parametrize("language", ["latin", "italian"])
def test_meaningless_text_with_many_signs_still_gives_a_valid_key(language: str) -> None:
    unit = sources.make_negative("markov", RANDOM, "latin", "A", 0.0, 4).unit
    seen, back = disguise(unit.solving, 4)
    model = sources.load(language)
    small = {"starts": 1, "trials": [2000, 2000, 2000], "sign_starts": 2}
    for module in (solver, known):
        assert rule.single(restore(module.solve(seen, model, 4, small), back), unit.judged, model).valid


def test_a_language_with_too_many_letters_is_refused() -> None:
    with pytest.raises(ValueError, match="do not fit"):
        solver.solve([Line("-", "-", ("A",))], sources.load("german"), 1, SETTINGS)


def test_the_known_table_is_decoded() -> None:
    c = sources.make_control(KNOWN, "latin", "A", 0.0, 4)
    seen, back = disguise(c.unit.solving, 4)
    model = sources.load("latin")
    got = rule.decode(parse(restore(known.solve(seen, model, 4, {"sign_starts": 5}), back), model), c.unit.judged).text
    assert rule.edit_distance(got, "".join(c.plain_judged)) <= 0.01 * len(got)


def test_ids_of_words_outside_the_grammar() -> None:
    same = {g: g for g in grammar().glyphs}
    ids = solver.to_ids([Line("-", "-", ("dar", "zzz", "Cedy"))], same)
    assert ids.tolist() == [grammar().tied[0], 414, grammar().strings.index("Cedy")]
    assert len(search(ids, sources.load("latin").table(), 1, 1, (10, 10, 10))[1]) == 414


def test_coverage_counts() -> None:
    row = coverage(["dar", "SeeC", "zzz", "dardar", "dar"])
    assert row["words"] == 5 and row["one_string"] == 0.4 and row["types_that_fit"] <= 0.5
    assert row["fit"] + row["two_words_joined"] < 1

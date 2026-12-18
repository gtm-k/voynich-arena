"""Known truth for the models that give bits per symbol."""
from __future__ import annotations

from itertools import product
from typing import Any

import numpy as np
import pytest

from routes.g import segmental
from routes.g.link import Array
from routes.g.models import MODES, inner_split, ngram_bits, pairs, score, segmental_bits, start_gains
from routes.g.ngram import NGram, histories
from routes.g.segmental import Cells, Segmental
from routes.g.tests.synth import as_lines, chain_text, linked_text, sample, unit_text
from routes.g.text import ALPHABET, CERTAIN, GLine, stream


def test_histories_at_a_line_start() -> None:
    lines = [("p", "ab\n"), ("p", "cd\n"), ("q", "e\n")]
    at = {m: [h for i, h, _ in histories(lines, 4, m) if i] for m in MODES}
    assert at["reset"] == ["\n", "\nc", "\ncd", "\n", "\ne"]
    assert at["carry"] == ["ab\n", "b\nc", "\ncd", "\n", "\ne"]
    assert at["blind"] == ["ab.", "b.c", ".cd", ".", ".e"]
    assert [h for _, h, _ in histories(lines, 1, "carry")] == [""] * 8


@pytest.mark.parametrize("mode", MODES)
def test_ngram_chances_sum_to_one(mode: str) -> None:
    model = NGram(4, mode).fit(pairs(as_lines(chain_text(1, 30), 3)))  # type: ignore[arg-type]
    for seen in ("", "\n", "ace", "zzz", "ch\n"):
        assert sum(model.prob(seen, c) for c in ALPHABET) == pytest.approx(1)


def test_the_line_start_matters_only_where_it_should() -> None:
    """Every line starts with q, and no word inside it does: reset must beat blind, and carry adds nothing."""
    lines = sorted(as_lines([f"q{t[:12]}.{t[12:24]}.{t[24:]}" for t in chain_text(4, 300)], 12), key=lambda x: x.sheet)
    fit, judged = [x for x in lines if x.split == "fit"], [x for x in lines if x.split != "fit"]
    bits: dict[str, Array] = {m: np.array(ngram_bits(pairs(fit), pairs(judged), 3, m)) for m in MODES}
    diff = score(judged, bits, [("reset", "blind"), ("reset", "carry")], 5)["differences"]
    assert diff["reset - blind"]["high"] < 0
    assert abs(diff["reset - carry"]["value"]) < 0.002  # the extra history only changes the smoothing
    assert diff["reset - blind"]["value"] < -0.05


def brute(model: Segmental, text: str) -> float:
    """Chance of a line by listing every cut and every class."""
    def p(unit: str, z: int) -> float:
        count = model.counts.get(unit, np.zeros(model.states))[z]
        base = float(model.spelling([unit])[0])
        return float((count + model.strength * base) / (model.size[z] + model.strength))

    def rest(at: int, z: int) -> float:
        if at == len(text):
            return 1.0
        return sum(model.link[z, y] * p(text[at:at + k], y) * rest(at + k, y)
                   for k in range(1, min(4, len(text) - at) + 1) for y in range(1, model.states))
    return sum(p(text[:k], 0) * rest(k, 0) for k in range(1, min(4, len(text)) + 1))


def test_segmental_sums_over_all_cuts() -> None:
    model = Segmental(2, 5.0)
    model.fit([t[:9] + "\n" for t in unit_text(2, 40)], seed=1, rounds=5)
    texts = ["acehik\n", "zb\n", "\n", "yo.ka,e\n"]
    assert 2 ** -model.bits(texts) == pytest.approx([brute(model, t) for t in texts], rel=1e-9)


def test_segmental_chances_of_all_lines_sum_to_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(segmental, "ALPHABET", "\nab")
    model = Segmental(2, 3.0)
    model.fit(["ab\n", "a\n", "\n", "b\n", "\n", "aab\n"] * 5, seed=1, rounds=5)
    texts = ["".join(x) + "\n" for n in range(13) for x in product("ab", repeat=n)]
    assert (2 ** -model.bits(texts)).sum() == pytest.approx(1, abs=0.01)
    assert (2 ** -model.bits(texts)).sum() <= 1 + 1e-9


def test_em_never_lowers_its_objective() -> None:
    trace = Segmental(3, 20.0).fit([t + "\n" for t in unit_text(5, 100)], seed=2, rounds=25)
    assert (np.diff(trace) > -1e-6).all() and trace[-1] > trace[0]


def test_the_last_objective_is_that_of_the_final_parameters() -> None:
    """Restarts are ranked by it, so it has to belong to the parameters that are used."""
    texts = [t + "\n" for t in unit_text(5, 60)]
    short, longer = Segmental(2, 20.0), Segmental(2, 20.0)
    ends, marks = short.fit(texts, seed=2, rounds=10), []
    more = longer.fit(texts, seed=2, rounds=20, each=lambda n: marks.append((n, longer.bits(texts).sum())), every=10)
    assert len(ends) == 11 and ends == pytest.approx(more[:11])
    assert [n for n, _ in marks] == [10, 20]
    assert marks[0][1] == pytest.approx(short.bits(texts).sum())


def test_scores_for_each_glyph_count_glyphs_only() -> None:
    lines = [GLine("S1", "p", "H/A", "H/A", "A", "1", "validation", ("ab?", "c"), (CERTAIN,), False),
             GLine("S2", "q", "H/A", "H/A", "A", "1", "validation", ("abcd",), (), False)]
    found = score(lines, {"x": np.array([8.0, 8.0]), "y": np.array([4.0, 4.0])}, [("x", "y")], 5)
    assert (found["symbols"], found["glyphs"]) == (11, 8)
    assert found["bits_per_glyph"]["x"]["value"] == 2 and found["differences_per_glyph"]["x - y"]["value"] == 1


def starting_text(copies: bool) -> list[GLine]:
    """Paragraphs of three lines. Each line starts with q; with copies, a line that runs on from another
    starts with the last glyph of that line instead."""
    rng, lines = np.random.default_rng(5), []
    for s in range(12):
        last = "a"
        for i in range(60):
            goes_on = copies and i % 3 != 0
            body = [str(x) for x in rng.choice(list("acdehk"), 8)]
            words = ((last if goes_on else "q") + "".join(body[:4]), "".join(body[4:]))
            last = body[-1]
            lines.append(GLine(f"S{s}", f"p{s}", "H/A", "H/A", "A", "1", "fit" if s % 3 else "validation", words,
                               (CERTAIN,), i % 3 != 2 and i < 59))
    return lines


def gains(lines: list[GLine]) -> dict[str, Any]:
    return start_gains([x for x in lines if x.split == "fit"], [x for x in lines if x.split != "fit"], 3, 5)


def test_gains_by_kind_of_start() -> None:
    found = gains(starting_text(copies=True))
    runs_on, other, page = (found["by_start"][k] for k in ("continuation", "other start", "first of page"))
    assert (runs_on["starts"], other["starts"], page["starts"]) == (4 * 40, 4 * 19, 4)
    assert runs_on["carry_minus_reset"]["high"] < -1
    assert page["carry_minus_reset"]["value"] == 0


def test_gains_by_place_in_the_line_sit_where_the_habit_is() -> None:
    """The blind model mixes two habits: q at a line start, never q after the one space of the line.
    So it loses one bit at the first symbol and one bit at that space, which counts under "rest"."""
    found = gains(starting_text(copies=False))
    place = found["blind_minus_reset_by_place"]
    assert place["1"]["value"] == pytest.approx(1, abs=0.1)
    assert place["rest"]["value"] == pytest.approx(1, abs=0.1)
    assert abs(place["2"]["value"]) < 0.1 and abs(place["3"]["value"]) < 0.1
    total = sum(p["value"] for p in place.values())
    assert total == pytest.approx(found["blind_minus_reset_for_each_line"]["value"])

def test_a_unit_never_holds_a_line_end_inside() -> None:
    assert all("\n" not in u[:-1] for u in Cells(["ab\n", "\n"]).units)
    with pytest.raises(ValueError, match="line end"):
        Cells(["ab"])


def contest(streams: list[str]) -> dict[str, dict[str, float]]:
    """Hidden units against each n-gram with a reset; below zero means that hidden units predict better."""
    lines = as_lines(streams, 30)
    fit, judged = [x for x in lines if x.split == "fit"], [x for x in lines if x.split != "fit"]
    bits: dict[str, Array] = {str(n): np.array(ngram_bits(pairs(fit), pairs(judged), n, "reset")) for n in range(1, 6)}
    bits["units"] = segmental_bits([stream(x) for x in fit], [stream(x) for x in judged], 4, 10.0, 3)[1]
    return dict(score(judged, bits, [("units", str(n)) for n in range(1, 6)], 5)["differences"])


def test_hidden_units_win_on_text_made_of_hidden_units() -> None:
    assert all(d["high"] < 0 for d in contest(unit_text(6)).values())


def test_hidden_units_win_on_text_drawn_from_a_segmental_model() -> None:
    """The known truth that the plan asks for: text made by the model itself."""
    maker = Segmental(4, 10.0)
    maker.fit([t + "\n" for t in unit_text(9)], seed=4)
    drawn = sample(maker, 10)
    assert np.mean([len(t) for t in drawn]) > 20
    assert all(d["high"] < 0 for d in contest(drawn).values())


def test_hidden_units_do_not_win_on_a_plain_chain() -> None:
    assert contest(chain_text(7))["units - 3"]["low"] > 0


def test_inner_split_is_by_sheet_and_fixed() -> None:
    lines: list[GLine] = linked_text(8, frozenset())
    inner, held = inner_split(lines)
    assert {x.sheet for x in held}.isdisjoint(x.sheet for x in inner)
    assert len({x.sheet for x in held}) == 6 and inner_split(lines) == (inner, held)

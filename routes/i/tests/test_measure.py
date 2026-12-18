"""Examples and boundary cases for the Route I measurement."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from routes.g.text import GLine, split_line
from routes.i.lines import Line, Text, composite, counts, from_g, layout, shuffle
from routes.i.score import EDGE, bootstrap, fit, measure


def line(s: str, sheet: str = "one") -> Line:
    words, gaps = split_line(s)
    return from_g(GLine(sheet, "", "", "", "A", "", "fit", words, gaps, False))


def test_worked_example_and_production_validation() -> None:
    text = Text((line("xa.by"), line("zabw")), tuple(map(line, ["xab.y", "za.bw", "ab", "uv"])))
    result = measure(text)
    model = result.model
    assert model.m == 1 / 6
    assert model.predict("xaby") == (11 / 42, 97 / 252)
    assert model.predict("zabw") == (11 / 42, 55 / 252)
    assert model.predict(EDGE + "uv" + EDGE) == (model.m, model.m)
    assert model.predict(EDGE + "ab" + EDGE) == (11 / 42, 11 / 42)
    assert (result.gaps, result.spaces) == (8, 2)
    for ctx, reduction, auc in [("p1", 0.026790531, 13 / 24), ("p2", -0.073132414, 11 / 24)]:
        assert result.scores[ctx].reduction == pytest.approx(reduction, abs=1e-6)
        assert result.scores[ctx].auc == pytest.approx(auc, abs=1e-6)


def test_exclusions_in_both_parts_and_outer_context() -> None:
    x = line("a,b<->c?d.ef?")
    assert x.glyphs == "abc?def?"
    assert x.marks == ",|--.--"
    assert counts((x,)) == dict(gaps=7, eligible=2, spaces=1, uncertain=1, drawing=1,
                                beside_unknown=3, excluded=5, internal=0)
    result = measure(Text((x,), (x,)))
    assert (result.gaps, result.spaces) == (2, 1)
    assert result.model == fit((x,))
    assert result.model.m == 0.5
    assert result.model.predict("?def")[1] > result.model.predict("cdef")[1]
    assert result.model.predict("def?")[1] < result.model.predict("def" + EDGE)[1]
    both = counts((line("a,?<->b"),))
    assert both["excluded"] == 2 and both["beside_unknown"] == 2
    assert both["uncertain"] == both["drawing"] == 1


def test_composites_ignore_all_separators_and_keep_surviving_marks() -> None:
    assert composite(line("i.na")) == Line("one", "Ia", "-", 1)
    converted = composite(line("c<->t.h,i.in<->e.e?a.b"))
    assert converted == Line("one", "TNE?ab", ",|--.", 5)
    info = counts((converted,))
    assert (info["eligible"], info["spaces"], info["excluded"], info["internal"]) == (1, 1, 4, 5)
    assert composite(line("iii.n.eee")).glyphs == "iNEe"
    assert composite(line("x.i,n.a")).marks == ".."


def test_shuffles_are_within_surviving_stretches() -> None:
    x = composite(line("i.na.bbb,abcd.e<->gh?j.kl"))
    rng = np.random.default_rng(1)
    seen = set()
    for _ in range(50):
        y, possible = shuffle(x, rng)
        assert possible and y.glyphs == x.glyphs and y.internal == x.internal
        assert y.marks[4] == "," and y.marks[9] == "|" and y.marks[11:13] == "--"
        assert y.marks[:4] in ("-.--", "--.-")
        assert y.marks[5:9] in ("---.", ".---")
        assert y.marks[13:] in (".-", "-.")
        seen.add(y.marks)
    assert len(seen) > 1
    fixed = line("ab.cd,e<->f.g?j")
    assert shuffle(fixed, rng) == (fixed, False)


@pytest.mark.parametrize("train,valid", [([], ["a.b"]), (["a.b", "ab"], []), (["ab"], ["a.b"]),
                                          (["a.b"], ["ab"]), (["a?b"], ["a.b"])])
def test_unavailable(train: list[str], valid: list[str]) -> None:
    result = measure(Text(tuple(map(line, train)), tuple(map(line, valid))))
    for score in result.scores.values():
        assert score.reduction is None and score.auc is None and score.reason


def test_bootstrap_pools_repeated_sheets_including_cross_sheet_pairs() -> None:
    text = Text((line("a.bc"), line("acb")), (line("a.bc"), line("ab.c", "two"), line("abba", "two")))
    result = measure(text)
    one = bootstrap(result, 321)
    assert one == bootstrap(result, 321)
    for ctx in ("p1", "p2"):
        for metric in ("reduction", "auc"):
            interval = one[ctx][metric]
            all_one = measure(replace(text, validation=text.validation[:1] * 2))
            all_two = measure(replace(text, validation=text.validation[1:] * 2))
            values = [getattr(r.scores[ctx], metric) for r in (result, all_one, all_two)]
            assert interval.valid == 2000
            assert interval.bounds == pytest.approx((min(values), max(values)))
    bad = bootstrap(measure(replace(text, validation=(line("a.b"), line("ab", "two")))), 321)
    for intervals in bad.values():
        assert intervals["reduction"].valid == 2000
        auc = intervals["auc"]
        assert 0 < auc.valid < 2000 and auc.bounds is None and auc.reason


def test_open_layout_and_sheet_names() -> None:
    actual = layout()
    expected = {
        "A": (814, 370, "A2 A3 A4 B1 B3 B4 C1 C3 D4 F2 F4 G4 H2 O1 S1", "A1 C2 D3 E4 G3 O2"),
        "B": (1380, 671, "D2 E2 F1 F3 M2 M3 M5 N1 T1 T3 T5", "E1 G2 M1 T4 T6"),
    }
    for s, (n, k, train, valid) in expected.items():
        text = actual[s]
        assert (len(text.fit), len(text.validation)) == (n, k)
        assert {x.sheet for x in text.fit} == set(train.split())
        assert {x.sheet for x in text.validation} == set(valid.split())

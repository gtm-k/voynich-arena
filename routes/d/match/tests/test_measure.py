"""Small artificial populations. No drawing judgments."""
from __future__ import annotations

import math
import random
from typing import Any

import numpy as np
import pytest

from arena.core.ivtff import Line, Page
from routes.d.match import mapping, power, stats


def row(page: str, section: str = "Z", hand: str = "1") -> dict[str, Any]:
    return {"page": page, "section": section, "hand": hand, "sheet": page, "state": "labelled",
            "locus": page + ".1", "label_issue": None, "page_words": 1}


def test_extraction() -> None:
    p = Page("p", {"H": "4"}, [Line("p", "1", "@", "Lf", "a,b.cd"), Line("p", "2", "@", "Lz", "ab.c?"),
                              Line("p", "3", "@", "P0", "q,ok.ed.?dy"), Line("p", "4", "=", "Pt", "ch")])
    assert mapping.label(p.lines[0]) == "abcd"
    assert mapping.label(p.lines[1]) is None
    assert mapping.paragraph(p) == ["qok", "ed", "ch"]
    assert stats.similarity("ab", "abc") == pytest.approx(2 / 3)
    assert stats.hit("abcde", ["xyabcdex", "abc"]) == 0
    assert stats.hit("abcd", ["abxcd"]) == 1


def test_agreement_and_exclusions() -> None:
    rows = {str(i): row(str(i), "P") for i in range(6)}
    rows.update({x: row(x, "H") for x in ("p", "q", "r")})
    rows["1"]["state"] = "unclear"
    rows["2"]["label_issue"] = "short"
    rows["3"]["label_issue"] = "?"
    rows["4"]["state"] = "no label"
    rows["p"]["label_issue"] = "?"
    rows["q"]["page_words"] = 0
    rows["r"]["state"] = "unclear"
    offered = {"M1": [], "M2": [[str(i), "p"] for i in range(6)] + [["0", "q"], ["0", "r"]]}
    groups = stats.select(rows, offered, [["0", "p"], ["5", "p"]], [["0", "p"]])
    assert groups["M2"].yes == [("0", "p")]
    assert not groups["M2"].no
    assert groups["M2"].excluded == {"unclear": 2, "short": 1, "?": 1, "no label": 1,
                                      "empty page": 1, "one session": 1}


def test_blocks_pool_only_singletons_and_count_distinct_strings() -> None:
    rows = {"a": row("u"), "b": row("u"), "c": row("v"), "d": row("w"),
            "e": row("x", hand="2"), "f": row("y", section="P"), "g": row("u")}
    blocks = stats.blocks(rows, ["a", "a", "b", "c", "d", "e", "f"])
    assert sorted(sorted(b) for b in blocks.values()) == [["a", "b"], ["c", "d"], ["e"], ["f"]]
    assert stats.assignments(blocks, {i: i for i in rows}) == 4
    assert stats.assignments(blocks, {i: "x" for i in rows}) == 1


def test_swap_and_assignment_boundary() -> None:
    rows = {x: row("u") for x in "abcde"}
    rows["z"] = row("v")
    m1 = stats.Groups([("a", "z")], [(x, "z") for x in "bcde"])
    groups = {"M1": m1, "M2": stats.Groups([], [])}
    labels = dict(zip("abcdez", "abcdea", strict=True))
    result = stats.evaluate(rows, groups, labels, {}, 42)
    assert result["M1"]["assignments"] == 120
    assert result["M1"]["statistic"] == 1
    assert 0.17 < result["M1"]["p"] < 0.23
    labels["a"], labels["b"] = labels["b"], labels["a"]
    assert stats.evaluate(rows, groups, labels, {}, 42)["M1"]["statistic"] == -0.25
    labels["e"] = labels["d"]
    result = stats.evaluate(rows, groups, labels, {}, 42)
    assert result["M1"]["assignments"] == 60
    assert result["M1"]["reason"] == "fewer than 100 distinct assignments"
    assert result["result"] == "too few pairs" and "p" not in result["M1"]
    assert result["M1"]["draws"] == 9999
    assert abs(result["M1"]["null_mean"]) < .03


def test_unequal_lengths_through_sample() -> None:
    rows = {x: row("u") for x in "abc"}
    g = stats.Groups([("a", "b")], [("a", "c"), ("b", "c")])
    result, _ = stats.sample("M1", g, rows, {"a": "ab", "b": "abc", "c": "axxx"}, {},
                             np.random.default_rng(2))
    # ab -> abc costs one of three. Both edits to axxx cost three of four.
    assert result["mean_matches"] == pytest.approx(2 / 3)
    assert result["mean_non_matches"] == .25
    assert result["statistic"] == pytest.approx(5 / 12)


def test_one_assignment_has_a_null_mean_but_no_p() -> None:
    rows = {"a": row("part", "P"), "y": row("p", "H"), "z": row("q", "H")}
    groups = {"M1": stats.Groups([], []), "M2": stats.Groups([("a", "y")], [("a", "z")])}
    result = stats.evaluate(rows, groups, {"a": "abcd"}, {"p": ["abce"], "q": ["xxxx"]}, 32)
    r = result["M2"]
    assert r["assignments"] == 1 and r["statistic"] == r["null_mean"] == 1
    assert "p" not in r and "null_mean" not in result["M1"]
    assert result["result"] == "too few pairs"


def test_m2_page_stays_and_shared_object_moves_once() -> None:
    rows = {x: row("u", "P") for x in "abcde"}
    rows.update({x: row("plant" + x, "H") for x in "yz"})
    g = stats.Groups([("a", "z"), ("a", "y")], [(x, "z") for x in "bcde"])
    groups = {"M1": stats.Groups([], []), "M2": g}
    labels = {x: x * 4 for x in "abcde"}
    pages = {"planty": ["abcd"], "plantz": ["aaax"]}
    r = stats.evaluate(rows, groups, labels, pages, 312)["M2"]
    assert r["statistic"] == 0.5 and r["assignments"] == math.factorial(5)
    assert 0.16 < r["p"] < 0.24
    pages["plantz"] = ["xxxx"]
    r = stats.evaluate(rows, groups, labels, pages, 312)["M2"]
    assert r["reason"] == "constant draws" and "p" not in r


def test_max_correction_with_ties() -> None:
    draws = {"M1": np.array([0, 0, 0, 2]), "M2": np.array([30, 10, 10, 10])}
    assert stats.corrected(draws, {"M1": 2, "M2": 10}) == {"M1": 3 / 5, "M2": 1.}


def test_max_correction_against_direct_calculation() -> None:
    rng = np.random.default_rng(70)
    draws = {m: rng.integers(-90, 120, size=9999, dtype=np.int64) for m in ("M1", "M2")}
    obs = {"M1": -20, "M2": 103}
    largest = np.maximum.reduce([(d - d.mean()) / d.std() for d in draws.values()])
    got = stats.corrected(draws, obs)
    for m, d in draws.items():
        assert got[m] == (1 + np.count_nonzero(largest >= (obs[m] - d.mean()) / d.std())) / 10000


def test_too_few_disjoint_edges() -> None:
    assert len(power.independent([("x", k) for k in "abcd"], 2, random.Random(33))) == 1


def test_power_counts_all_runs_even_when_the_last_has_no_copy(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = {x: row("u") for x in "abcd"}
    pairs = [("a", "b"), ("c", "d")]
    groups = {"M1": stats.Groups(pairs, []), "M2": stats.Groups([], [])}
    donor = Page("d", {}, [Line("d", "1", "@", "Lf", "abcd")])
    # At each positive target, return one copy in 50 runs and none in 150.
    counts = iter(([1] * 50 + [0] * 150) * 2)

    def vary(edges: list[tuple[str, str]], count: int, rng: random.Random) -> list[tuple[str, str]]:
        return edges[:next(counts)] if count else []

    monkeypatch.setattr(power, "independent", vary)
    zero, small, quarter, half = power.simulate(rows, groups, ([donor], {"d": "other"}))["M1"]
    assert quarter["reached"] == half["reached"] == {"least": 0, "mean": .125, "most": .5}
    assert half["planted"] == {"least": 0, "mean": .25, "most": 1}
    assert zero["reached"] == {"least": 0, "mean": 0, "most": 0}
    assert small["reached"] == "not possible"


def test_plants_are_disjoint_and_do_not_change_the_part() -> None:
    rng = random.Random(2)
    group = stats.Groups([("a", "b"), ("b", "c"), ("c", "d"), ("a", "d")], [])
    for _ in range(20):
        chosen = power.independent(group.yes, 2, rng)
        assert len({x for pair in chosen for x in pair}) == 4
    rows = {x: row(x) for x in "abcd"}
    rows.update({"e": row("e", "P"), "t": row("target", "H")})
    groups = {"M1": group, "M2": stats.Groups([("e", "t")], [])}
    labels = {x: x * 4 for x in "abcde"}
    pages = {"target": ["xxxx"]}
    planted = power.plant(rows, groups, labels, pages, 50, rng, "abcdef")
    assert planted == {"M1": 2, "M2": 1}
    assert labels["e"] == "eeee" and len(pages["target"]) == 2 and stats.hit("eeee", pages["target"])
    assert sum(stats.similarity(labels[x], labels[y]) >= .75 for x, y in group.yes) == 2


def test_donors_do_not_reuse_test_sheets_or_page_sources() -> None:
    def page(k: str, kind: str, word: str) -> Page:
        return Page(k, {"H": "1"}, [Line(k, "1", "@", kind, word)])
    pages = [page("t", "P0", "real"), page("p", "Lf", "mine"), page("u", "Lf", "real"),
             page("a", "Lf", "other"), page("b", "P0", "made.up"), page("c", "P0", "leak")]
    pools = power.donors(pages, {"t": "S", "p": "R", "u": "S", "a": "A", "b": "B", "c": "A"}, {"S", "R"})
    assert pools.labels == ["other"] and pools.pages == [["made", "up"]]

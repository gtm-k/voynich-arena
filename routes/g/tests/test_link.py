"""Known truth for the edge link."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from routes.g.equal import equal_rule_differences, same_rule
from routes.g.link import (
    Junctions,
    information,
    inside_share,
    interval,
    junctions,
    link_draws,
    matched_draws,
    sheet_weights,
    shuffled_words,
)
from routes.g.tests.synth import linked_text
from routes.g.text import CERTAIN, GAP, KINDS, LINE_END, UNCERTAIN, GLine


def links(j: Junctions, draws: int = 300) -> dict[str, dict[str, float]]:
    weights = sheet_weights(len(j.sheets), draws, 5)
    return {k: interval(link_draws(j, [k], weights, 7)[0]) for k in KINDS}


def test_information_of_known_tables() -> None:
    tables = np.array([[5, 0, 0, 5], [5, 5, 5, 5], [0, 0, 0, 0]], dtype=float)
    assert information(tables, 2) == pytest.approx([1, 0, np.nan], nan_ok=True)


def test_shuffle_keeps_words_in_their_line() -> None:
    line_of = np.repeat([0, 1, 2], [3, 1, 4])
    order = shuffled_words(line_of, np.random.default_rng(1))
    assert sorted(order) == list(range(8)) and (line_of[order] == line_of).all()


def test_junctions_by_kind_and_unreadable_glyphs() -> None:
    lines = [GLine("S", "p", "H/A", "H/A", "A", "1", "fit", ("ab", "c?", "da"), (CERTAIN, GAP), True),
             GLine("S", "p", "H/A", "H/A", "A", "1", "fit", ("ba",), (), False)]
    j = junctions(lines)
    assert [KINDS[k] for k in j.kind] == [CERTAIN, GAP, LINE_END]
    assert list(j.position) == [0, 2, 3]
    _, info = link_draws(j, [GAP], sheet_weights(1, 2, 1), 1)
    assert (info["junctions"], info["dropped_unreadable"]) == (0, 1)


def test_a_link_planted_only_at_certain_spaces_is_found_only_there() -> None:
    found = links(junctions(linked_text(11, frozenset({CERTAIN}))))
    assert found[CERTAIN]["low"] > 0.3
    for kind in (UNCERTAIN, GAP, LINE_END):
        assert found[kind]["high"] < 0.1 * found[CERTAIN]["value"]


def test_a_text_with_no_link_gives_intervals_that_hold_zero() -> None:
    """95% intervals miss now and then, so this counts over ten texts and four kinds."""
    held = [r["low"] <= 0 <= r["high"] for s in range(20, 30)
            for r in links(junctions(linked_text(s, frozenset())), 200).values()]
    assert sum(held) >= 35


def test_under_100_junctions_gives_no_number() -> None:
    j = junctions(linked_text(3, frozenset())[:20])
    draws, info = link_draws(j, [GAP], sheet_weights(len(j.sheets), 10, 1), 1)
    assert info["junctions"] < 100 and np.isnan(draws).all()


def test_matched_comparison_sees_equal_links_as_equal() -> None:
    """The same rule at both kinds, with other left glyphs before uncertain spaces and fewer of them."""
    j = junctions(linked_text(13, frozenset({CERTAIN, UNCERTAIN}), odd_uncertain=True))
    own, certain, info = matched_draws(j, UNCERTAIN, sheet_weights(len(j.sheets), 300, 5), 7)
    gap = interval(certain - own)
    assert info["matched"] > 800 and gap["low"] <= 0 <= gap["high"]
    assert interval(own)["low"] > 0.3


def test_equal_rule_check_sits_at_zero_and_a_planted_difference_lies_outside() -> None:
    j = junctions(linked_text(16, frozenset({CERTAIN})))
    weights = sheet_weights(len(j.sheets), 50, 5)
    copy = same_rule(j, np.random.default_rng(2))
    for kind in KINDS[1:]:  # the rule now holds at every kind
        assert interval(matched_draws(copy, kind, weights, 7)[0])["value"] > 0.3
    equal = equal_rule_differences(j, 3, copies=20)
    for kind in (UNCERTAIN, GAP, LINE_END):
        assert equal[kind]["low"] < 0 < equal[kind]["high"]
        own, certain, _ = matched_draws(j, kind, sheet_weights(len(j.sheets), 0, 0), 7)
        assert certain[0] - own[0] > equal[kind]["high"]


def test_equal_rule_copy_changes_readable_right_edges_only() -> None:
    """One-glyph words keep their last glyph, and an unreadable glyph stays unreadable."""
    words = ("a", "?b", "d", "ba", "b", "a?", "db", "d")  # after b comes d or a
    line = GLine("S", "p", "H/A", "H/A", "A", "1", "fit", words, (CERTAIN,) * 7, False)
    j = junctions([line] * 30)
    copy = same_rule(j, np.random.default_rng(1))
    assert (copy.last == j.last).all() and ((copy.first < 0) == (j.first < 0)).all()
    assert not (copy.first == j.first).all()
    after_b = {int(x) for x in j.first[j.right[j.last[j.left] == j.glyphs.index("b")]] if x >= 0}
    assert {int(x) for x in copy.first[copy.right[copy.last[copy.left] == j.glyphs.index("b")]] if x >= 0} <= after_b


def test_matching_uses_the_label_of_the_page_or_of_the_sheet() -> None:
    """Pages with label X have the link at gaps, pages with label Y have none at certain spaces.
    Matched by page, X is compared with X only; matched by sheet, the two are mixed."""
    strong = [replace(ln, label="X") for ln in linked_text(18, frozenset({CERTAIN, GAP}))]
    weak = [replace(ln, label="Y", page=ln.page + "v", gaps=tuple(g if g == CERTAIN else UNCERTAIN for g in ln.gaps))
            for ln in linked_text(19, frozenset())]
    j = junctions(sorted(strong + weak, key=lambda ln: (ln.sheet, ln.page)))
    weights = sheet_weights(len(j.sheets), 0, 0)
    page, sheet = (matched_draws(j, GAP, weights, 7, by=by) for by in ("page", "sheet"))
    assert abs(page[1][0] - page[0][0]) < 0.1
    assert page[1][0] - sheet[1][0] > 0.2


def test_matched_comparison_finds_a_weaker_link() -> None:
    j = junctions(linked_text(14, frozenset({CERTAIN})))
    own, certain, _ = matched_draws(j, GAP, sheet_weights(len(j.sheets), 300, 5), 7)
    assert interval(certain - own)["low"] > 0.2


def test_uncertain_spaces_that_are_cuts_inside_words_are_seen_as_such() -> None:
    """Inside a word e follows every edge glyph; at a real space no word starts with e."""
    rng, lines = np.random.default_rng(15), []
    for ln in linked_text(15, frozenset({CERTAIN})):
        words = [w[0] + "e" + w[0] + "e" + w[-1] for w in ln.words]
        cut = [g == UNCERTAIN and rng.random() < 0.5 for g in ln.gaps]
        words = [words[0]] + ["e" + w if c else w for c, w in zip(cut, words[1:], strict=True)]
        lines.append(replace(ln, words=tuple(words)))
    j = junctions(lines)
    share = inside_share(lines, j, sheet_weights(len(j.sheets), 200, 5))
    assert share[UNCERTAIN]["share_like_inside"]["value"] == pytest.approx(0.5, abs=0.05)
    assert share[CERTAIN]["share_like_inside"]["value"] < 0.05
    assert share["inside"]["share_like_inside"]["value"] > 0.95
    uncertain = share[UNCERTAIN]
    assert uncertain["pairs_nearer_inside"] == sum(w[0] == "e" for ln in lines for w in ln.words[1:])


def test_the_mixture_weight_is_not_a_count_of_pairs() -> None:
    """Two references that overlap: the weight can be one half when most pairs lean to one side."""
    rng, lines = np.random.default_rng(21), []
    for s in range(8):
        for _ in range(100):
            mixed = rng.random(4) < 0.5
            # inside a word a is followed by b (80%) or d; at a space by b (40%) or d
            inner = ["b" if rng.random() < 0.8 else "d" for _ in range(5)]
            spaced = ["b" if rng.random() < 0.4 else "d" for _ in range(4)]
            unsure = ["b" if rng.random() < (0.8 if m else 0.4) else "d" for m in mixed]
            words = ["ba" + inner[0] + "a"]
            gaps = []
            for k in range(4):
                words += [spaced[k] + "a", unsure[k] + "a"]
                gaps += [CERTAIN, UNCERTAIN]
            lines.append(GLine(f"S{s}", f"p{s}", "H/A", "H/A", "A", "1", "fit", tuple(words), tuple(gaps), False))
    j = junctions(lines)
    found = inside_share(lines, j, sheet_weights(8, 100, 5))[UNCERTAIN]
    assert found["pairs_nearer_inside"] / found["junctions"] == pytest.approx(0.6, abs=0.04)
    assert found["share_like_inside"]["value"] < 0.75

"""The string list, the tables and the made texts."""
from __future__ import annotations

from collections import Counter

import numpy as np
import pytest

from arena import runner
from arena.judge import rule
from arena.judge.keys import parse
from arena.types import Line
from routes.b import cipher, sources, tables
from routes.b.cipher import KNOWN, RANDOM, draw_tables, encipher
from routes.b.published import published_letters
from routes.b.tables import SLOTS, TABLES, grammar

LATIN = "abcdefghiklmnopqrstuxyz"
ITALIAN = "abcdefghilmnopqrstuxz"


def test_the_guard_works() -> None:
    key = parse(sources.make_control(RANDOM, "latin", "A", 0.0, 1).key, sources.load("latin"))
    with pytest.raises(AssertionError, match="decode the manuscript"):
        rule.decode(key, sources.manuscript_unit("A").solving)


def test_the_string_list_has_the_published_counts() -> None:
    g, n = grammar(), len(TABLES) * SLOTS
    assert len(g.strings) == 3 * n == 414
    assert [len(set(g.strings[k * n:(k + 1) * n])) for k in range(3)] == [137, 138, 138]
    assert {g.strings[i] for i in g.tied} == {"dar"} and len(set(g.tied)) == 2
    assert len(g.reading) == 18935 + 137 - 125 and len(g.legal) == 18848


def test_the_row_order_of_the_file_does_not_reach_the_grammar(monkeypatch: pytest.MonkeyPatch) -> None:
    before, rows = grammar(), tables.read_rows()
    for k in range(18):
        group = before.strings[k * SLOTS:(k + 1) * SLOTS]
        assert list(group) == sorted(group)
    monkeypatch.setattr(tables, "read_rows", lambda: [(p, t, "?", s) for p, t, _, s in rows[::-1]])
    assert tables.grammar.__wrapped__() == before


def test_a_row_in_the_wrong_group_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = tables.read_rows()
    assert rows[0][:2] == ("word", "alpha")
    for moved in (("word", "beta1"), ("word", "delta")):
        wrong = [(*moved, *rows[0][2:]), *rows[1:]]
        monkeypatch.setattr(tables, "read_rows", lambda wrong=wrong: wrong)
        with pytest.raises(ValueError, match="23 strings in each group"):
            tables.grammar.__wrapped__()


@pytest.mark.parametrize("family", [RANDOM, KNOWN])
@pytest.mark.parametrize(("language", "alphabet"), [("latin", LATIN), ("italian", ITALIAN)])
def test_every_legal_word_has_one_reading_and_the_judge_finds_it(family: str, language: str, alphabet: str) -> None:
    drawn = draw_tables(family, language, alphabet, np.random.default_rng(5))
    g, key = grammar(), parse(drawn.key(), sources.load(language))
    words = [w for w in sorted(g.legal) if all(drawn.letters[i] < len(alphabet) for i in g.reading[w])]
    assert len(words) == 18848 if language == "latin" and family == RANDOM else len(words) > 15000
    text = rule.decode(key, [Line("-", "-", tuple(words))]).text
    assert text == "".join(alphabet[drawn.letters[i]] for w in words for i in g.reading[w])


def test_a_random_table_is_a_permutation_in_each_group_with_the_shared_string_tied() -> None:
    a, b = grammar().tied
    firsts = set()
    for seed in range(30):
        x = draw_tables(RANDOM, "latin", LATIN, np.random.default_rng(seed)).letters
        assert all(sorted(x[g:g + SLOTS]) == list(range(SLOTS)) for g in range(0, 414, SLOTS))
        assert x[a] == x[b]
        firsts.add(x[a])
    assert len(firsts) > 10
    short = draw_tables(RANDOM, "italian", ITALIAN, np.random.default_rng(1)).letters
    assert all(Counter(short[g:g + SLOTS])[21] == 2 for g in range(0, 414, SLOTS)) and short[a] == short[b]


def test_the_published_letters() -> None:
    g, x = grammar(), published_letters(LATIN)
    assert all(LATIN[x[i]] == "e" for i in g.tied)
    assert LATIN[x[g.strings.index("Cey")]] == "c" and LATIN[x[g.strings.index("qokey")]] == "k"
    assert (published_letters(ITALIAN) == 21).sum() == 2 * 18
    with pytest.raises(ValueError):
        published_letters("abcdefghiklmnopqrstuvxyz")


def test_a_pair_without_a_legal_word_becomes_two_single_letters(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cipher, "MAX_DEALS", 0)
    drawn = draw_tables(RANDOM, "latin", LATIN, np.random.default_rng(1))
    written, plain = encipher(drawn, "abcdefghiklmnopqrstuxyz", [5, 6], np.random.default_rng(1))
    assert plain == ["abcde", "fghikl"]
    assert all(len(grammar().reading[w]) == 1 for x in written for w in x)


def test_shares_of_singles_and_of_the_sub_tables() -> None:
    drawn = draw_tables(RANDOM, "latin", LATIN, np.random.default_rng(1))
    text = "".join(np.random.default_rng(2).choice(list(LATIN), 60000))
    written, _ = encipher(drawn, text, [10] * 3000, np.random.default_rng(3))
    ids = [grammar().reading[w] for x in written for w in x]
    singles = [i[0] for i in ids if len(i) == 1]
    assert abs(len(singles) / len(ids) - 17 / 36) < 0.015
    assert abs(sum(i < SLOTS for i in singles) / len(singles) - 28 / 78) < 0.02


@pytest.mark.parametrize("family", [RANDOM, KNOWN])
@pytest.mark.parametrize("language", ["latin", "italian"])
def test_the_true_key_gives_the_plaintext_of_a_control(family: str, language: str) -> None:
    for layout in "AB":
        c = sources.make_control(family, language, layout, 0.0, 1)
        key = parse(c.key, sources.load(language))
        assert rule.decode(key, c.unit.solving).text == "".join(c.plain_solving)
        assert rule.decode(key, c.unit.judged).text == "".join(c.plain_judged)
        assert len("".join(c.plain_judged)) >= 1000


def test_a_control_has_the_layout_and_follows_its_seed() -> None:
    c, unit = sources.make_control(RANDOM, "latin", "A", 0.0, 1), sources.manuscript_unit("A")
    assert [(x.page, len(x.words)) for x in c.unit.solving] == [(x.page, len(x.words)) for x in unit.solving]
    assert c == sources.make_control(RANDOM, "latin", "A", 0.0, 1)
    assert c.key != sources.make_control(RANDOM, "latin", "A", 0.0, 2).key
    assert all(w in grammar().legal for x in c.unit.solving for w in x.words)


def test_copying_error_changes_its_share_of_the_words() -> None:
    c = sources.make_control(RANDOM, "latin", "A", 0.05, 1)
    words = [w for x in c.unit.solving + c.unit.judged for w in x.words]
    assert 0.01 < sum(w not in grammar().legal for w in words) / len(words) <= 0.051


def test_only_the_twin_is_made_here() -> None:
    twin = sources.make_negative("twin", RANDOM, "latin", "A", 0.0, 1)
    assert all(w in grammar().legal for x in twin.unit.judged for w in x.words)
    assert sources.make_negative("markov", RANDOM, "latin", "A", 0.0, 1) == \
        runner.make_negative("markov", RANDOM, "latin", "A", 0.0, 1)
    with pytest.raises(ValueError):
        sources.make_negative("twin", "simple", "latin", "A", 0.0, 1)
    with pytest.raises(ValueError):
        sources.make_control("simple", "latin", "A", 0.0, 1)

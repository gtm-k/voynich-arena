"""The models tell the languages of the control works apart, on the same stretches of source words."""
from __future__ import annotations

from arena.lang import check
from arena.lang.check import Score

# A fact about these texts: some manuscripts of the abbreviated group use few abbreviations.
LEAST = {"latin_abbr": 0.75}


def test_rank_separates_the_languages_and_shuffled_letters_fail() -> None:
    found = check.scores()
    for text, counts in check.first_ranked(found).items():
        assert counts[text] >= LEAST.get(text, 0.95) * check.PASSAGES, (text, counts)
        assert all(s.kept >= check.LETTERS for s in found[text][text])
        assert all(s.gap is not None and s.gap > 0 for s in found[text][text])
        assert all(s.gap is not None and s.gap < 0 for s in found[text]["shuffled"])


def test_stretches_are_whole_words_of_the_source_also_for_a_short_text() -> None:
    words = tuple("abcdefg"[: 1 + i % 7] for i in range(5000))
    text = " ".join(words)
    for s in check.stretches(words):
        assert f" {s} " in f" {text} " and check.LETTERS <= len(s.replace(" ", "")) < check.LETTERS + 7
    assert check.stretches(words[:50]) == [" ".join(words[:50])] * check.PASSAGES


def test_a_text_with_too_few_letters_is_not_ranked() -> None:
    """Text of another script keeps no letter at all."""
    many, none = [Score(4000, -1.0)] * check.PASSAGES, [Score(0, None)] * check.PASSAGES
    assert check.first_ranked({"a": {"a": many, "b": none}, "b": {"a": none, "b": none}}) == \
        {"a": {"a": check.PASSAGES, "b": 0}, "b": {"a": 0, "b": 0}}
    assert check.cell(none) == "none 0/0 0"

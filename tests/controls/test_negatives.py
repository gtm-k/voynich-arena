"""SPEC section 5: the four negative families."""
from __future__ import annotations

from collections import Counter

import pytest

from arena.controls import FAMILIES, NEGATIVES, make_negative, negatives
from arena.controls.ciphers import avoid_spellings, draw_cipher
from arena.controls.draw import stream
from arena.core.units import manuscript_unit
from arena.lang import control_words, language, names
from arena.types import Line, TextUnit

LAYOUTS = ("A", "B")


def words(lines):  # type: ignore[no-untyped-def]
    return [w for x in lines for w in x.words]


@pytest.mark.parametrize("family", NEGATIVES)
@pytest.mark.parametrize("layout", LAYOUTS)
def test_layout_and_repeatability(family: str, layout: str) -> None:
    n = make_negative(family, "simple", "latin", layout, 0.0, 1)
    real = manuscript_unit(layout)
    assert [(x.sheet, x.page, len(x.words)) for x in n.unit.solving + n.unit.judged] == \
           [(x.sheet, x.page, len(x.words)) for x in real.solving + real.judged]
    assert len(n.unit.solving) == len(real.solving)
    assert all(w and " " not in w for w in words(n.unit.solving + n.unit.judged))
    assert make_negative(family, "simple", "latin", layout, 0.0, 1) == n
    assert make_negative(family, "simple", "latin", layout, 0.0, 2) != n


@pytest.mark.parametrize("name", names())
@pytest.mark.parametrize("cell_family", FAMILIES)
@pytest.mark.parametrize("layout", LAYOUTS)
def test_true_key_gives_back_both_parts_of_a_twin(cell_family, name, layout, decoder) -> None:  # type: ignore
    """Mixed letters make words that no control work holds; a code must not spell one of them either."""
    parts = []
    real = negatives._twin

    def spy(*a):  # type: ignore[no-untyped-def]
        parts.append(real(*a))
        return parts[-1]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(negatives, "_twin", spy)
        unit = make_negative("twin", cell_family, name, layout, 0.0, 1).unit
    _, plain, cipher = parts[0]
    assert decoder(cipher.key(), unit.solving + unit.judged, language(name).words) == plain
    assert "".join(plain) not in "".join(control_words(name))


def test_mixed_text_really_makes_the_collision_that_is_avoided() -> None:
    """Without the repair some code of these keys spells a mixed word, so the test above is not empty."""
    rng = stream("collision")
    info = language("latin")
    words = negatives.mixed_plaintext("latin", 8000, rng)
    changed = 0
    for _ in range(5):
        cipher = draw_cipher("nomenclator", info, rng)
        safe = avoid_spellings(cipher, words, rng)
        changed += safe.codes != cipher.codes
        assert len(set(safe.codes.values())) == 100
        assert not {cipher.write(w, rng) for w in words if w not in info.words} & set(safe.codes.values())
    assert changed


def test_twin_mixes_letters_and_keeps_word_lengths(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []
    real = negatives.encipher

    def spy(cipher, text, unit, rng):  # type: ignore[no-untyped-def]
        seen.append(list(text))
        return real(cipher, text, unit, rng)
    drawn = []
    real_text = negatives.plaintext

    def spy_text(*a):  # type: ignore[no-untyped-def]
        drawn.append(real_text(*a))
        return drawn[-1]
    monkeypatch.setattr(negatives, "encipher", spy)
    monkeypatch.setattr(negatives, "plaintext", spy_text)
    make_negative("twin", "simple", "latin", "A", 0.0, 1)
    mixed, plain = seen[0], drawn[0]
    assert [len(w) for w in mixed] == [len(w) for w in plain]
    assert Counter("".join(mixed)) == Counter("".join(plain)) and "".join(mixed) != "".join(plain)


@pytest.mark.parametrize("family", ["markov", "copying"])
def test_fitted_on_the_solving_part_only(family: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Another judged part of the same shape changes nothing."""
    real = manuscript_unit("A")
    other = TextUnit("A", real.solving, tuple(Line(x.sheet, x.page, ("Z",) * len(x.words)) for x in real.judged))
    expected = make_negative(family, "simple", "latin", "A", 0.0, 1)
    for f in (negatives._chain, negatives._habit):
        f.cache_clear()
    monkeypatch.setattr(negatives, "manuscript_unit", lambda _: other)
    try:
        assert make_negative(family, "simple", "latin", "A", 0.0, 1) == expected
    finally:
        for f in (negatives._chain, negatives._habit):
            f.cache_clear()


def test_markov_chain_has_order_three_with_spaces_and_a_reset() -> None:
    real = manuscript_unit("B")
    seen = {("^^^" + " ".join(x.words) + " ")[i:i + 4] for x in real.solving
            for i in range(len(" ".join(x.words)) + 1)}
    made = [("^^^" + " ".join(x.words) + " ")[i:i + 4] for x in
            make_negative("markov", "simple", "latin", "B", 0.0, 1).unit.solving
            for i in range(len(" ".join(x.words)) + 1)]
    assert sum(g in seen for g in made) / len(made) > 0.95     # the rest comes after a context that ends a line


def test_one_change() -> None:
    f = negatives.one_change
    assert f("dain", "dair") == ("n", "r") and f("dain", "dan") == ("i", "") and f("dan", "dain") == ("", "i")
    assert f("dain", "dain") is None and f("dain", "dora") is None and f("ab", "ba") is None


@pytest.mark.parametrize("layout", LAYOUTS)
def test_copied_words_have_a_source_above(layout: str) -> None:
    """At least the fitted share of words has a source in the 20 lines above, unchanged or with one change."""
    lines = make_negative("copying", "simple", "latin", layout, 0.0, 1).unit.solving
    exact = near = total = 0
    for i in range(20, len(lines)):
        above = {w for x in lines[i - 20:i] for w in x.words}
        for w in lines[i].words:
            total += 1
            exact += w in above
            near += w in above or any(negatives.one_change(a, w) for a in above)
    share = negatives._habit(layout).shares
    assert exact / total > share[0] - 0.03 and near / total > sum(share) - 0.03


@pytest.mark.parametrize("layout", LAYOUTS)
def test_no_word_takes_over_a_copied_text(layout: str) -> None:
    made = words(make_negative("copying", "simple", "latin", layout, 0.0, 2).unit.judged)
    assert Counter(made).most_common(1)[0][1] < 0.1 * len(made)


@pytest.mark.parametrize("family", ["markov", "copying"])
@pytest.mark.parametrize("layout", LAYOUTS)
def test_word_lengths_stay_near_the_fitted_text(family: str, layout: str) -> None:
    """Copies of copies must not grow or shrink without end."""
    made = words(make_negative(family, "simple", "latin", layout, 0.0, 3).unit.judged)
    real = words(manuscript_unit(layout).solving)
    assert sum(map(len, made)) / len(made) == pytest.approx(sum(map(len, real)) / len(real), abs=0.6)


def test_scrambled_reorders_each_word_type_in_one_way() -> None:
    real, made = manuscript_unit("A"), make_negative("scrambled", "simple", "latin", "A", 0.0, 1).unit
    table: dict[str, str] = {}
    for a, b in zip(words(real.solving + real.judged), words(made.solving + made.judged), strict=True):
        assert table.setdefault(a, b) == b and sorted(a) == sorted(b)
    assert sum(a != b for a, b in table.items()) > len(table) / 2


def test_unknown_family() -> None:
    with pytest.raises(ValueError, match="no such negative family"):
        make_negative("noise", "simple", "latin", "A", 0.0, 1)

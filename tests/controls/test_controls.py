"""Phase 2, cipher families: unique reading, layout, copying error, and the limits of each family."""
from __future__ import annotations

import ast
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

import arena.controls
from arena.controls import FAMILIES, draw, make_control
from arena.controls.ciphers import draw_cipher
from arena.controls.draw import GLYPHS, edit_glyph
from arena.core.units import manuscript_unit
from arena.lang import Language, control_words, language, names
from arena.types import Control, KeyJson

LAYOUTS = ("A", "B")


def shape(unit):  # type: ignore[no-untyped-def]
    return [(x.sheet, x.page, len(x.words)) for x in unit.solving], [(x.sheet, x.page, len(x.words))
                                                                     for x in unit.judged]


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_true_key_gives_back_the_plaintext(family, layout, seed, decoder) -> None:  # type: ignore[no-untyped-def]
    c = make_control(family, "latin", layout, 0.0, seed)
    words = language("latin").words
    assert decoder(c.key, c.unit.solving, words) == list(c.plain_solving)
    assert decoder(c.key, c.unit.judged, words) == list(c.plain_judged)
    assert shape(c.unit) == shape(manuscript_unit(layout))
    assert sum(map(len, c.plain_judged)) >= 1000
    assert "".join(c.plain_solving + c.plain_judged) in "".join(control_words("latin"))


@pytest.mark.parametrize("name", names())
@pytest.mark.parametrize("family", FAMILIES)
def test_every_language_can_be_enciphered(name, family, decoder) -> None:  # type: ignore[no-untyped-def]
    c = make_control(family, name, "A", 0.0, 4)
    assert decoder(c.key, c.unit.judged, language(name).words) == list(c.plain_judged)


@pytest.mark.parametrize("name", names())
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("layout", LAYOUTS)
def test_1500_judged_words_give_1000_letters(name: str, family: str, layout: str) -> None:
    c = make_control(family, name, layout, 0.0, 1)
    words = letters = 0
    for line, plain in zip(c.unit.judged, c.plain_judged, strict=True):
        if words + len(line.words) > 1500:
            break
        words, letters = words + len(line.words), letters + len(plain)
    assert words > 1450 and letters >= 1000


def spellings(key: KeyJson, text: str) -> list[str]:
    """Every way to read the whole text with units, as letters. A list longer than 2 is cut to 2."""
    units = [(u["glyphs"], u["out"]) for u in key["units"]]
    ways: list[list[str]] = [[""]] + [[] for _ in text]
    for i in range(1, len(text) + 1):
        for glyphs, out in units:
            if text.endswith(glyphs, 0, i) and len(glyphs) <= i:
                ways[i] += [w + out for w in ways[i - len(glyphs)]]
        ways[i] = ways[i][:2]
    return ways[-1]


def without_one_reading(key: KeyJson, texts: set[str], known: set[str]) -> list[str]:
    """Texts that do not have exactly one reading. A code comes before units, so a code word also has a second reading
    when its glyphs spell a word of the control works."""
    codes = {c["word"] for c in key.get("codes", [])}
    return sorted(t for t in texts if len([w for w in spellings(key, t) if t not in codes or w in known])
                  + (t in codes) != 1)


def segments(c: Control) -> set[str]:
    """What is read alone: a line in free mode, a written word in hard mode."""
    lines = c.unit.solving + c.unit.judged
    return {"".join(x.words) for x in lines} if c.key["space_mode"] == "free" else {w for x in lines for w in x.words}


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("layout", LAYOUTS)
def test_every_written_text_has_exactly_one_reading(family: str, layout: str) -> None:
    c = make_control(family, "latin", layout, 0.0, 1)
    assert without_one_reading(c.key, segments(c), set(control_words("latin"))) == []


@pytest.mark.parametrize("family", ["verbose_hard", "verbose_free"])
def test_a_planted_key_that_is_not_prefix_free_fails(family: str) -> None:
    """One more unit, made of the first two units of a written text, gives that text a second reading."""
    c = make_control(family, "latin", "A", 0.0, 1)
    strings = {u["glyphs"] for u in c.key["units"]}
    text = max(segments(c), key=len)
    first = next(text[:n] for n in (1, 2, 3) if text[:n] in strings)
    rest = text[len(first):]
    second = next(rest[:n] for n in (1, 2, 3) if rest[:n] in strings)
    planted = {**c.key, "units": [*c.key["units"], {"glyphs": first + second, "out": "a", "cost": 1.0, "pos": "any"}]}
    assert text in without_one_reading(planted, segments(c), set(control_words("latin")))


def test_a_planted_code_that_spells_a_word_fails() -> None:
    c = make_control("nomenclator", "latin", "A", 0.0, 1)
    codes = {x["word"] for x in c.key["codes"]}
    spelled = sorted(segments(c) - codes)[0]
    planted = {**c.key, "codes": [*c.key["codes"][1:], {"word": spelled, "entry": c.key["codes"][0]["entry"]}]}
    assert spelled in without_one_reading(planted, segments(c), set(control_words("latin")))


@pytest.mark.parametrize("name", names())
@pytest.mark.parametrize("family", FAMILIES)
def test_key_follows_the_format_and_the_family(name: str, family: str) -> None:
    key = make_control(family, name, "B", 0.0, 1).key
    info, units = language(name), key["units"]
    assert key["schema_version"] == 2 and key["language"] == name
    assert key["space_mode"] == ("free" if family == "verbose_free" else "hard")
    strings = [u["glyphs"] for u in units]
    assert len(set(strings)) == len(strings) <= 450
    assert {u["out"] for u in units} == set(info.alphabet) and {u["pos"] for u in units} == {"any"}
    assert all(set(s) <= set(GLYPHS) for s in strings)
    signs = Counter(u["out"] for u in units)
    if family in ("simple", "nomenclator"):
        assert set(signs.values()) == {1} and {len(s) for s in strings} == {1}
    elif family == "homophonic":
        assert len(strings) <= 60 and {len(s) for s in strings} == {1}
        ranked = sorted(info.alphabet, key=lambda c: -info.letter_counts[info.alphabet.index(c)])
        assert all(2 <= signs[c] <= 4 for c in ranked[:13]) and all(signs[c] == 1 for c in ranked[13:])
    else:
        assert set(signs.values()) <= {1, 2, 3} and {len(s) for s in strings} <= {1, 2, 3}
        assert not any(a != b and b.startswith(a) for a in strings for b in strings)
    if family == "nomenclator":
        assert sorted(c["entry"] for c in key["codes"]) == list(range(100))
        assert len({c["word"] for c in key["codes"]}) == 100
    else:
        assert "codes" not in key


@pytest.mark.parametrize("name", names())
def test_a_coded_word_of_five_or_more_letters_is_read(name, decoder) -> None:  # type: ignore[no-untyped-def]
    info = language(name)
    for seed in range(1, 9):        # abbreviated Latin has one such word, and not every text holds it
        c = make_control("nomenclator", name, "A", 0.0, seed)
        long_codes = {x["word"] for x in c.key["codes"] if len(info.words[x["entry"]]) >= 5}
        used = [i for i, x in enumerate(c.unit.solving) if long_codes & set(x.words)]
        if used:
            break
    assert used
    got = decoder(c.key, c.unit.solving, info.words)
    assert all(got[i] == c.plain_solving[i] for i in used)


@pytest.mark.parametrize("family", ["simple", "homophonic", "verbose_hard", "nomenclator"])
def test_written_words_are_plaintext_words(family, decoder) -> None:  # type: ignore[no-untyped-def]
    c = make_control(family, "latin", "A", 0.0, 1)
    lines = c.unit.solving[:50]
    single = [type(x)(x.sheet, x.page, (w,)) for x in lines for w in x.words]
    plain = decoder(c.key, single, language("latin").words)
    assert set(plain) <= set(control_words("latin"))


@pytest.mark.parametrize("layout", LAYOUTS)
def test_free_spaces_have_the_word_lengths_of_the_manuscript(layout: str) -> None:
    made = [len(w) for x in make_control("verbose_free", "latin", layout, 0.0, 1).unit.solving for w in x.words]
    real = [len(w) for x in manuscript_unit(layout).solving for w in x.words]
    assert np.mean(made) == pytest.approx(np.mean(real), abs=0.25)
    assert np.std(made) == pytest.approx(np.std(real), abs=0.25)


@pytest.mark.parametrize("family", FAMILIES)
def test_copying_error_edits_the_given_share_of_words(family: str, monkeypatch: pytest.MonkeyPatch) -> None:
    import arena.controls.make as make
    kept = []
    real = make.copying_error

    def spy(lines, share, glyphs, rng):  # type: ignore[no-untyped-def]
        out = real(lines, share, glyphs, rng)
        kept.append((lines, out))
        return out
    monkeypatch.setattr(make, "copying_error", spy)
    make_control(family, "latin", "A", 0.05, 1)
    before, after = ([w for x in part for w in x] for part in kept[0])
    assert sum(a != b for a, b in zip(before, after, strict=True)) == round(0.05 * len(before))
    assert all(abs(len(a) - len(b)) <= 1 for a, b in zip(before, after, strict=True))


def test_an_edit_always_changes_a_word_and_never_empties_it() -> None:
    rng = np.random.default_rng(1)
    for word in ("a", "ab", "aab") * 300:
        new = edit_glyph(word, "abc", rng)
        assert new and new != word and abs(len(new) - len(word)) <= 1


def test_same_arguments_same_control_and_each_argument_counts() -> None:
    base = make_control("simple", "latin", "A", 0.05, 1)
    assert make_control("simple", "latin", "A", 0.05, 1) == base
    assert make_control("simple", "latin", "A", 0.05, 2).plain_solving != base.plain_solving
    assert make_control("simple", "latin", "A", 0.0, 1).plain_solving != base.plain_solving
    assert make_control("simple", "italian", "A", 0.05, 1).key != base.key


def test_an_alphabet_that_needs_more_than_60_signs_is_refused() -> None:
    letters = "".join(chr(0x3B1 + i) for i in range(34))
    info = Language("wide", letters[:33], (), tuple(range(33)))
    assert len(draw_cipher("homophonic", info, np.random.default_rng(1)).glyphs) == 60
    with pytest.raises(ValueError, match="34 letters needs 61 signs, and the limit is 60"):
        draw_cipher("homophonic", Language("wide", letters, (), tuple(range(34))), np.random.default_rng(1))


def test_control_works_that_are_too_short_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(draw, "control_words", lambda _: ("a",) * 50)
    assert len(draw.plaintext("toy", 50, np.random.default_rng(1))) == 50
    with pytest.raises(ValueError, match="have 50 words, and a text of 51 is needed"):
        draw.plaintext("toy", 51, np.random.default_rng(1))


def test_unknown_family() -> None:
    with pytest.raises(ValueError, match="no such cipher family"):
        make_control("caesar", "latin", "A", 0.0, 1)


@pytest.mark.parametrize("family", FAMILIES)
def test_one_control_takes_less_than_two_seconds(family: str) -> None:
    start = time.perf_counter()
    make_control(family, "latin", "B", 0.05, 5)
    assert time.perf_counter() - start < 2


def test_controls_never_name_the_scoring_model() -> None:
    """The fixture no_scores checks that nothing is loaded or scored; this finds a direct import before it is used."""
    for path in Path(arena.controls.__file__).parent.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert node.module != "arena.lang.model", path.name
                assert node.module != "arena.lang" or "load" not in {a.name for a in node.names}, path.name

"""SPEC section 3: the 5-gram model, "?", T, and the frozen files."""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter

import numpy as np
import pytest

from arena.core.files import sha256
from arena.lang import FOLDER, control_words, language, load, names
from arena.lang.build import BuildError, build, check_works, limits
from arena.lang.model import UNKNOWN, LetterModel, indices, ngram_counts

TEXT = "abacabadabacabaabcdabcaabbccddabacabad" * 3


LANGUAGES = ["german", "italian", "latin", "latin_abbr"]


def test_the_phase_2_languages_are_there() -> None:
    """Later phases may add more."""
    assert set(LANGUAGES) <= set(names())


def small() -> LetterModel:
    codes, counts = ngram_counts([indices(TEXT, "abcd")], 4)
    return LetterModel("small", "abcd", [], {1000: -2.0, 4000: -1.5}, codes, counts)


def slow_probability(context: str, letter: str) -> float:
    """Witten-Bell from its definition. Counts come from the 5-grams, as in the model."""
    grams = Counter(TEXT[i:i + 5] for i in range(len(TEXT) - 4))
    k = len(context)
    after = Counter()
    for g, n in grams.items():
        if g[4 - k:4] == context:
            after[g[4]] += n
    shorter = 1 / 4 if k == 0 else slow_probability(context[1:], letter)
    if not after:
        return shorter
    return (after[letter] + len(after) * shorter) / (sum(after.values()) + len(after))


def slow_log2prob(text: str) -> float:
    total, context = 0.0, ""
    for c in text:
        if c == "?":
            total, context = total + math.log2(1 / 10000), ""
        else:
            total, context = total + math.log2(slow_probability(context, c)), (context + c)[-4:]
    return total


@pytest.mark.parametrize("text", ["", "a", "abacabad", "dddddddd", "ab?cabad", "?", "??ab", "abaca?b?dabac"])
def test_log2prob_follows_the_definition(text: str) -> None:
    assert small().log2prob(text) == pytest.approx(slow_log2prob(text), abs=1e-4)


def test_table_walk_equals_log2prob() -> None:
    m = small()
    t, a, text = m.table(), 5, "abaca?bdab"
    assert t.shape == (a ** 4, a) and t.dtype == np.float32
    context, total = [a - 1] * 4, 0.0
    for c in text:
        i = a - 1 if c == "?" else m.alphabet.index(c)
        total += float(t[int(np.dot(context, [a ** 3, a ** 2, a, 1])), i])
        context = [*context[1:], i]
    assert total == pytest.approx(m.log2prob(text), abs=1e-4)
    assert np.allclose(np.exp2(t[:, :-1]).sum(axis=1), 1, atol=1e-4)
    assert np.allclose(t[:, -1], UNKNOWN)


def test_threshold_is_the_nearest_length_not_above() -> None:
    m = small()
    assert [m.threshold(n) for n in (999, 1000, 3999, 4000, 90000)] == [None, -2.0, -2.0, -1.5, -1.5]


def test_a_sign_outside_the_alphabet_is_an_error() -> None:
    with pytest.raises(ValueError, match="not a letter"):
        small().log2prob("abX")


def test_a_work_in_two_roles_is_refused() -> None:
    with pytest.raises(BuildError, match="two roles"):
        check_works({"model": [{"work": "a"}], "calibration": [{"work": "b"}], "controls": [{"work": "a"}]})


@pytest.mark.parametrize("mark", ["path", "sha256"])
def test_the_same_file_under_two_names_is_refused(mark: str) -> None:
    works = {r: [{"work": r, "path": f"p/{r}", "sha256": r}] for r in ("model", "calibration", "controls")}
    check_works(works)
    works["controls"][0][mark] = works["model"][0][mark]
    with pytest.raises(BuildError, match=f"{mark} .* is in two roles"):
        check_works(works)


@pytest.mark.parametrize("name", ["german", "latin_abbr"])
def test_the_groups_share_no_text(name: str) -> None:
    """These two languages come from one corpus each; ids.json lists the texts of each role."""
    ids = json.loads((FOLDER / name / "ids.json").read_text(encoding="utf-8"))
    roles = [ids[role] for role in ("model", "calibration", "controls")]
    assert all(roles) and all(len(set(x)) == len(x) for x in roles)
    assert len(set().union(*roles)) == sum(map(len, roles))


def test_threshold_agrees_with_an_independent_loop() -> None:
    """T from its definition: own probabilities, one letter at a time, and an own 5th percentile. Only the random
    draws are the same calls in the same order as in the build."""
    m = small()
    frequency = np.array([TEXT.count(c) for c in "abcd"]) / len(TEXT)
    source = np.random.default_rng(3)
    works = ["".join(source.choice(list("abcd"), size, p=[0.4, 0.3, 0.2, 0.1])) for size in (8000, 9000, 20000)]
    known: dict[tuple[str, str], float] = {}

    def cost(context: str, letter: str) -> float:
        if (context, letter) not in known:
            known[context, letter] = math.log2(slow_probability(context, letter))
        return known[context, letter]

    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(b"voynich-lang-v1:small").digest()[:8], "big"))
    expected = {}
    for n in (1000, 2000, 4000, 8000):
        scores = []
        for _ in range(200):
            work = works[int(rng.integers(3))]
            start = int(rng.integers(len(work) - n + 1))
            passage = list(work[start:start + n])
            places = [int(i) for i in rng.choice(n, n // 5, replace=False)]
            for i, c in zip(places, rng.choice(list("abcd"), n // 5, p=frequency), strict=True):
                passage[i] = str(c)
            text = "".join(passage)
            scores.append(sum(cost(text[max(0, i - 4):i], text[i]) for i in range(n)) / n)
        scores.sort()
        expected[n] = scores[9] + 0.95 * (scores[10] - scores[9])      # place 0.05 * 199 = 9.95
    assert limits(m, works, frequency) == pytest.approx(expected, abs=2e-5)


@pytest.mark.parametrize("name", LANGUAGES)
@pytest.mark.parametrize("length", [1000, 2000])
def test_shuffled_text_falls_below_the_threshold(name: str, length: int) -> None:
    model, words, rng = load(name), control_words(name), np.random.default_rng(5)
    limit = model.threshold(length)
    assert limit is not None
    for start in rng.integers(len(words) - length, size=40):
        text = list("".join(words[start:start + length])[:length])
        assert model.log2prob("".join(rng.permutation(text))) / length < limit


def test_build_gives_the_same_bytes_twice(tmp_path) -> None:  # type: ignore[no-untyped-def]
    rng = np.random.default_rng(1)
    works = {}
    for role in ("model", "calibration", "controls"):
        p = tmp_path / "raw" / role / "clean.txt"
        p.parent.mkdir(parents=True)
        p.write_text(" ".join("".join(rng.choice(list("abcd"), 5)) for _ in range(3000)), encoding="utf-8")
        works[role] = [{"path": role, "work": role, "sha256": sha256(p)}]
    folder = tmp_path / "toy"
    folder.mkdir()
    config = {"name": "toy", "alphabet": "abcd", "marks": [], "letters": [], "works": works}
    (folder / "config.json").write_text(json.dumps(config), encoding="utf-8")
    first = build(folder, tmp_path / "raw")
    assert build(folder, tmp_path / "raw") == first
    (tmp_path / "raw" / "model" / "clean.txt").write_text("changed", encoding="utf-8")
    with pytest.raises(BuildError, match="changed"):
        build(folder, tmp_path / "raw")


def test_a_build_that_fails_leaves_the_old_files(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """A calibration work of 5,000 letters gives no T for 8,000 letters: the last step before the files fails."""
    works = {}
    for role, letters in (("model", "abcab" * 2000), ("calibration", "abcba" * 1000), ("controls", "abccc" * 2000)):
        p = tmp_path / "raw" / role / "clean.txt"
        p.parent.mkdir(parents=True)
        p.write_text(letters, encoding="utf-8")
        works[role] = [{"path": role, "work": role, "sha256": sha256(p)}]
    folder = tmp_path / "toy"
    folder.mkdir()
    config = {"name": "toy", "alphabet": "abc", "marks": [], "letters": [], "works": works}
    (folder / "config.json").write_text(json.dumps(config), encoding="utf-8")
    for f in ("model.npz", "controls.npz", "frozen.json"):
        (folder / f).write_text("old", encoding="utf-8")
    with pytest.raises(BuildError, match="no calibration work has 8000 letters"):
        build(folder, tmp_path / "raw")
    assert {f.name: f.read_text(encoding="utf-8") for f in folder.iterdir() if f.name != "config.json"} == \
        {"model.npz": "old", "controls.npz": "old", "frozen.json": "old"}


@pytest.mark.parametrize("name", names())
def test_frozen_files(name: str) -> None:
    folder = FOLDER / name
    frozen = json.loads((folder / "frozen.json").read_text(encoding="utf-8"))
    assert {f: sha256(folder / f) for f in frozen["sha256"]} == frozen["sha256"]
    assert (folder / "model.npz").stat().st_size < 15_000_000
    info, model = language(name), load(name)
    assert len(set(info.words)) == 100 and all(set(w) <= set(info.alphabet) for w in info.words)
    assert any(len(w) >= 5 for w in info.words)        # a coded word of five or more letters must exist
    assert model.threshold(999) is None
    assert all(model.threshold(n) < 0 for n in (1000, 2000, 4000, 8000))    # type: ignore[operator]
    assert len(control_words(name)) >= 8000            # one control must fit; several may overlap (SPEC section 4)


@pytest.mark.parametrize("name", names())
def test_the_model_knows_its_language(name: str) -> None:
    """Control text stays above T; the same letters in random order fall below it."""
    model, words = load(name), control_words(name)
    start = min(50_000, max(0, len(words) - 10_000))       # a short corpus is read from its first word
    text = "".join(words[start:start + 10_000])[:8000]
    assert len(text) == 8000
    mixed = "".join(np.random.default_rng(1).permutation(list(text)))
    limit = model.threshold(8000)
    assert limit is not None
    assert model.log2prob(text) / 8000 > limit > model.log2prob(mixed) / 8000

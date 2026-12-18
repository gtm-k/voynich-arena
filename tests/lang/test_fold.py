"""SPEC section 3, "Letters", on the committed folding rules."""
from __future__ import annotations

import json
import unicodedata

import pytest

from arena.lang import FOLDER, names
from arena.lang.fold import Folding


def folding(name: str) -> Folding:
    return Folding.from_config(json.loads((FOLDER / name / "config.json").read_text(encoding="utf-8")))


@pytest.mark.parametrize(("name", "text", "words"), [
    ("latin", "Judæam, aequalis cœlum; Israël XII. 4 λόγος Vvæ",
     ["iudeam", "equalis", "celum", "isrel", "xii", "uue"]),     # ae = e is applied everywhere, as SPEC says
    ("italian", "perché l’Anima, Jacopo è più vivo", ["perche", "l", "anima", "iacopo", "e", "piu", "uiuo"]),
    ("german", "vn̄ pflagē d͛ h͛ zuͦ erdᵉ chvn⸗det ſín", ["und", "pflagen", "der", "her", "zu", "erde", "chundet", "sin"]),
    ("latin_abbr", "ꝑ ꝓ ⁊ ẽ noĩaui nullꝰ magist̾io łra hᵒ qͥ", ["ꝑ", "ꝓ", "ɛ", "eɴ", "noiɴaui", "nullʊ", "magistɚio",
                                                        "lra", "ho", "qi"]),
    ("latin_abbr", "aeris poena æquus", ["eris", "pena", "equus"]),
])
def test_folding(name: str, text: str, words: list[str]) -> None:
    assert folding(name).words(text) == words


def test_a_script_without_upper_and_lower_case_can_be_folded() -> None:
    hebrew = Folding("אבגדהוזחטיכלמנסעפצקרשת", (), (("ך", "כ"), ("ם", "מ"), ("ן", "נ"), ("ף", "פ"), ("ץ", "צ")))
    assert hebrew.words("בְּרֵאשִׁית בָּרָא, שלום abc") == ["בראשית", "ברא", "שלומ"]


@pytest.mark.parametrize("name", names())
def test_alphabet_can_be_used_in_a_key(name: str) -> None:
    """Letters that lower case does not change (a script without cases passes), no "?", at most 40, and no sign that a
    text tool would take apart."""
    a = folding(name).alphabet
    assert len(set(a)) == len(a) <= 40
    assert all(c.isalpha() and c == c.lower() for c in a)
    assert unicodedata.normalize("NFKD", a) == a

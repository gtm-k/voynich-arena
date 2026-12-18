"""Fixed digests: a change of the code or of numpy that alters a control, a negative or a key shows here."""
from __future__ import annotations

import hashlib
import json

import pytest

from arena.controls import FAMILIES, NEGATIVES, make_control, make_negative
from arena.types import TextUnit

CONTROLS = {
    "simple": "28ecb2d15d77fc2e",
    "homophonic": "730da1ba6eacc369",
    "verbose_hard": "f7a3ee58c4e4d53f",
    "verbose_free": "be059545f0dbdfd6",
    "nomenclator": "1a31f5a31762edc2",
}
NEGATIVE = {
    "twin": "62865dfb18c05dd4",
    "markov": "699392c165548bac",
    "copying": "755b8abdb0df8499",
    "scrambled": "d1071ab7183b2ef1",
}


def digest(unit: TextUnit, *more: object) -> str:
    lines = [[[x.sheet, x.page, *x.words] for x in part] for part in (unit.solving, unit.judged)]
    return hashlib.sha256(json.dumps([unit.layout, lines, *more], sort_keys=True).encode()).hexdigest()[:16]


def control_digest(family: str) -> str:
    c = make_control(family, "latin", "A", 0.05, 1)
    return digest(c.unit, c.key, c.plain_solving, c.plain_judged)


def negative_digest(family: str, cell_family: str = "simple") -> str:
    return digest(make_negative(family, cell_family, "latin", "A", 0.05, 1).unit)


@pytest.mark.parametrize("family", FAMILIES)
def test_control(family: str) -> None:
    assert control_digest(family) == CONTROLS[family]


@pytest.mark.parametrize("family", NEGATIVES)
def test_negative(family: str) -> None:
    assert negative_digest(family) == NEGATIVE[family]


def test_nomenclator_twin() -> None:
    """Its codes also avoid the spellings of the mixed words."""
    assert negative_digest("twin", "nomenclator") == "de1e084d970ace76"

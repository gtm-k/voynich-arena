"""Check a key against section 2 of the scoring contract.

A key that breaks a rule is invalid. That is a result of its own and never "D false".
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from arena.types import LangModel

SCHEMA_VERSION = 2
MAX_UNITS = 450
MAX_CODES = 100
MAX_OUT = 4
MICRO = 1_000_000            # costs are compared as integers: cost times this
MAX_COST = 10**9             # a bound of ours; an unknown glyph costs 1000, so a higher cost changes nothing
POSITIONS = {"free": ("any",), "hard": ("any", "word", "start", "end")}
KEY_FIELDS = {"schema_version", "space_mode", "language", "units"}
UNIT_FIELDS = {"glyphs", "out", "cost", "pos"}
CODE_FIELDS = {"word", "entry"}


class InvalidKey(ValueError):
    """The key breaks the contract. "faults" lists every reason found."""

    def __init__(self, faults: list[str]) -> None:
        super().__init__("; ".join(faults))
        self.faults = faults


@dataclass(frozen=True)
class Unit:
    glyphs: str
    out: str
    cost: int                # in millionths
    pos: str


@dataclass(frozen=True)
class Code:
    word: str
    out: str


@dataclass(frozen=True)
class Key:
    """A key that passed the check, with costs as integers and codes as words of the language."""
    hard: bool
    language: str
    units: tuple[Unit, ...]
    codes: tuple[Code, ...]


def _glyph_fault(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return "must be a string of one or more glyphs"
    return "holds a space" if any(c.isspace() for c in value) else None


def _cost_fault(value: Any) -> str | None:
    if isinstance(value, bool) or not isinstance(value, int | float | Decimal):
        return "is not a number"
    exact = Decimal(value) if isinstance(value, int) else Decimal(str(value))
    if not exact.is_finite() or not 0 <= exact <= MAX_COST:
        return f"must be finite, 0 or more and at most {MAX_COST}"
    _, digits, exponent = exact.as_tuple()
    zeros = len(digits) - len("".join(map(str, digits)).rstrip("0"))       # normalize() would round a long number
    return "has more than 6 decimals" if any(digits) and int(exponent) + zeros < -6 else None


def _unit_faults(raw: Any, name: str, positions: tuple[str, ...], alphabet: str) -> list[str]:
    if not isinstance(raw, Mapping) or set(raw) != UNIT_FIELDS:
        return [f"{name}: must have exactly the fields {sorted(UNIT_FIELDS)}"]
    out = []
    if why := _glyph_fault(raw["glyphs"]):
        out.append(f"{name}: glyphs {why}")
    if why := _cost_fault(raw["cost"]):
        out.append(f"{name}: cost {why}")
    if not isinstance(raw["out"], str) or len(raw["out"]) > MAX_OUT:
        out.append(f"{name}: out must be a string of 0 to {MAX_OUT} letters")
    elif any(c not in alphabet for c in raw["out"]):
        out.append(f"{name}: out has a sign that is not in the alphabet")
    if raw["pos"] not in positions:
        out.append(f"{name}: pos must be one of {list(positions)} in this space mode")
    return out


def _code_faults(raw: Any, name: str, entries: int) -> list[str]:
    if not isinstance(raw, Mapping) or set(raw) != CODE_FIELDS:
        return [f"{name}: must have exactly the fields {sorted(CODE_FIELDS)}"]
    out = []
    if why := _glyph_fault(raw["word"]):
        out.append(f"{name}: word {why}")
    entry = raw["entry"]
    if isinstance(entry, bool) or not isinstance(entry, int) or not 0 <= entry < entries:
        out.append(f"{name}: entry must be a whole number from 0 to {entries - 1}")
    return out


def _repeats(names: list[Any]) -> bool:
    return len(names) != len(set(names))


def faults(raw: Any, model: LangModel) -> list[str]:
    """Every fault of the key; an empty list means that it is valid for this language."""
    if not isinstance(raw, Mapping):
        return ["the key is not a JSON object"]
    if set(raw) - {"codes"} != KEY_FIELDS:
        return [f"the key must have the fields {sorted(KEY_FIELDS)}, and codes if wanted"]
    out = []
    version, mode, units, codes = raw["schema_version"], raw["space_mode"], raw["units"], raw.get("codes", [])
    if isinstance(version, bool) or not isinstance(version, int) or version != SCHEMA_VERSION:
        out.append(f"schema_version must be {SCHEMA_VERSION}")
    if not isinstance(mode, str) or mode not in POSITIONS:
        return [*out, "space_mode must be free or hard"]
    if raw["language"] != model.name:
        out.append(f"language must be {model.name}")
    if not isinstance(units, list) or not isinstance(codes, list):
        return [*out, "units and codes must be lists"]
    if len(units) > MAX_UNITS:
        out.append(f"more than {MAX_UNITS} units")
    if len(codes) > MAX_CODES:
        out.append(f"more than {MAX_CODES} codes")
    if codes and mode != "hard":
        out.append("codes need space_mode hard")
    for i, unit in enumerate(units):
        out += _unit_faults(unit, f"unit {i}", POSITIONS[mode], model.alphabet)
    for i, code in enumerate(codes):
        out += _code_faults(code, f"code {i}", min(MAX_CODES, len(model.words)))
    if not out and _repeats([(u["glyphs"], u["pos"]) for u in units]):
        out.append("a pair of glyphs and pos appears twice")
    if not out and _repeats([c["word"] for c in codes]):
        out.append("a code word appears twice")
    return out


def parse(raw: Any, model: LangModel) -> Key:
    """The checked key. Raises InvalidKey with every fault."""
    if found := faults(raw, model):
        raise InvalidKey(found)
    units = tuple(Unit(u["glyphs"], u["out"], int(Decimal(str(u["cost"])).scaleb(6)), u["pos"]) for u in raw["units"])
    codes = tuple(Code(c["word"], model.words[c["entry"]]) for c in raw.get("codes", []))
    return Key(raw["space_mode"] == "hard", raw["language"], units, codes)

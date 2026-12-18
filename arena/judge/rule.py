"""Detection rule D, section 3 of the scoring contract.

All shares are compared in whole numbers, so a value that stands exactly on a limit is never lost to rounding.
"?" counts as a letter everywhere: in F, in letters per glyph and in both shares of condition 4.
"""
from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from arena.judge.decode import decode
from arena.judge.keys import InvalidKey, Key, parse
from arena.types import Decoded, LangModel, Line

MIN_LETTERS = 1000
WINDOW = 8
NONE = "none"


@dataclass(frozen=True)
class Parts:
    """The measured parts of D for one language."""
    language: str
    letters: int
    glyphs: int
    f: float | None           # mean log2 probability per letter; None for an empty output
    t: float | None           # the threshold of this rule; None under 1,000 letters
    covered: int
    empty: int
    top_unit: int             # most letters that one unit or code gave
    top_string: int           # most windows that one 8-letter string fills
    conditions: dict[str, bool]

    @property
    def passed(self) -> bool:
        return all(self.conditions.values())

    @property
    def over(self) -> float | None:
        """F - T."""
        return None if self.f is None or self.t is None else self.f - self.t


@dataclass(frozen=True)
class Verdict:
    """D for one input. For an invalid key "valid" is False and d is None."""
    valid: bool
    d: bool | None
    language: str             # L*, or "none"
    over: float | None        # F - T for L*
    margin: float | None      # over the next language; None with fewer than two ranked languages
    parts: tuple[Parts, ...]
    faults: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def measure(decoded: Decoded, model: LangModel, has_codes: bool, t: float | None) -> Parts:
    """D needs at least 1,000 letters. An empty output fails D and has neither F nor T."""
    text, n = decoded.text, len(decoded.text)
    f = model.log2prob(text) / n if n else None
    if f is not None and not math.isfinite(f):
        raise ValueError(f"the language model {model.name} gave {f} for a text")
    t = t if n >= MIN_LETTERS else None
    top_unit = max(decoded.by_unit.values(), default=0)
    windows = Counter(text[i:i + WINDOW] for i in range(n - WINDOW + 1))
    top_string = max(windows.values(), default=0)
    conditions = {
        "1 F is at least T": f is not None and t is not None and f >= t,
        "2 covered glyphs": decoded.glyphs > 0 and 100 * decoded.covered >= 95 * decoded.glyphs
        and 100 * decoded.empty <= 10 * decoded.glyphs,
        "3 letters per glyph": decoded.glyphs > 0 and 10 * n >= 2 * decoded.glyphs
        and 10 * n <= (30 if has_codes else 15) * decoded.glyphs,
        "4 no repeated output": n > 0 and 100 * top_unit <= 25 * n
        and 100 * top_string <= 2 * max(n - WINDOW + 1, 0),
    }
    return Parts(model.name, n, decoded.glyphs, f, t, decoded.covered, decoded.empty, top_unit, top_string,
                 conditions)


@dataclass(frozen=True)
class Rule:
    """One version of D. The versions differ only in T. Every rule of RULES is computed from the same runs, and no
    code picks one by its result."""
    name: str                 # the version of the contract
    standing: str
    threshold: Callable[[Decoded, Key, LangModel], float | None]
    note: str = ""            # a fixed sentence for the report


def noise_threshold(decoded: Decoded, key: Key, model: LangModel) -> float | None:
    """T of version 2.1: frozen for the language, from passages with 20% random letters."""
    return model.threshold(len(decoded.text))


def output_threshold(decoded: Decoded, key: Key, model: LangModel) -> float | None:
    """Official rule 2.2. Each unit or code with nonempty output counts as one use. Each unknown glyph gives
    one use of "?". Pool equal strings from all units and codes. Omit empty outputs.

    For c(s) uses of string s, M uses in all and N letters, T = sum(c(s) * log2(c(s) / M)) / N.
    This is the log probability per letter of independent draws of strings, fitted to this same text.
    T uses no language model. Other units can give the same letters and a different T. With N = 0, D fails.
    """
    uses: Counter[str] = Counter()
    for name, letters in decoded.by_unit.items():
        kind, i = name.split()
        out = key.units[int(i)].out if kind == "unit" else key.codes[int(i)].out
        if out:
            uses[out] += letters // len(out)
    if unknown := decoded.text.count("?"):
        uses["?"] += unknown
    if not decoded.text:
        return None
    items = sum(uses.values())
    return math.fsum(c * math.log2(c / items) for c in uses.values()) / len(decoded.text)


OFFICIAL = Rule("2.2", "official", output_threshold,
                "A detection means that the language score reaches or beats the same output strings drawn "
                "independently. It is not evidence of meaning by itself.")
FIRST = Rule("2.1", "first rule, replaced", noise_threshold)
RULES = (OFFICIAL, FIRST)


def _parts(raw: Any, lines: Sequence[Line], model: LangModel, by: Rule) -> Parts:
    key = parse(raw, model)
    decoded = decode(key, lines)
    t = by.threshold(decoded, key, model) if decoded.text else None
    return measure(decoded, model, bool(key.codes), t)


def ranked(keys: Mapping[str, Any], lines: Sequence[Line], models: Sequence[LangModel],
           by: Rule = OFFICIAL) -> Verdict:
    """D with the ranking of languages. models is in the order of the cell file; keys has one key for each."""
    parts: list[Parts] = []
    faults: list[str] = []
    for model in models:
        if model.name not in keys:
            faults.append(f"{model.name}: no key")
            continue
        try:
            parts.append(_parts(keys[model.name], lines, model, by))
        except InvalidKey as e:
            faults += [f"{model.name}: {x}" for x in e.faults]
    if faults:
        return Verdict(False, None, NONE, None, None, (), tuple(faults))
    scores = [(p.over, p) for p in parts if p.letters >= MIN_LETTERS]
    left = [(over, p) for over, p in scores if over is not None]
    if not left:
        return Verdict(True, False, NONE, None, None, tuple(parts))
    over, best = max(left, key=lambda x: x[0])         # max keeps the first of equal values
    others = [x for x, p in left if p is not best]
    return Verdict(True, best.passed, best.language, over, over - max(others) if others else None, tuple(parts))


def single(raw: Any, lines: Sequence[Line], model: LangModel, by: Rule = OFFICIAL) -> Verdict:
    """The single-key form: conditions 1 to 4 for the one language of the key, no ranking and no margin."""
    try:
        parts = _parts(raw, lines, model, by)
    except InvalidKey as e:
        return Verdict(False, None, NONE, None, None, (), tuple(e.faults))
    return Verdict(True, parts.passed, parts.language, parts.over, None, (parts,))


def edit_distance(a: str, b: str) -> int:
    """Levenshtein distance. Myers's bit-vector method: one Python integer holds a whole column."""
    if not a or not b:
        return len(a) + len(b)
    full, top = (1 << len(a)) - 1, 1 << (len(a) - 1)
    places: dict[str, int] = {}
    for i, c in enumerate(a):
        places[c] = places.get(c, 0) | 1 << i
    up, down, dist = full, 0, len(a)
    for c in b:
        eq = places.get(c, 0)
        xv = eq | down
        xh = (((eq & up) + up) ^ up) | eq
        ph, mh = down | (full & ~(xh | up)), up & xh
        dist += (1 if ph & top else 0) - (1 if mh & top else 0)
        ph, mh = (ph << 1 | 1) & full, (mh << 1) & full
        up, down = mh | (full & ~(xv | ph)), ph & xv
    return dist


def close_enough(got: str, true: str) -> bool:
    """The edit distance is at most 0.30 of the length of the true plaintext."""
    return bool(true) and 10 * edit_distance(got, true) <= 3 * len(true)


def is_read(verdict: Verdict, keys: Mapping[str, Any], lines: Sequence[Line], model: LangModel, plain: str) -> bool:
    """A control is read: D is true, L* is the true language (model), and the text is close to the plaintext."""
    if not verdict.d or verdict.language != model.name:
        return False
    return close_enough(decode(parse(keys[model.name], model), lines).text, plain)

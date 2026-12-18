"""Score a key that was sent in without its solver. The result is always "unrated": D and its parts, no status.

An attempt file has "name", "lines" (written lines of glyphs, words apart by spaces) and "key". A bare key has no
text of its own, so its text is given beside it. This module never opens the manuscript by itself.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from arena.judge.rule import RULES, Rule, Verdict, single
from arena.types import LangModel, Line


def _no_repeats(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    if len({k for k, _ in pairs}) != len(pairs):
        raise ValueError("a field appears twice in the JSON file")
    return dict(pairs)


def _share(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "none"


def _invalid(reason: str) -> str:
    return f"unrated | invalid key | {reason}"


def line_of(v: Verdict, by: Rule) -> str:
    """One line with D and its parts under one rule."""
    p = v.parts[0]
    f, t, over = ("none" if x is None else f"{x:.3f}" for x in (p.f, p.t, p.over))
    failed = ", ".join(name for name, ok in p.conditions.items() if not ok) or "none"
    per_glyph = f"{p.letters / p.glyphs:.2f}" if p.glyphs else "none"
    return (f"unrated | rule {by.name}, {by.standing} | D {'true' if v.d else 'false'} | "
            f"{p.language} | {p.letters} letters | F {f}, T {t}, "
            f"F - T {over} | covered {_share(p.covered, p.glyphs)}, empty {_share(p.empty, p.glyphs)}, letters per "
            f"glyph {per_glyph}, largest unit {_share(p.top_unit, p.letters)}, most repeated string "
            f"{_share(p.top_string, p.letters - 7)} | failed conditions: {failed}")


def score(path: Path, load: Callable[[str], LangModel], text: Path | None = None) -> str:
    """Show the official rule first. A lone key is unrated and has no cell status or status_rule."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_repeats, parse_float=Decimal)
    except (ValueError, InvalidOperation) as e:        # the second one: an exponent that no Decimal can hold
        return _invalid(f"the file is not good JSON: {e}")
    if isinstance(raw, dict) and "key" in raw:
        rows, key = raw.get("lines"), raw["key"]
    elif text is not None:
        rows, key = text.read_text(encoding="utf-8").splitlines(), raw
    else:
        rows, key = None, raw
    if not isinstance(rows, list) or not all(isinstance(x, str) for x in rows):
        return _invalid("no lines: give an attempt file with name, lines and key, or a bare key with --text FILE")
    if any(x.splitlines() not in ([], [x]) for x in rows):
        return _invalid("a line of the text holds a line break")
    language = key.get("language") if isinstance(key, dict) else None
    if not isinstance(language, str):
        return _invalid("it names no language")
    try:
        model = load(language)
    except (ValueError, LookupError, OSError) as e:
        return _invalid(f"there is no language {language!r} available ({type(e).__name__}: {e})")
    lines = [Line("-", "-", tuple(x.split())) for x in rows]
    verdicts = [(single(key, lines, model, by), by) for by in RULES]
    if not verdicts[0][0].valid:
        return _invalid("; ".join(verdicts[0][0].faults[:5]))
    return "\n".join(line_of(v, by) for v, by in verdicts)

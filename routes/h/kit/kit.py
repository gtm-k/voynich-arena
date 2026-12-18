"""The tools of this folder in one place. README.md says how to use them.

    python kit.py demo                          make one control, decode it with its true key, judge it
    python kit.py check submission/key-1.json   is this a valid key?
"""
from __future__ import annotations

import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from keyjson import read_key

from arena import controls, lang
from arena.controls.draw import fill, stream
from arena.core.units import open_lines, split_judged
from arena.judge import rule
from arena.judge.decode import decode
from arena.judge.keys import faults, parse
from arena.types import Control, KeyJson, LangModel, Line, Negative, TextUnit

__all__ = ["check_key", "control", "decoded", "judge", "language", "languages", "negative", "text"]

FAMILIES = controls.FAMILIES
NEGATIVES = controls.NEGATIVES


def text(layout: str) -> tuple[Line, ...]:
    """Your part of text A or B, line by line."""
    return open_lines(layout)


def languages() -> list[str]:
    return lang.names()


def language(name: str) -> LangModel:
    """The frozen letter model: alphabet, words, log2prob(text), table(), threshold(letters)."""
    return lang.load(name)


def control(family: str, name: str, layout: str, error: float, seed: int) -> Control:
    """A real text of the language "name" in a random cipher of this family, with its key and its plaintext."""
    return controls.make_control(family, name, layout, error, seed)


def negative(family: str, cipher: str, name: str, layout: str, error: float, seed: int) -> Negative:
    """A text with no meaning. Only "twin" uses the cipher family, the language and the copying error."""
    if family != "scrambled":
        return controls.make_negative(family, cipher, name, layout, error, seed)
    solving, judged = split_judged(open_lines(layout))     # shorter than the others: no line may stand in both parts
    rng = stream("negative", "scrambled", "kit", layout, seed)
    lines = [x.words for x in solving + judged]
    new = {w: "".join(rng.permutation(list(w))) for w in sorted({w for x in lines for w in x})}
    unit = fill(TextUnit(layout, solving, judged), [[new[w] for w in x] for x in lines])
    return Negative(unit, "scrambled", seed)


def check_key(key: Any) -> list[str]:
    """Every fault of a key; an empty list means that it is valid."""
    name = key.get("language") if isinstance(key, dict) else None
    if name not in languages():
        return [f"language must be one of {languages()}"]
    return faults(key, language(str(name)))


def decoded(key: KeyJson, lines: Sequence[Line]) -> str:
    """The letters that a key makes of some lines. "?" stands for a glyph that the key does not know."""
    return decode(parse(key, language(key["language"])), lines).text


def judge(made: Control | Negative, keys: Mapping[str, KeyJson]) -> dict[str, Any]:
    """Both versions of the rule on the judged part of a MADE text, with one key for each language that you searched.

    Find the keys on made.unit.solving only. The same rule on text A or B would mean nothing: your key was fitted to it.
    """
    if not isinstance(made, Control | Negative):
        raise TypeError("only a control or a negative can be judged here")
    models, lines, out = [language(x) for x in keys], made.unit.judged, {}
    for by in rule.RULES:
        v = rule.ranked(keys, lines, models, by)
        row: dict[str, Any] = {"valid": v.valid, "D": v.d, "language": v.language, "F - T": v.over,
                               "failed": [c for p in v.parts if p.language == v.language
                                          for c, good in p.conditions.items() if not good],
                               "faults": list(v.faults)}
        if isinstance(made, Control):
            plain = "".join(made.plain_judged)
            if made.language in keys and v.valid:
                got = decoded(keys[made.language], lines)
                row["edit distance share"] = rule.edit_distance(got, plain) / len(plain)
                row["read"] = rule.is_read(v, keys, lines, language(made.language), plain)
            row["D with the true key"] = rule.single(made.key, lines, language(made.language), by).d
        out[f"rule {by.name}"] = row
    return out


def _demo() -> None:
    made = control("simple", "latin", "A", 0.0, 1)
    assert decoded(made.key, made.unit.judged) == "".join(made.plain_judged)
    print("true key of a simple cipher, Latin:", json.dumps(judge(made, {"latin": made.key}), indent=1))


def main(args: Sequence[str]) -> int:
    if list(args) == ["demo"]:
        _demo()
        return 0
    if len(args) == 2 and args[0] == "check":
        try:
            found = check_key(read_key(Path(args[1]).read_text(encoding="utf-8")))
        except (OSError, ValueError) as e:
            found = [str(e)]
        print("\n".join(found) or "valid")
        return 1 if found else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

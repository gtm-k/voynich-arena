"""What the true key reaches on tuning controls, before any solver: python -m routes.c.reference FAMILY LANGUAGE ERROR

Two keys are judged on the judged part of controls: the true key, and the true key without its codes. Where the true
key fails, no solver that returns the true key can be read. Seeds 1 to 20, controls only.
"""
from __future__ import annotations

import sys
from collections.abc import Sequence
from typing import Any

from arena.controls import make_control
from arena.judge.decode import decode
from arena.judge.keys import parse
from arena.judge.rule import RULES, edit_distance, single
from arena.lang import load

SEEDS = range(1, 21)


def reference(family: str, language: str, error: float, seeds: Sequence[int] = SEEDS) -> dict[str, Any]:
    """For each of the two keys: how many controls each rule accepts, and the mean edit distance and F - T."""
    if not seeds or min(seeds) < 1 or max(seeds) > 999:
        raise ValueError("a reference uses tuning seeds only, 1 to 999, and at least one")
    model, out = load(language), {}
    controls = [make_control(family, language, "AB"[s % 2], error, s) for s in seeds]
    for name in ("true key", "letters only"):
        keys = [c.key if name == "true key" else {**c.key, "codes": []} for c in controls]
        found: dict[str, Any] = {"controls": len(controls)}
        for rule in RULES:
            verdicts = [single(k, c.unit.judged, model, rule) for k, c in zip(keys, controls, strict=True)]
            found[rule.name] = sum(bool(v.d) for v in verdicts)
            found[f"F - T {rule.name}"] = round(sum(v.over or 0.0 for v in verdicts) / len(verdicts), 3)
            found[f"failed {rule.name}"] = sorted({x for v in verdicts for p in v.parts
                                                   for x, ok in p.conditions.items() if not ok})
        plain = ["".join(c.plain_judged) for c in controls]
        texts = [decode(parse(k, model), c.unit.judged).text for k, c in zip(keys, controls, strict=True)]
        shares = [edit_distance(a, b) / len(b) for a, b in zip(texts, plain, strict=True)]
        found["edit distance"], found["largest"] = round(sum(shares) / len(shares), 3), round(max(shares), 3)
        found["close enough"] = sum(x <= 0.30 for x in shares)
        out[name] = found
    return out


if __name__ == "__main__":
    print(sys.argv[1:], reference(sys.argv[1], sys.argv[2], float(sys.argv[3])))

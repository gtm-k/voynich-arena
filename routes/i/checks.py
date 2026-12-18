"""Four controls independent of the manuscript. The final command verifies their complete record."""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, replace
from itertools import product
from pathlib import Path
from typing import Any

from arena.lang import control_words, language
from routes.i.lines import ROOT, Line, Text
from routes.i.score import CONTEXTS, METRICS, Measurement, measure

Record = dict[str, Any]


def code_hash() -> str:
    paths = [*Path(__file__).parent.glob("*.py"), ROOT / "routes/g/text.py", ROOT / "arena/core/ivtff.py",
             ROOT / "arena/core/units.py", ROOT / "arena/lang/__init__.py",
             ROOT / "arena/lang/model.py", ROOT / "routes/b/cipher.py",
             ROOT / "routes/b/tables.py", *sorted((ROOT / "arena/controls").glob("*.py"))]
    h = hashlib.sha256()
    for path in sorted(paths):
        h.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def scores(result: Measurement) -> Record:
    return {c: asdict(result.scores[c]) for c in CONTEXTS}


def binary(complements: bool) -> Record:
    rows = []
    for a in product("ab", repeat=4):
        marks = "".join("." if x != y else "-" for x, y in zip(a[:-1], a[1:], strict=True))
        rows.append(Line("example", "".join(a), marks))
        if complements:
            rows.append(Line("example", "".join(a), marks.translate(str.maketrans(".-", "-."))))
    result = measure(Text(tuple(rows * 20), tuple(rows)))
    valid = True
    for score in result.scores.values():
        if score.reduction is None or score.auc is None:
            valid = False
        elif complements:
            valid &= abs(score.reduction) <= 0.001 and abs(score.auc - 0.5) <= 0.001
        else:
            valid &= score.reduction >= 0.9 and score.auc == 1
    return dict(passed=valid, fit_lines=len(rows) * 20, validation_lines=len(rows), validation=scores(result))


def rename() -> Record:
    words = control_words("latin")
    alphabet = language("latin").alphabet
    mapping = str.maketrans(alphabet, alphabet[::-1])
    plain = tuple(Line.words(words[i:i + 10], "example") for i in range(0, 1500, 10))
    renamed = tuple(replace(x, glyphs=x.glyphs.translate(mapping)) for x in plain)
    a = measure(Text(plain[:100], plain[100:]))
    b = measure(Text(renamed[:100], renamed[100:]))
    valid = True
    for c in CONTEXTS:
        for k in METRICS:
            x, y = getattr(a.scores[c], k), getattr(b.scores[c], k)
            valid &= x is not None and y is not None and abs(x - y) <= 0.001
    return dict(passed=valid, plain=scores(a), renamed=scores(b))


def worked() -> Record:
    def line(s: str) -> Line:
        return Line.words(s.split("."), "example")

    result = measure(Text((line("xa.by"), line("zabw")), tuple(map(line, ["xab.y", "za.bw", "ab", "uv"]))))
    model = result.model
    x, z = model.predict("xaby"), model.predict("zabw")
    a, b = result.scores["p1"], result.scores["p2"]
    found = [model.m, x[0], z[0], x[1], z[1], a.reduction, a.auc, b.reduction, b.auc]
    expected = [1 / 6, 11 / 42, 11 / 42, 97 / 252, 55 / 252, 0.026790531, 13 / 24, -0.073132414, 11 / 24]
    valid = (result.gaps, result.spaces) == (8, 2) and all(
        v is not None and math.isclose(v, e, rel_tol=0, abs_tol=1e-6) for v, e in zip(found, expected, strict=True))
    return dict(passed=valid, m=model.m, xaby=list(x), zabw=list(z), gaps=result.gaps, spaces=result.spaces,
                validation=scores(result))


def checks() -> Record:
    rows = {"1": binary(False), "2": binary(True), "3": rename(), "4": worked()}
    return dict(code_sha256=code_hash(), passed=all(r["passed"] for r in rows.values()), checks=rows)


def encode(data: Record) -> str:
    return json.dumps(data, indent=2, allow_nan=False) + "\n"


def require_checks(path: Path) -> None:
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("checks.json is missing or unreadable") from exc
    expected = checks()
    if not expected["passed"] or json.dumps(saved, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("checks.json failed, incomplete or stale")

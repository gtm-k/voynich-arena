"""python -m routes.g.restart_left

Does the last sign of the word before explain why y and a tall sign are more common after drawing marks? Exploratory:
the main result was known, and the pages are the same. The definition is results/g/restart-left-sign-plan.md. It writes
results/g/restart-left-sign.json and refuses to start unless the plan and the code are committed.

The stored file comes from commit 1a1c249. A run replaces the file and writes its own commit into it. To reproduce the
stored bytes, run in a separate copy at 1a1c249. The check with Git looks for a commit of the plan and for open changes.
It does not see that a plan was deleted later, and it does not count runs.

Two repairs came after the count. Both change no stored value: in_words gets values that are not rounded, and weighted
gives null when no mark has a partner.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from routes.g.restart import (
    DRAWS,
    FEATURES,
    MARK,
    PRIMARY,
    SPACE,
    TALL,
    Array,
    MarkedLine,
    exchange_p,
    load,
    summary,
    surplus,
)
from routes.g.restart_run import ROOT, SEED, git, is_hit, marked

PLAN = "results/g/restart-left-sign-plan.md"
OUT = "results/g/restart-left-sign.json"
CLASH = frozenset("nrdsm")      # the class of quimqu 2026: rare inside a word before a tall sign
CLASSES = {"clash": True, "no clash": False}


@dataclass(frozen=True)
class Place:
    """A mark or an ordinary space of a line with marks, and the word after it. sign: last sign of the word before."""
    sheet: str
    line: int
    sign: str
    mark: bool
    word: str

    @property
    def clash(self) -> bool:
        return self.sign in CLASH


By = Callable[[Place], Any]


def by_sheet(p: Place) -> Any:
    return p.sheet


def by_sign(p: Place) -> Any:
    return p.sheet, p.sign


def by_class(p: Place) -> Any:
    return p.sheet, p.clash


def by_line(p: Place) -> Any:
    return p.sheet, p.line


def by_line_and_sign(p: Place) -> Any:
    return p.sheet, p.line, p.sign


def by_sign_only(p: Place) -> Any:
    return p.sign


def by_class_only(p: Place) -> Any:
    return p.clash


def _all_places(lines: Sequence[MarkedLine]) -> list[tuple[Place, bool]]:
    """Every mark and ordinary space, and whether the start of the word after it can be read."""
    return [(Place(ln.sheet, n, ln.words[i - 1][-1], kind == MARK, ln.words[i]),
             FEATURES[PRIMARY](ln.words[i - 1], ln.words[i]) is not None)
            for n, ln in enumerate(lines) for i, kind in enumerate(ln.kinds) if kind in (MARK, SPACE)]


def places(lines: Sequence[MarkedLine]) -> list[Place]:
    return [p for p, read in _all_places(lines) if read and p.sign != "?"]


def unreadable(lines: Sequence[MarkedLine]) -> dict[str, int]:
    marks = [(p, read) for p, read in _all_places(lines) if p.mark]
    gone = [p for p, read in marks if read and p.sign == "?"]
    return {"last sign before: marks": len(gone), "last sign before: hits": sum(is_hit(p.word) for p in gone),
            "start of the word: marks": sum(not read for _, read in marks)}


def table(found: Sequence[Place], by: By) -> tuple[list[str], Array]:
    """Sheet and counts (marks, hits, spaces, hits) of each class that holds both kinds of place."""
    rows: dict[Any, list[int]] = {}
    sheets: dict[Any, str] = {}
    for p in found:
        row = rows.setdefault(by(p), [0, 0, 0, 0])
        sheets[by(p)] = p.sheet
        row[0 if p.mark else 2] += 1
        row[1 if p.mark else 3] += is_hit(p.word)
    used = [k for k, r in rows.items() if r[0] and r[2]]
    return [sheets[k] for k in used], np.array([rows[k] for k in used], dtype=np.int64).reshape(-1, 4)


def _sheet_sums(names: Sequence[str], counts: Array, sheets: Sequence[str]) -> tuple[Array, Array]:
    """Surplus and weight of each sheet, as in restart.summary."""
    at = np.array([sheets.index(s) for s in names])
    m, _, s, _ = counts.T
    return np.bincount(at, surplus(counts), len(sheets)), np.bincount(at, m * s / (m + s), len(sheets))


def _sheet_draws(sheets: int) -> Array:
    """How often each sheet is drawn. The same draws as in restart.summary for as many sheets."""
    return np.random.default_rng(SEED).multinomial(sheets, np.full(sheets, 1 / sheets), DRAWS)


def in_words(fine: float, low: float, change_low: float, change_high: float, coarse: float) -> str:
    """The words of the plan for an excess and its change, all not rounded. They are no verdict."""
    if low <= 0:
        return "goes away" if fine < coarse / 2 - 1e-9 else "not settled"
    if change_high < 0:
        return "shrinks"
    return "grows" if change_low > 0 else "stays"


def controlled(found: Sequence[Place], coarse: By, fine: By) -> dict[str, Any]:
    """The excess inside the fine classes, and that of the same marks in the coarse classes with all their spaces."""
    with_space = {fine(p) for p in found if not p.mark}
    gone = [p for p in found if p.mark and fine(p) not in with_space]
    kept = [p for p in found if not p.mark or fine(p) in with_space]
    by: defaultdict[str, list[int]] = defaultdict(lambda: [0, 0])
    for p in gone:
        by[p.sign][0] += 1
        by[p.sign][1] += is_hit(p.word)
    out: dict[str, Any] = {"marks not compared": {"marks": len(gone), "hits": sum(is_hit(p.word) for p in gone),
                                                  "by last sign": dict(sorted(by.items()))}}
    (n1, t1), (n2, t2) = table(kept, coarse), table(kept, fine)
    if not len(t2):
        return out | {"words": "no marks to compare"}
    first, second = summary(n1, t1, SEED, None), summary(n2, t2, SEED, None)
    for row in (first, second):
        row["classes"] = row.pop("lines")
    out |= {"same marks, any last sign": first, "same last sign": second}
    sheets = sorted(set(n2))
    (d1, w1), (d2, w2) = _sheet_sums(n1, t1, sheets), _sheet_sums(n2, t2, sheets)
    before, after = (100 * float(d.sum() / w.sum()) for d, w in ((d1, w1), (d2, w2)))
    out["change_points"] = round(after - before, 2)
    if len(sheets) >= 5:
        drawn = _sheet_draws(len(sheets))
        change = 100 * ((drawn @ d2) / (drawn @ w2) - (drawn @ d1) / (drawn @ w1))
        low, high = (float(x) for x in np.percentile(change, [2.5, 97.5]))
        out |= {"change_low": round(low, 2), "change_high": round(high, 2),
                "words": in_words(after, second["low_not_rounded"], low, high, before)}
    else:
        out["words"] = "too few sheets for an interval"
    return out | {"p_exchange_exploratory": exchange_p(t2)}


def weighted(found: Sequence[Place], by: By) -> dict[str, Any]:
    """All sheets pooled: the share of hits at spaces if their last signs were as frequent as those at the marks."""
    rows: defaultdict[Any, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    for p in found:
        rows[by(p)][0 if p.mark else 2] += 1
        rows[by(p)][1 if p.mark else 3] += is_hit(p.word)
    used = [r for r in rows.values() if r[0] and r[2]]
    marks = sum(r[0] for r in used)
    return {"marks": marks, "marks without such a space": sum(r[0] for r in rows.values()) - marks,
            "percent_at_marks": round(100 * sum(r[1] for r in used) / marks, 2) if marks else None,
            "percent_at_spaces_weighted":
                round(100 * sum(r[0] * r[3] / r[2] for r in used) / marks, 2) if marks else None}


def by_last_sign(found: Sequence[Place]) -> dict[str, list[int]]:
    """Marks, hits, spaces, hits for each last sign. Signs that stand before no mark are put together."""
    rows: defaultdict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    at_marks = Counter(p.sign for p in found if p.mark)
    for p in found:
        row = rows[p.sign if at_marks[p.sign] else "never before a mark"]
        row[0 if p.mark else 2] += 1
        row[1 if p.mark else 3] += is_hit(p.word)
    return dict(sorted(rows.items(), key=lambda x: (-x[1][0], x[0])))


def share_of_y(found: Sequence[Place]) -> dict[str, Any]:
    """Among words that start with a tall sign, with or without y before it: how many have the y."""
    tall = [p for p in found if is_hit(p.word) or p.word[0] in TALL]
    sheets = sorted({p.sheet for p in found})
    out: dict[str, Any] = {}
    for name, which in (*CLASSES.items(), ("both classes", None)):
        counts = np.zeros((len(sheets), 4))
        for p in tall:
            if which is None or p.clash == which:
                counts[sheets.index(p.sheet), 0 if p.mark else 2] += 1
                counts[sheets.index(p.sheet), 1 if p.mark else 3] += is_hit(p.word)
        m, hm, s, hs = counts.sum(0)
        out[name] = {"after marks": _share(m, hm), "at spaces": _share(s, hs),
                     "difference_points": round(100 * float(hm / m - hs / s), 2) if m and s else None}
        if m and s and len(sheets) >= 5:
            drawn = _sheet_draws(len(sheets)) @ counts
            good = drawn[(drawn[:, 0] > 0) & (drawn[:, 2] > 0)]
            low, high = np.percentile(100 * (good[:, 1] / good[:, 0] - good[:, 3] / good[:, 2]), [2.5, 97.5])
            out[name] |= {"low": round(float(low), 2), "high": round(float(high), 2), "draws_used": len(good)}
    return out


def _share(n: float, hits: float) -> dict[str, Any]:
    return {"tall starts": int(n), "with y": int(hits), "percent": round(100 * float(hits / n), 2) if n else None}


def study(lines: Sequence[MarkedLine]) -> dict[str, Any]:
    lines = marked(lines)
    found = places(lines)
    return {"readable marks": sum(p.mark for p in found), "left out, not readable": unreadable(lines),
            "same sheet and last sign": controlled(found, by_sheet, by_sign),
            "same sheet and class": controlled(found, by_sheet, by_class),
            "same line and last sign": controlled(found, by_line, by_line_and_sign),
            "spaces weighted to the last signs at marks": weighted(found, by_sign_only),
            "spaces weighted to the classes at marks": weighted(found, by_class_only),
            "share of y among tall starts": share_of_y(found),
            "by last sign": by_last_sign(found)}


def main() -> int:
    if git("status", "--porcelain", "--", "routes", "arena", "data", PLAN) or not git("log", "--format=%h", "--", PLAN):
        print("the plan or the code is not committed: the count does not start")
        return 1
    new, old = load(ROOT, "new"), load(ROOT, "old")
    out = {"status": "exploratory: the main result was known, and the same pages are used",
           "commit": git("rev-parse", "HEAD"), "seed": SEED, "draws": DRAWS, "clash": sorted(CLASH),
           "new": study(new), "old": study(old), "together": study([*new, *old])}
    (ROOT / OUT).write_text(json.dumps(out, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

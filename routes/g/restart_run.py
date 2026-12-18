"""python -m routes.g.restart_run check | run

check: made texts on the lines of the old sheets; writes results/g/restart-check.json. It counts nothing on a new
       sheet. (load("old") parses the whole open file and then drops the new sheets. The generator takes its layout,
       not its words, from open sheets, nine new ones among them.)
run:   the confirmation on the new sheets; writes results/g/restart.json. It refuses to start unless the
       prediction and this code are committed.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import Executor, ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from arena.core.files import sha256
from routes.g.restart import (
    FEATURES,
    FILES,
    FIRST,
    MARK,
    MORE,
    OTHER,
    PRIMARY,
    SPACE,
    TAILS,
    TALL,
    Feature,
    Key,
    MarkedLine,
    absent,
    by_group,
    compare,
    load,
    same_line_and_length,
    same_place,
    summary,
    tall_with_or_without_y,
    tally,
)
from routes.g.restart_made import HALF_EFFECT, HALF_EFFECT_POINTS, LEVEL, found, trial

ROOT = Path(__file__).resolve().parents[2]
PREDICTION = "results/g/restart-prediction.md"
FIRST_MARKS = "results/g/restart-first-marks.tsv"      # the marks that the first attempt set by eye, as it left them
FIRST_MARKS_SHA256 = "e1e9f9a97a7ce656319e488fe07d6087ae14626f914ec9a00ba944ddb46901a5"
SEED = 20261217
MIN_MARKS, MIN_SHEETS = 100, 5
WORKERS = 8


def verdict(result: dict[str, Any]) -> str:
    """The rule of the prediction, and nothing else."""
    if result["places"] < MIN_MARKS or result["sheets"] < MIN_SHEETS:
        return "too few marks"
    if result["p_exchange"] > LEVEL:
        small = result["high_not_rounded"] < HALF_EFFECT_POINTS
        return "not confirmed, and an effect of half the size is unlikely" if small else "not confirmed"
    if result["p_exchange_without_strongest_sheet"] > LEVEL:
        return "confirmed, but it rests on one sheet"
    return "confirmed"


def marked(lines: Sequence[MarkedLine]) -> list[MarkedLine]:
    return [ln for ln in lines if MARK in ln.kinds]


def shifted(lines: Sequence[MarkedLine], step: int) -> list[MarkedLine]:
    """The marks moved one ordinary space to the left (-1) or right (+1). The true places are set aside."""
    out = []
    for ln in lines:
        kinds = [OTHER if k == MARK else k for k in ln.kinds]
        for i, k in enumerate(ln.kinds):
            if k == MARK and 0 < i + step < len(kinds) and ln.kinds[i + step] == SPACE:
                kinds[i + step] = MARK
        out.append(replace(ln, kinds=tuple(kinds)))
    return out


def of_length(feature: Feature, low: int, high: int) -> Feature:
    """The feature among words of this length only."""
    return lambda before, word: feature(before, word) if low <= len(word) <= high else None


def is_hit(word: str) -> bool:
    return len(word) > 1 and word[0] == "y" and word[1] in TALL


def divided(lines: Sequence[MarkedLine], words: Counter[str]) -> dict[str, dict[str, Any]]:
    """Could the drawing have cut one word in two? Known: written at least twice elsewhere, away from marks."""
    rows: dict[str, list[tuple[bool, bool, bool, bool]]] = {}
    for ln in lines:
        for before, word, kind in zip(ln.words, ln.words[1:], ln.kinds[1:], strict=False):
            if kind in (MARK, SPACE) and "?" not in before + word:
                name = f"{'y + tall' if is_hit(word) else 'other word'} after {kind}"
                rest = word.removeprefix("y")
                rows.setdefault(name, []).append((words[before + word] > 1, words[before + rest] > 1,
                                                  words[rest] > 1, words[word] > 1))
    names = ("both parts joined", "joined without the y", "second part without the y", "second part as written")
    return {k: {"places": len(v), **{n: int(sum(r[i] for r in v)) for i, n in enumerate(names)}}
            for k, v in sorted(rows.items())}


def matched(lines: Sequence[MarkedLine], key: Key) -> dict[str, Any]:
    """The primary count with marks and spaces compared inside classes of this key, in place of lines."""
    out = summary(*tally(lines, FEATURES[PRIMARY], key=key), SEED)
    return {"classes": out.pop("lines", 0), **out}


def after_the_count(lines: Sequence[MarkedLine]) -> dict[str, list[int]]:
    """Seen after the result was known, so counts only: marks, hits there, spaces, hits there."""
    features = {"k/t/p/f, with or without y": tall_with_or_without_y,
                **{k: FEATURES[k] for k in (PRIMARY, "bare k/t/p/f", "o + k/t/p/f")}}
    return {k: [int(x) for x in tally(lines, f)[1].sum(0)] for k, f in features.items()}


def places(lines: Sequence[MarkedLine]) -> dict[str, dict[str, dict[int, int]]]:
    """How many words stand before and after the places of each kind, on lines with marks."""
    out: dict[str, dict[str, dict[int, int]]] = {}
    for kind in (MARK, SPACE):
        at = [(i, len(ln.words) - 1 - i) for ln in lines for i, k in enumerate(ln.kinds) if k == kind]
        out[kind] = {"words before": dict(sorted(Counter(i for i, _ in at).items())),
                     "words after the next word": dict(sorted(Counter(j for _, j in at).items()))}
    return out


def beside(lines: Sequence[MarkedLine]) -> dict[str, int]:
    """Marks with an ordinary space one word before and one word after: hits at the three places. All three words must
    be readable in their first two signs."""
    at = [(ln, i) for ln in lines for i in range(1, len(ln.kinds) - 1) if ln.kinds[i - 1:i + 2] == (SPACE, MARK, SPACE)
          and not any("?" in w[:2] for w in ln.words[i - 1:i + 2])]
    names = ("hits one space earlier", "hits at the mark", "hits one space later")
    return {"marks": len(at), **{n: sum(is_hit(ln.words[i + s]) for ln, i in at)
                                 for n, s in zip(names, (-1, 0, 1), strict=True)}}


def equal_marks(a: Sequence[MarkedLine], b: Sequence[MarkedLine]) -> dict[str, int]:
    """Lines that two transliterations share: how many have as many marks in both, and how many have none in either."""
    other = {(ln.page, ln.locus): ln.kinds.count(MARK) for ln in b}
    pairs = [(ln.kinds.count(MARK), other[key]) for ln in a if (key := (ln.page, ln.locus)) in other]
    return {"lines": len(pairs), "equal": sum(x == y for x, y in pairs), "none in either": pairs.count((0, 0))}


def vocabulary(lines: Sequence[MarkedLine]) -> Counter[str]:
    """Words that stand at no mark, on either side."""
    return Counter(w for ln in lines for i, w in enumerate(ln.words)
                   if ln.kinds[i] != MARK and ln.kinds[i + 1:i + 2] != (MARK,))


def lengths(lines: Sequence[MarkedLine]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for kind in (MARK, SPACE):
        words = [w for ln in lines for w, k in zip(ln.words, ln.kinds, strict=True) if k == kind and "?" not in w]
        groups = {"all": words, "y + tall": [w for w in words if is_hit(w)],
                  "other words with y": [w for w in words if w[0] == "y" and not is_hit(w)],
                  "words without y in front": [w for w in words if w[0] != "y"]}
        out[kind] = {k: {"words": len(v), "mean_signs": round(float(np.mean([len(w) for w in v])), 2)}
                     for k, v in groups.items() if v}
    return out


def at_marks_of(read: Sequence[MarkedLine], marks: Sequence[MarkedLine]) -> tuple[list[MarkedLine], list[MarkedLine]]:
    """Lines of one reading with the marks of another, where both have the same number of words; and the others."""
    by = {(ln.page, ln.locus): ln for ln in read}
    pairs = [(by[key], ln) for ln in marks if (key := (ln.page, ln.locus)) in by]
    same = [(a, b) for a, b in pairs if len(a.words) == len(b.words)]
    return [replace(a, kinds=b.kinds) for a, b in same], [b for _, b in same]


def agreement(path: Path, old: Sequence[MarkedLine]) -> dict[str, Any]:
    """Marks set by eye in the first attempt against the marks of ZL, on the lines that it annotated."""
    if sha256(path) != FIRST_MARKS_SHA256:
        raise ValueError(f"{path.name} is not the file of the first attempt")
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    lines = {f"{ln.page}.{ln.locus}": ln for ln in old}
    count: Counter[str] = Counter()
    for r in rows:
        ln, i = lines[r["locus"]], int(r["after_word"])
        if len(ln.words) != int(r["line_words"]):
            raise ValueError(f"{r['locus']}: other number of words than in the list")
        name = ("both" if ln.kinds[i] == MARK else "eye only") if r["region"] == "drawing" else (
            "ZL only" if ln.kinds[i] == MARK else "neither")
        count[name] += 1
        count[f"{name}, y + tall"] += is_hit(ln.words[i])
    done = {r["locus"] for r in rows}
    rest = [ln for ln in marked(old) if f"{ln.page}.{ln.locus}" not in done]
    return {"places": dict(sorted(count.items())),
            "marks_on_old_sheets_that_the_eye_did_not_annotate": compare(rest, FEATURES[PRIMARY], seed=SEED)}


def made_texts(lines: Sequence[MarkedLine], pool: Executor, first_seed: int) -> dict[str, Any]:
    out = {}
    for family in ("markov", "copying"):
        for name, share, texts in (("no rule", 0.0, 200), ("half the effect", HALF_EFFECT, 200)):
            jobs = [pool.submit(trial, lines, family, share, first_seed + i) for i in range(texts)]
            out[f"{family}, {name}"] = found([j.result() for j in jobs])
    return out


def all_features(lines: Sequence[MarkedLine], kind: str = MARK) -> dict[str, Any]:
    """A direction was predicted for marks only, so other places get counts and no p value."""
    return {name: compare(lines, f, kind, SEED, TAILS.get(name, MORE) if kind == MARK else None)
            for name, f in FEATURES.items() if kind == MARK or name != "d on both sides"}


def study(new: list[MarkedLine], old: list[MarkedLine], it: list[MarkedLine], gc: list[MarkedLine],
          pool: Executor) -> dict[str, Any]:
    """Every number of the confirmation. The primary result comes first; all others are secondary."""
    f, lines = FEATURES[PRIMARY], marked(new)
    words = vocabulary(new + old)
    main_result = compare(lines, f, seed=SEED)
    gc_at, zl_at = at_marks_of(gc, lines)
    on_gc = compare(zl_at, f, seed=SEED)
    return {
        "primary": main_result, "verdict": verdict(main_result),
        "features": all_features(lines),
        "by_language": {k: compare(v, f, seed=SEED) for k, v in by_group(lines, "language").items()},
        "by_section": {k: compare(v, f, seed=SEED) for k, v in by_group(lines, "section").items()},
        "by_transliteration": {"IT, its own marks": compare(marked(it), f, seed=SEED),
                               "GC read at the marks of ZL": compare(gc_at, f, seed=SEED),
                               "ZL on the same lines as GC": on_gc,
                               "marks of ZL not read in GC, other number of words in the line":
                                   {k: main_result[k] - on_gc[k] for k in ("places", "hits")}},
        "same_place_in_the_line": matched(new, same_place),
        "same_line_and_word_length": matched(lines, same_line_and_length),
        "marks_between_two_ordinary_spaces": beside(lines),
        "places_in_the_line": places(lines),
        "after_the_count": {"new": after_the_count(lines), "old": after_the_count(marked(old))},
        "one_space_earlier": compare(shifted(lines, -1), f, seed=SEED),
        "one_space_later": compare(shifted(lines, 1), f, seed=SEED),
        "by_length": {"1 to 4 signs": compare(lines, of_length(f, 1, 4), seed=SEED),
                      "5 signs or more": compare(lines, of_length(f, 5, 99), seed=SEED)},
        "lengths": lengths(lines),
        "divided_word": {"new": divided(lines, words), "old": divided(marked(old), words)},
        "line_starts": {"line inside a paragraph": all_features([x for x in new if not x.opens], FIRST),
                        "first line of a paragraph": all_features([x for x in new if x.opens], FIRST)},
        "old_sheets_for_reference": all_features(marked(old)),
        "made_texts_on_these_lines": made_texts(lines, pool, 2000)}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def main(args: Sequence[str]) -> int:
    if not args or args[0] not in ("check", "run"):
        print(__doc__)
        return 2
    old = load(ROOT, "old")
    with ProcessPoolExecutor(WORKERS) as pool:
        if args[0] == "check":
            halves = {f"half {i + 1}": marked(old)[i::2] for i in (0, 1)}
            out: dict[str, Any] = {k: {"marks": sum(x.kinds.count(MARK) for x in v), **made_texts(v, pool, 101)}
                   for k, v in halves.items()}
            name = "restart-check.json"
        else:
            if git("status", "--porcelain", "--", "routes", "arena", "data", PREDICTION, FIRST_MARKS) or not git(
                    "log", "--format=%h", "--", PREDICTION):
                print("the prediction or the code is not committed: the count does not start")
                return 1
            missing = {source: absent(ROOT, source) for source in FILES}
            print(f"open pages that a transliteration does not hold: {missing}")
            out = {"commit": git("rev-parse", "HEAD"), "seed": SEED, "level": LEVEL, "pages_not_held": missing,
                   **study(load(ROOT, "new"), old, load(ROOT, "new", "IT"), load(ROOT, "new", "GC"), pool),
                   "marks_set_by_eye": agreement(ROOT / FIRST_MARKS, old),
                   "marks_of_IT_and_ZL_on_old_lines": equal_marks(old, load(ROOT, "old", "IT"))}
            name = "restart.json"
    body = json.dumps(out, indent=1, allow_nan=False) + "\n"
    (ROOT / "results" / "g" / name).write_text(body, encoding="utf-8", newline="\n")
    print(f"wrote results/g/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

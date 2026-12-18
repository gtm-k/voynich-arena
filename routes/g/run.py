"""Compute every number of route G and write results/g/numbers.json."""
from __future__ import annotations

import json
import subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Any, Literal

import numpy as np

from routes.g import models, text
from routes.g.equal import equal_rule_differences
from routes.g.link import (
    DRAWS,
    MATCHES,
    MIN_SUPPORT,
    SHUFFLES,
    Array,
    Junctions,
    inside_share,
    interval,
    junctions,
    link_draws,
    matched_draws,
    sheet_weights,
)
from routes.g.text import CERTAIN, GAP, KINDS, UNCERTAIN, GLine

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261216
WORKERS = 10
MIN_SHEETS = 5
PUBLISHED = {
    "source": "Rozanova and Temerev, arXiv 2608.17096, section 3.2 and table 11",
    "note": "a different sample (3,950 filtered paragraph lines) and, except in the last row, a different glyph set "
            "(ch, sh, cth, ckh, cph, cfh, iin, in, ee count as one glyph). Not a replication.",
    "all": 0.197, "weak spaces merged": 0.162, "Currier A": 0.137, "Currier B": 0.248, "all, raw EVA": 0.188}


def report(values: Array, info: dict[str, Any], sheets: int) -> dict[str, Any]:
    """The interval; a value alone when its sheets are too few for one; or "no support" and counts only."""
    if np.isnan(values[0]):
        return {**info, "status": "no support"}
    if sheets < MIN_SHEETS:
        return {"value": float(values[0]), **info, "status": "too few sheets"}
    return {**interval(values), **info}


def by_kind(lines: list[GLine], matched: bool) -> dict[str, Any]:
    """Edge link by kind of junction for one group of lines, and the comparisons with certain spaces."""
    j = junctions(lines)
    weights = sheet_weights(len(j.sheets), DRAWS, SEED)
    out: dict[str, Any] = {"lines": len(lines), "sheets": len(j.sheets), "link": {}, "certain_minus": {}}
    draws, sheets = {}, {}
    for kind in KINDS:
        draws[kind], info = link_draws(j, [kind], weights, SEED)
        sheets[kind] = info["sheets"]
        out["link"][kind] = report(draws[kind], info, sheets[kind])
    for kind in KINDS[1:]:
        out["certain_minus"][kind] = report(draws[CERTAIN] - draws[kind], {}, min(sheets[CERTAIN], sheets[kind]))
    if matched:
        out["matched"] = matched_table(j, weights, "page")
        out["matched_by_main_label_of_the_sheet"] = matched_table(j, weights, "sheet")
        out["like_inside_a_word"] = inside_share(lines, j, weights)
    return out


def matched_table(j: Junctions, weights: Array, by: Literal["page", "sheet"]) -> dict[str, Any]:
    out = {}
    for kind in KINDS[1:]:
        own, certain, info = matched_draws(j, kind, weights, SEED, by)
        n = info["sheets"]
        out[kind] = {**info, "this_kind": report(own, {}, n), "certain": report(certain, {}, n),
                     "certain_minus_this_kind": report(certain - own, {}, n)}
    return out


def inside_line(lines: list[GLine]) -> dict[str, Any]:
    """All junctions inside a line together, as in the published numbers."""
    j = junctions(lines)
    values, info = link_draws(j, [CERTAIN, UNCERTAIN, GAP], sheet_weights(len(j.sheets), DRAWS, SEED), SEED)
    return report(values, info, info["sheets"])


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def main() -> int:
    if git("status", "--porcelain", "--", "routes", "arena", "data"):
        print("routes, arena or data has changes that are not committed: the numbers would name a wrong commit")
        return 1
    lines = text.load(ROOT)
    groups = {"all": lines}
    groups |= {f"Currier {x}": [ln for ln in lines if ln.language == x] for x in "AB"}
    groups |= {f"hand {h}": [ln for ln in lines if ln.hand == h] for h in sorted({ln.hand for ln in lines})}
    merged = text.merge_uncertain(lines)
    samples = {"all": lines, "Currier A": groups["Currier A"], "Currier B": groups["Currier B"], "merged": merged}
    with ProcessPoolExecutor(WORKERS) as pool, ThreadPoolExecutor(2) as side:
        equal = {k: pool.submit(equal_rule_differences, junctions(groups[k]), SEED)
                 for k in ("all", "Currier A", "Currier B")}
        kinds = {k: pool.submit(by_kind, v, not k.startswith("hand")) for k, v in groups.items()}
        raw = {k: pool.submit(inside_line, v) for k, v in samples.items()}
        joined = {k: pool.submit(inside_line, text.collapse(v)) for k, v in samples.items()}
        compared = {"uncertain spaces kept": side.submit(models.compare, lines, SEED, pool),
                    "uncertain spaces removed": side.submit(models.compare, merged, SEED, pool)}
        tables = {k: f.result() for k, f in compared.items()}
        out = {
            "commit": git("rev-parse", "HEAD"), "seed": SEED, "shuffles": SHUFFLES, "bootstrap_draws": DRAWS,
            "matched_samples": MATCHES, "minimum_junctions": MIN_SUPPORT, "minimum_sheets": MIN_SHEETS,
            "text": "data/open/text/ZL3b-n.txt, paragraph loci of the open sheets",
            "edge_link_by_junction": {k: f.result() for k, f in kinds.items()},
            "certain_minus_if_the_rule_were_equal": {k: f.result() for k, f in equal.items()},
            "edge_link_inside_line": {"plain EVA": {k: f.result() for k, f in raw.items()},
                                      "composite glyphs": {k: f.result() for k, f in joined.items()},
                                      "published": PUBLISHED},
            "bits_per_symbol": tables,
            "not_compared": "STRING, HABIT and self-citation are simulators without a normalised probability."}
    folder = ROOT / "results" / "g"
    folder.mkdir(parents=True, exist_ok=True)
    body = json.dumps(out, indent=1, allow_nan=False) + "\n"
    (folder / "numbers.json").write_text(body, encoding="utf-8", newline="\n")
    print(f"wrote {folder / 'numbers.json'}")
    return 0

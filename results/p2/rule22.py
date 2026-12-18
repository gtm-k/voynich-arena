"""The cost of scoring rule 2.2 on true keys: a recount of the evidence that the tuning of the rule left.

Files, all in results/p2:
rule22-evidence.json  the part of the evidence file of the tuning that the recount needs (the 760 true keys, and the 64
                      texts without meaning of the calibration and the check): for each, F, T under 2.1, T under 2.2,
                      the gains, the winner and the decision D under both rules; and what the file says about its fields
                      and the files that it was made with (hashes). The evidence file was made from generated texts and
                      the public corpora only. It has no path of a computer.
rule22.json           the decisions in a short form, made from rule22-evidence.json, and the replay of the 760 true
                      keys with the frozen judge of this repository (block "frozen_judge").
Two sets of counts follow. The historical ones are the decisions of the tuning. The frozen ones come from a replay: each
case is regenerated from its recorded seed and judged by arena/judge/rule.py as it is now. The two agree for Italian
and Latin (520 keys). They differ for three keys of German and abbreviated Latin. The language files of these two
were rebuilt after the tuning (the hashes in the pin of the evidence file do not match the files now), which may
explain the difference. The cause was not isolated: the generator and judge sources also differ from the pins.

The tuning is evidence only. SPEC 2.1 was the official rule when it ran. The owner chose rule 2.2 as official on
2026-12-17 05:33, after the results under both rules were known; the change of the code follows in phase 11.

Use, from the project folder:
    python -m results.p2.rule22                        print the tables, worked out from rule22.json
    python -m results.p2.rule22 --extract EVIDENCE.json   make rule22-evidence.json (the hash of the file is checked)
    python -m results.p2.rule22 --build                make rule22.json from rule22-evidence.json, with the replay
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STORED = HERE / "rule22.json"
EVIDENCE = HERE / "rule22-evidence.json"
SOURCE_SHA256 = "2733d086908fb4831ea8af87fbfdc9a6ab4201231aade2788876dbec36c694a8"
FIXED = "2026-12-17 01:06"
DESIGNED_BY = "gpt-6.3-astra"
ERRORS = (0.0, 0.05, 0.37, 0.56)
FAMILIES = ("simple", "homophonic", "verbose_hard", "verbose_free", "nomenclator")
LANGUAGES = ("german", "italian", "latin", "latin_abbr")
BATCHES = ("true_grid", "calibration", "negative_check")
GRID_COLUMNS = ["language", "family", "error", "seed", "layout", "d_2_2", "d_2_1"]
TEXT_COLUMNS = ["group", "seed", "layout", "winner_2_2", "d_2_2", "winner_2_1", "d_2_1"]
REPLAY_COLUMNS = ["d_2_2", "d_2_1"]
KEY_FIELDS = ("gb", "s21", "t", "t22", "ok", "fails")
VALUE_FIELDS = ("lang", "n", "f", "t", "t22", "gb", "s21", "ok", "fails")
ROW_FIELDS = ("group", "lang", "family", "layout", "err", "seed", "gb_winner", "gb_D", "s21_winner", "s21_D",
              "matched_D")
PIN_FILES = ("frozen.json", "config.json", "model.npz", "controls.npz")
# The fields of the evidence file that the key of the file names for each rule.
READING = {
    "gb_D": "D under rule 2.2. gb is the gain over the frequencies of the whole output, \"proposed 2.2\" in the key "
            "of the file; gb = F - T22 in every language result of the three batches kept here",
    "s21_D": "D under rule 2.1. s21 is F - T in 2.1 in the key of the file; s21 = F - T in every one of these results",
}
WHAT = ("Decisions D of rule 2.2 and of rule 2.1 on true keys and on texts without meaning, from the tuning of rule "
        "2.2. SPEC 2.1 was official when the tuning ran. The owner chose rule 2.2 as official on 2026-12-17 05:33, "
        "after the results under both rules were known; the change of the code follows in phase 11. Opinion of the "
        "other model: Astra designed the rule. A Codex session checked this recount on 2026-12-17. It agrees with both "
        "sets of counts (the decisions of the tuning and the replay). The cause of their difference is not shown.")


def _short(row: Mapping[str, Any]) -> dict[str, Any]:
    out = {k: row[k] for k in ROW_FIELDS if k in row}
    out["vals"] = [{k: v[k] for k in VALUE_FIELDS if k in v} for v in row["vals"]]
    return out


def check_gains(batches: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
    """gb must be F - T22 and s21 must be F - T in every language result. Raises ValueError if not."""
    for batch in BATCHES:
        values = [v for row in batches[batch] for v in row["vals"]]
        for name, other in (("gb", "t22"), ("s21", "t")):
            if any(abs(v[name] - (v["f"] - v[other])) > 1e-9 for v in values):
                raise ValueError(f"{name} is not F minus {other} in {batch}")


def extract_from(evidence: Mapping[str, Any], sha256: str) -> dict[str, Any]:
    """The part of an evidence file that is kept. Raises ValueError if its key does not say what the recount uses."""
    key = evidence["key"]
    if "2.2" not in key["gb"] or "2.1" not in key["s21"]:
        raise ValueError("the key of the evidence file does not name gb as 2.2 and s21 as 2.1")
    check_gains(evidence["batches"])
    return {
        "source": {"file": "evidence.json", "sha256": sha256, "fixed": FIXED, "designed_by": DESIGNED_BY,
                   "made_from": "generated texts and public corpora only"},
        "key_of_the_file": {k: key[k] for k in KEY_FIELDS if k in key},
        "pin": dict(evidence.get("pin", {})),
        "batches": {b: [_short(r) for r in evidence["batches"][b]] for b in BATCHES},
    }


def extract(path: Path) -> dict[str, Any]:
    """Read the evidence file, check its hash, and give the part that is kept."""
    raw = path.read_bytes()
    found = hashlib.sha256(raw).hexdigest()
    if found != SOURCE_SHA256:
        raise ValueError(f"this is not the evidence file: its SHA-256 is {found}")
    return extract_from(json.loads(raw), found)


def dump_evidence(data: Mapping[str, Any]) -> str:
    """The evidence extract, with one row on each line."""
    head = json.dumps({k: v for k, v in data.items() if k != "batches"}, indent=1, ensure_ascii=False)
    parts = []
    for name in BATCHES:
        rows = ",\n".join("  " + json.dumps(r, separators=(",", ":")) for r in data["batches"][name])
        parts.append(f' {json.dumps(name)}: [\n{rows}\n ]')
    return head[:-2] + ',\n "batches": {\n' + ",\n".join(parts) + "\n }\n}\n"


def _grid(row: Mapping[str, Any]) -> list[Any]:
    return [row["lang"], row["family"], row["err"], row["seed"], row["layout"], row["gb_D"], row["s21_D"]]


def _text(row: Mapping[str, Any]) -> list[Any]:
    return [row["group"], row["seed"], row["layout"], row["gb_winner"], row["gb_D"], row["s21_winner"], row["s21_D"]]


def make(kept: Mapping[str, Any]) -> dict[str, Any]:
    """The short form of the decisions, from the kept evidence."""
    batches = kept["batches"]
    return {
        "what": WHAT,
        "provenance": {**kept["source"], "key_of_the_file": kept["key_of_the_file"], "reading": READING},
        "true_grid": {"columns": GRID_COLUMNS, "rows": [_grid(r) for r in batches["true_grid"]]},
        "calibration": {"columns": TEXT_COLUMNS, "rows": [_text(r) for r in batches["calibration"]]},
        "negative_check": {"columns": TEXT_COLUMNS, "rows": [_text(r) for r in batches["negative_check"]]},
    }


def dump(data: Mapping[str, Any]) -> str:
    """The json, with one row on each line."""
    parts = []
    for name, value in data.items():
        if isinstance(value, dict) and "rows" in value:
            rows = ",\n".join("   " + json.dumps(r, separators=(",", ":")) for r in value["rows"])
            parts.append(f' {json.dumps(name)}: {{"columns": {json.dumps(value["columns"])}, "rows": [\n{rows}\n  ]}}')
        else:
            body = json.dumps(value, indent=1, ensure_ascii=False).replace("\n", "\n ")
            parts.append(f" {json.dumps(name)}: {body}")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def _replay_one(row: Mapping[str, Any]) -> list[bool]:
    """Make one true key again from its seed and judge it with the frozen judge: [D under 2.2, D under 2.1]."""
    import arena.lang as lang
    from arena.controls import make_control
    from arena.judge import rule
    control = make_control(row["family"], row["lang"], row["layout"], row["err"], row["seed"])
    model = lang.load(row["lang"])
    found = {by.name: bool(rule.single(control.key, control.unit.judged, model, by).d) for by in rule.RULES}
    return [found["2.2"], found["2.1"]]


def replay(rows: Sequence[Mapping[str, Any]], processes: int = 1) -> list[list[bool]]:
    """The frozen judge on each true key of the grid (rows of the evidence extract)."""
    if processes > 1:
        with multiprocessing.get_context("spawn").Pool(processes) as pool:
            return pool.map(_replay_one, rows, chunksize=8)
    return [_replay_one(r) for r in rows]


def pin_check(pin: Mapping[str, str]) -> dict[str, dict[str, bool]]:
    """For each language: does each file of data/corpora/<language> still have the hash that the tuning pinned?"""
    out: dict[str, dict[str, bool]] = {}
    for language in LANGUAGES:
        out[language] = {}
        for name in PIN_FILES:
            path = ROOT / "data" / "corpora" / language / name
            was = pin.get(f"data/corpora/{language}/{name}")
            if was is not None and path.is_file():
                out[language][name] = hashlib.sha256(path.read_bytes()).hexdigest() == was
    return out


def build(kept: Mapping[str, Any], processes: int = 6) -> dict[str, Any]:
    """rule22.json: the decisions, and the replay with the frozen judge of this repository."""
    data = make(kept)
    data["frozen_judge"] = {"columns": REPLAY_COLUMNS, "rows": replay(kept["batches"]["true_grid"], processes)}
    data["pin_check"] = pin_check(kept["pin"])
    return data


def read(path: Path = STORED) -> dict[str, Any]:
    return dict(json.loads(path.read_text(encoding="utf-8")))


def rows_of(data: Mapping[str, Any], name: str) -> list[dict[str, Any]]:
    block = data[name]
    return [dict(zip(block["columns"], row, strict=True)) for row in block["rows"]]


def grid_rows(data: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The true keys, each with the decisions of the tuning and, if the replay is stored, those of the frozen judge."""
    grid = rows_of(data, "true_grid")
    if "frozen_judge" in data:
        for row, now in zip(grid, rows_of(data, "frozen_judge"), strict=True):
            row.update({"now_2_2": now["d_2_2"], "now_2_1": now["d_2_1"]})
    return grid


def by_error(data: Mapping[str, Any]) -> dict[float, dict[str, int]]:
    """For each copying error: true keys, and accepted under rule 2.2 and rule 2.1 (the tuning), and "2.2 now" and
    "2.1 now" (the frozen judge, if the replay is stored)."""
    out = {e: {"keys": 0, "2.2": 0, "2.1": 0, "2.2 now": 0, "2.1 now": 0} for e in ERRORS}
    for r in grid_rows(data):
        c = out[r["error"]]
        c["keys"] += 1
        c["2.2"] += bool(r["d_2_2"])
        c["2.1"] += bool(r["d_2_1"])
        c["2.2 now"] += bool(r.get("now_2_2"))
        c["2.1 now"] += bool(r.get("now_2_1"))
    return out


def by_family(data: Mapping[str, Any], rule: str) -> dict[str, dict[float, tuple[int, int]]]:
    """For each family and error: (accepted, keys) under the rule "2.2" or "2.1" (the tuning)."""
    return _split(data, "family", FAMILIES, "d_2_2" if rule == "2.2" else "d_2_1")


def by_language(data: Mapping[str, Any], rule: str) -> dict[str, dict[float, tuple[int, int]]]:
    """For each language and error: (accepted, keys) under the rule "2.2" or "2.1" (the tuning)."""
    return _split(data, "language", LANGUAGES, "d_2_2" if rule == "2.2" else "d_2_1")


Split = dict[str, dict[float, tuple[int, int]]]


def _split(data: Mapping[str, Any], field: str, names: Sequence[str], column: str) -> Split:
    seen: Counter[tuple[str, float]] = Counter()
    kept: Counter[tuple[str, float]] = Counter()
    for r in grid_rows(data):
        seen[r[field], r["error"]] += 1
        kept[r[field], r["error"]] += bool(r[column])
    return {n: {e: (kept[n, e], seen[n, e]) for e in ERRORS} for n in names}


def differing_keys(data: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The true keys on which the tuning and the frozen judge decide differently."""
    if "frozen_judge" not in data:
        return []
    return [r for r in grid_rows(data) if (r["d_2_2"], r["d_2_1"]) != (r["now_2_2"], r["now_2_1"])]


def texts(data: Mapping[str, Any]) -> dict[str, dict[str, int]]:
    """For the 64 texts without meaning of the calibration and the check: how many pass D under each rule."""
    out: dict[str, dict[str, int]] = {}
    for name in ("calibration", "negative_check"):
        rows = rows_of(data, name)
        out[name] = {"texts": len(rows), "2.2": sum(bool(r["d_2_2"]) for r in rows),
                     "2.1": sum(bool(r["d_2_1"]) for r in rows)}
    return out


def _table(title: str, split: Mapping[str, Mapping[float, tuple[int, int]]], head: str) -> list[str]:
    out = ["", title, f"{head:<17} " + "".join(f"{100 * e:>9.0f}%" for e in ERRORS)]
    for name, row in split.items():
        out.append(f"{name:<17} " + "".join(f"{f'{a}/{n}':>10}" for a, n in row.values()))
    return out


def render(data: Mapping[str, Any]) -> str:
    out = ["True keys accepted by D (760 keys; the true key is sent in alone)", "",
           "by copying error      keys   rule 2.2   rule 2.1   (frozen judge now: 2.2, 2.1)"]
    for e, c in by_error(data).items():
        out.append(f"{100 * e:>8.0f}% of words {c['keys']:>6} {c['2.2']:>10} {c['2.1']:>10}"
                   f"   {c['2.2 now']:>10} {c['2.1 now']:>6}")
    for rule in ("2.2", "2.1"):
        out += _table(f"by family, rule {rule} (accepted of keys, tuning)", by_family(data, rule), "family")
    for rule in ("2.2", "2.1"):
        out += _table(f"by language, rule {rule} (accepted of keys, tuning)", by_language(data, rule), "language")
    out += ["", "Keys on which the frozen judge decides differently from the tuning:"]
    for r in differing_keys(data):
        out.append(f"  {r['language']} {r['family']} error {r['error']} seed {r['seed']} layout {r['layout']}: "
                   f"tuning 2.2 {r['d_2_2']}, 2.1 {r['d_2_1']}; now 2.2 {r['now_2_2']}, 2.1 {r['now_2_1']}")
    out += ["", "Texts without meaning that pass D (twin, Markov, copying, scrambled)"]
    for name, c in texts(data).items():
        out.append(f"{name:<15} {c['texts']} texts: rule 2.2 {c['2.2']}, rule 2.1 {c['2.1']}")
    p = data["provenance"]
    return "\n".join(out + ["", f"Source: {p['file']}, SHA-256 {p['sha256']}, fixed {p['fixed']}, designed by "
                                 f"{p['designed_by']}"])


def main(argv: Sequence[str]) -> int:
    if argv[:1] == ["--extract"] and len(argv) == 2:
        EVIDENCE.write_text(dump_evidence(extract(Path(argv[1]))), encoding="utf-8", newline="\n")
    elif argv == ["--build"]:
        kept = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        STORED.write_text(dump(build(kept)), encoding="utf-8", newline="\n")
    elif argv:
        print(__doc__, file=sys.stderr)
        return 2
    print(render(read()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

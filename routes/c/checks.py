"""Two numbers of results/c/findings.md that were first worked out by scripts outside the repository.

hebrew_56    The solver key of route C has, besides the letters, one unit of position "word" for each slip of a code
             that it found (428 in each of the 20 stored control keys of nomenclator-hebrew-56; the keys that it
             gave for the manuscript texts have fewer). Without these units, how many of the 20 controls are still read?
             Each stored key is judged again, under both rules, from the stored inputs, which are checked against their
             hashes first. Rules are listed by name, so the order of rule.RULES does not change the json.
             Nothing is searched: only the stored runs are read.
t_without    T of the language model for 1,000 / 2,000 / 4,000 / 8,000 letters, when the blocks of 2,000 letters of the
             calibration works that share a passage with the model works are left out (the blocks that
             arena.lang.overlap finds), minus the frozen T. The calibration works are cut into blocks from their start,
             the blocks found are dropped, and the rest of each work is joined. The passages are drawn again with
             the seed of arena.lang.build. With no block removed the result is the frozen T exactly; the json says so.
             This needs the raw works (data/corpora/raw, not in git; the Arabic ones are CC BY-NC-SA).

Use, from the project folder:
    python -m routes.c.checks [--extra CHECKOUT] [--check]
CHECKOUT is a checkout that has data/corpora/raw and the frozen files of Hebrew and Arabic. Without it, or when
the raw works are not there, the rows of t_without are kept from results/c/checks.json.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

import arena.lang as lang
from arena.core.files import sha256
from arena.judge import records, rule
from arena.judge.cell import cell_from, final_jobs
from arena.judge.status import CONTROL
from arena.lang import build, overlap
from arena.lang.fold import Folding
from arena.lang.model import LetterModel, indices, ngram_counts

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = ROOT / "results" / "c"
OUT = RESULTS / "checks.json"
HEBREW_56_RUN = "20261217T093610Z-nomenclator-hebrew-56-9dde"     # the one final run of the cell nomenclator-hebrew-56
LANGUAGES = ("hebrew", "arabic")


def without_slip_units(keys: dict[str, Any]) -> dict[str, Any]:
    """The keys without their units of position "word", which are the slips of codes that the solver added."""
    out = copy.deepcopy(keys)
    for key in out.values():
        key["units"] = [u for u in key["units"] if u["pos"] != "word"]
    return out


def read_count(keys_of: Sequence[tuple[dict[str, Any], Sequence[Any], str]], models: list[Any], model: Any,
               by: rule.Rule) -> dict[str, int]:
    """Controls with D true, and controls read, for (keys, lines, plain) of each control. A key that is invalid is not
    a miss: it raises an error."""
    d = read = 0
    for keys, lines, plain in keys_of:
        verdict = rule.ranked(keys, lines, models, by)
        if not verdict.valid:
            raise ValueError(f"rule {by.name}: a key is invalid: {'; '.join(verdict.faults[:2])}")
        d += bool(verdict.d)
        read += bool(rule.is_read(verdict, keys, lines, model, plain))
    return {"D": d, "read": read}


def load_controls(folder: Path, limit: int | None = None) -> tuple[Any, list[Any], list[Any], list[int]]:
    """The cell of a final run, and for each control (up to limit) the stored keys, the keys without their slip units
    and the plain text, each with the lines of the judged part. Every record is checked as the judge checks it: the
    seed and the role follow from the salt, and the input and the keys match their hashes."""
    run = records.read(folder / "run.json")
    cell = cell_from(run["cell"])
    stored: list[Any] = []
    cut: list[Any] = []
    removed: list[int] = []
    for job in final_jobs(cell, run["salt"]):
        if job.group != CONTROL or (limit is not None and len(stored) == limit):
            continue
        got, given = (records.read(folder / x / f"{job.id}.json") for x in ("runs", "inputs"))
        if why := records._fault(job, given, got):
            raise ValueError(f"{folder.name} {job.id}: {why}")
        if got["outcome"] != "done":
            raise ValueError(f"{folder.name} {job.id}: the run is not done")
        lines, plain = records.unpack(given["judged"]), "".join(given["plain"])
        short = without_slip_units(got["keys"])
        stored.append((got["keys"], lines, plain))
        cut.append((short, lines, plain))
        removed.append(len(got["keys"][cell.language]["units"]) - len(short[cell.language]["units"]))
    return cell, stored, cut, removed


def by_rule(stored: Sequence[Any], cut: Sequence[Any], models: list[Any], model: Any) -> dict[str, Any]:
    """The counts under each rule, always in the order of the names of the rules (so that the order of rule.RULES
    cannot change the json)."""
    found = {by.name: by for by in rule.RULES}
    return {name: {"stored_keys": read_count(stored, models, model, found[name]),
                   "without_slip_units": read_count(cut, models, model, found[name])}
            for name in sorted(found)}


def hebrew_56(folder: Path | None = None) -> dict[str, Any]:
    folder = folder or RESULTS / HEBREW_56_RUN
    cell, stored, cut, removed = load_controls(folder)
    models, model = [lang.load(x) for x in cell.languages], lang.load(cell.language)
    return {"cell": cell.name, "run": folder.name, "controls": len(stored),
            "units_removed_from_each_control_key": [min(removed), max(removed)],
            "by_rule": by_rule(stored, cut, models, model),
            "repeatable_in_a_clean_clone": True}


def without_blocks(text: str, blocks: set[int]) -> str:
    """The text with the blocks of overlap.BLOCK letters (counted from its start) that are in blocks left out."""
    size = overlap.BLOCK
    return "".join(text[i:i + size] for i in range(0, len(text), size) if i // size not in blocks)


def t_without(name: str, root: Path) -> dict[str, Any]:
    """T of one language without its overlapping calibration blocks. root has data/corpora with raw and frozen.json."""
    folder = root / "data" / "corpora"
    config = json.loads((folder / name / "config.json").read_text(encoding="utf-8"))
    frozen = json.loads((folder / name / "frozen.json").read_text(encoding="utf-8"))
    build.check_works(config["works"])
    folding = Folding.from_config(config)
    words: dict[str, dict[str, list[str]]] = {role: {} for role in ("model", "calibration")}
    for role, found in words.items():           # the controls are not needed here, and a changed file still raises
        for w in config["works"][role]:
            found.setdefault(w["work"], []).extend(build.read_work(folder / "raw", w, folding))
    alphabet, size = config["alphabet"], len(config["alphabet"])
    streams = [indices("".join(w), alphabet) for w in words["model"].values()]
    codes, counts = ngram_counts(streams, size)
    letters = np.bincount(np.concatenate(streams), minlength=size)
    model = LetterModel(name, alphabet, build.frequent_words(list(words["model"].values())), {}, codes, counts)
    freq = letters / letters.sum()
    known, works, left, report = np.concatenate(streams), {}, {}, []
    for work, w in words["calibration"].items():
        text = "".join(w)
        blocks = {b for b, _, _ in overlap.shared_passages(indices(text, alphabet), known, size)}
        works[work], left[work] = text, without_blocks(text, blocks)
        report.append({"work": work, "letters": len(text), "blocks_removed": len(blocks),
                       "letters_left": len(left[work])})
    same = build.limits(model, list(works.values()), freq)
    less = build.limits(model, list(left.values()), freq)
    frozen_t = {int(k): v for k, v in frozen["T"].items()}
    return {"language": name,
            "frozen_T": {str(n): frozen_t[n] for n in build.LENGTHS},
            "T_with_nothing_removed_equals_frozen": same == frozen_t,
            "T_without_blocks": {str(n): less[n] for n in build.LENGTHS},
            "difference": {str(n): round(less[n] - frozen_t[n], 3) for n in build.LENGTHS},
            "calibration_works": report,
            "raw_files_sha256": {w["path"]: w["sha256"] for r in ("model", "calibration") for w in config["works"][r]},
            "config_sha256": sha256(folder / name / "config.json"),
            "repeatable_in_a_clean_clone": False}


def available(root: Path, name: str) -> bool:
    """Has this checkout what the calculation needs for the language: the config, the frozen file, and the raw file
    of every model work and every calibration work?"""
    folder = root / "data" / "corpora"
    if not (folder / name / "config.json").is_file() or not (folder / name / "frozen.json").is_file():
        return False
    config = json.loads((folder / name / "config.json").read_text(encoding="utf-8"))
    return all((folder / "raw" / w["path"] / "clean.txt").is_file()
               for role in ("model", "calibration") for w in config["works"][role])


def root_for(name: str, roots: Sequence[Path | None]) -> Path | None:
    """The first checkout of the list that has what the language needs."""
    return next((r for r in roots if r is not None and available(r, name)), None)


def compute(extra: Path | None, old: dict[str, Any]) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    for name in LANGUAGES:
        if (root := root_for(name, (extra, ROOT))) is not None:
            rows[name] = t_without(name, root)
        elif name in old.get("t_without", {}):
            rows[name] = old["t_without"][name]
            print(f"{name}: kept from the stored json", file=sys.stderr)
        else:
            raise FileNotFoundError(f"no raw works for {name}, and no stored row")
    return {
        "what": "Two checks of results/c/findings.md, worked out from the stored runs and the raw works. "
                "Made by routes/c/checks.py.",
        "hebrew_56": hebrew_56(),
        "t_without": rows,
        "t_without_note": "The raw works are not in git and the Arabic ones are CC BY-NC-SA, so a clean clone keeps "
                          "these rows from the json and cannot repeat them.",
    }


def main(argv: Sequence[str]) -> int:
    ask = argparse.ArgumentParser()
    ask.add_argument("--extra", type=Path)
    ask.add_argument("--check", action="store_true")
    args = ask.parse_args(argv)
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {}
    text = json.dumps(compute(args.extra, old), indent=1, ensure_ascii=False) + "\n"
    if args.check:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print("the json is the same" if same else "the json differs")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

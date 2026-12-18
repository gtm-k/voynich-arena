"""What each final status of this route does not say. Phase 10 must print print_beside_status beside each status.

    python -m routes.b.limits

The arena's status table is the same for every route, so its sentence "not detected; this solver reads 20 of 20 such
ciphers" cannot say that the string list fits too little of the manuscript. This module counts that, from the stored
keys of the manuscript runs: the share of glyphs that stand in words which the units of the key can make. It counts
glyphs only. It turns nothing into letters and loads no language model. Writes results/b/limits.json, one entry for
each final run that was started. A run that stopped or is incomplete says so, and its manuscript texts are counted only
when the runner has logged it as complete and both have a key for every language.
"""
from __future__ import annotations

import json
from collections.abc import Container, Sequence
from pathlib import Path
from typing import Any, cast

from arena.core.files import write_text
from arena.judge import records
from arena.judge.keys import faults as key_faults
from arena.judge.status import LAYOUTS, MANUSCRIPT
from arena.lang import language
from arena.types import LangModel
from routes.b import sources
from routes.b.cipher import KNOWN
from routes.b.coverage import judged_words, words_of
from routes.b.tables import grammar

RESULTS = Path(__file__).resolve().parents[2] / "results" / "b"
INVENTORY = 414         # rows of the published list
GIVEN = [
    "the list of the published table, 414 rows",
    "the role and the sub-table of each string (18 groups of 23)",
    "the set of written words that these strings can make, and how the judge cuts each one",
    "no letter of the alphabet has two strings in one group; strings left over have none",
    "the two whole-word rows dar share one letter; dar as a prefix and dar as a suffix are assigned apart from them "
    "and from each other; when letters are fewer than strings, each of the three can be without a letter",
    "the share of one-letter words (17 of 36) and the card weights of the sub-tables, the same constants as in the "
    "generator of the controls",
    "written spaces that are all kept",
]
MODELS = "a letter model of each language searched, one of them the language of the controls"
LETTERS = "the published letter of each string, and the alphabet of each language searched; no letter model is used"
HIDDEN = ["the letters of the strings", "the row order of the published file",
          "which sign of the text is which glyph of the list"]
KNOWN_NOTE = ("A reference, not the result of a solver. The decoder holds the published letters; only the signs are "
              "searched. The 20 controls share one key, so they are 20 texts and not 20 ciphers.")


def finals(results: Path = RESULTS) -> list[str]:
    """The folder names of all final runs that the log says were started, also stopped ones."""
    lines = (results / "final_runs.jsonl").read_text(encoding="utf-8").splitlines()
    return [x["run"] for x in map(json.loads, lines) if x["event"] == "started"]


def fitting(words: Sequence[str], fits: Container[str]) -> tuple[int, int]:
    """Glyphs in the words that fit, and all glyphs."""
    return sum(len(w) for w in words if w in fits), sum(map(len, words))


def enough(used: int, of: int) -> bool:
    """Condition 2 of D, in whole numbers as the judge compares it. A rounded share never decides."""
    return of > 0 and 100 * used >= 95 * of


def share(counts: tuple[int, int]) -> float:
    """For display only."""
    return round(counts[0] / counts[1], 4)


def errors_text(error: float) -> str:
    if error == 0:
        return "no copying errors in the controls"
    return f"copying errors in {100 * error:g}% of the written words of the controls; the solver is not told"


def words_of_key(key: dict[str, Any]) -> frozenset[str]:
    """Every written word that the units of a key of this route can make."""
    by_pos: dict[str, list[str]] = {"word": [], "start": [], "end": []}
    for u in key["units"]:
        by_pos[u["pos"]].append(u["glyphs"])            # another "pos" is an error: this route has none
    return frozenset(by_pos["word"]) | {a + b for a in by_pos["start"] for b in by_pos["end"]}


def useless(record: dict[str, Any], languages: Sequence[str]) -> str:
    """Why a record gives no usable key for every language, by the judge's own check of keys; empty when it does."""
    if record.get("outcome") != "done":
        return "no result"
    keys = record.get("keys")
    if not isinstance(keys, dict):
        return "there are no keys"
    for name in languages:
        if name not in keys:
            return f"{name}: there is no key"
        if found := key_faults(keys[name], cast(LangModel, language(name))):      # it needs no letter model
            return f"{name}: {found[0]}"
    return ""


def _faults(folder: Path, run: dict[str, Any]) -> list[str]:
    """Why the run is not whole; empty when it is."""
    stored = {j.id: records.record_of(folder / "runs" / f"{j.id}.json") for j in records.jobs_of(run)}
    out = [] if records.complete(folder) else ["the runner has not logged it as complete"]
    if bad := sum(x.get("outcome") != "done" for x in stored.values()):
        out.append(f"{bad} of {len(stored)} runs have no result")
    return out + [f"{name} is recorded as done, but {why}" for name, x in sorted(stored.items())
                  if x.get("outcome") == "done" and (why := useless(x, run["cell"]["languages"]))]


def manuscript_keys(folder: Path, run: dict[str, Any]) -> dict[str, dict[str, Any]] | None:
    """Layout -> language -> key. None unless the run is complete and both layouts have a usable key for every
    language."""
    if not records.complete(folder):
        return None
    out = {}
    for job in records.jobs_of(run):
        if job.group == MANUSCRIPT:
            got = records.record_of(folder / "runs" / f"{job.id}.json")
            if useless(got, run["cell"]["languages"]):
                return None
            out[job.layout] = got["keys"]
    return out if set(out) == set(LAYOUTS) else None


def _ceiling(by_layout: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], str]:
    """The counts for both texts, and the sentence for the report (empty when D was possible)."""
    texts, counts = {}, []
    for layout, keys in sorted(by_layout.items()):
        unit = sources.manuscript_unit(layout)
        whole, judged = words_of(unit), judged_words(unit)
        used = {name: fitting(judged, words_of_key(key)) for name, key in keys.items()}
        counts += list(used.values())
        texts[layout] = {
            "judged_glyphs": sum(map(len, judged)),
            "dictionary_judged": share(fitting(judged, grammar().reading)),
            "dictionary_whole": share(fitting(whole, grammar().reading)),
            "encoder_may_write_judged": share(fitting(judged, grammar().legal)),
            "encoder_may_write_whole": share(fitting(whole, grammar().legal)),
            "units_in_key": {name: len(key["units"]) for name, key in keys.items()},
            "consumed_judged_glyphs": {name: n for name, (n, _) in used.items()},
            "consumed_judged": {name: share(x) for name, x in used.items()}}
    possible, most = any(enough(*x) for x in counts), max(map(share, counts))
    note = "" if possible else (f"On the manuscript the keys use at most {100 * most:.1f}% of the judged glyphs, and D "
                                "needs 95%. So D could not be true, whatever letters the strings have.")
    return {"share_of_glyphs_by_text": texts, "most_consumed": most, "d_could_be_true": possible}, note


def entry(folder: Path) -> dict[str, Any]:
    run = records.record_of(folder / "run.json")
    if not run:
        text = "Incomplete run: its run.json is missing or damaged. Nothing is said about the manuscript."
        return {"cell": None, "state": "incomplete", "ceiling": None, "print_beside_status": text}
    cell, faults, keys = run["cell"], _faults(folder, run), manuscript_keys(folder, run)
    known = cell["family"] == KNOWN
    ceiling, note = _ceiling(keys) if keys else (None, "Not every manuscript text has a usable key, so nothing is said "
                                                       "about the share of its glyphs or about D.")
    start = [f"Incomplete run: {'; '.join(faults)}."] if faults else []
    return {
        "cell": cell["name"],
        "state": "incomplete" if faults else "complete",
        "inventory": f"A key can use the {INVENTORY} published rows only. The two whole-word rows dar give one unit "
                     "when they have a letter. A row without a letter gives none.",
        "needed_percent_of_judged_glyphs": 95,
        "ceiling": ceiling,
        "reference_only": known,
        "given": [*GIVEN, errors_text(cell["error"]), LETTERS if known else MODELS],
        "not_given": HIDDEN[2:] if known else HIDDEN,
        "print_beside_status": " ".join(x for x in (*start, KNOWN_NOTE if known else "", note) if x),
    }


def limits(results: Path = RESULTS) -> dict[str, Any]:
    return {name: entry(results / name) for name in finals(results)}


def main() -> None:
    text = json.dumps(limits(), indent=1) + "\n"
    write_text(RESULTS / "limits.json", text)
    print(text)


if __name__ == "__main__":
    main()

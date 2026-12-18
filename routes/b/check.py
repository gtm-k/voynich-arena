"""Check of the claim that random tables can be solved when the string list is given. No manuscript text is used.

    python -m routes.b.check [WORKERS]

Every text is made here from new tuning seeds. Two layers stand apart: "glyphs given" tells the solver which sign is
which glyph of the list (the setting of the prototype), "signs hidden" is what the arena does. A trial has one passage
and one set of tables, used three times: "real" plaintext; "shuffled", its letters in random order; and "wrong
language", the same written text as "real", searched with the model of the other language. The solver's key is written
out and the arena's decoder applies it to the judged part, as in a run. The number is the edit distance to the true
letters as a share of their number. The judge's rule D is not applied. Writes results/b/claim.json.
"""
from __future__ import annotations

import json
import multiprocessing
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

from arena.controls.draw import plaintext, stream
from arena.controls.make import word_counts
from arena.core.files import write_text
from arena.judge import rule
from arena.judge.disguise import disguise, restore
from arena.judge.keys import parse
from arena.types import KeyJson, LangModel, Line
from routes.b import sources
from routes.b.align import align, signs_of
from routes.b.cipher import RANDOM, Tables, draw_tables, encipher
from routes.b.key import export
from routes.b.search import full_score
from routes.b.solver import letters_for, to_ids
from routes.b.tables import grammar

SEEDS = range(501, 511)
SIGN_STARTS = 10
SETTINGS = {"starts": 8, "trials": [70000, 60000, 50000], "sign_starts": SIGN_STARTS}
OTHER = {"latin": "italian", "italian": "latin"}
OUT = Path(__file__).resolve().parents[2] / "results" / "b" / "claim.json"


def made(language: str, layout: str, seed: int) -> dict[str, tuple[list[Line], list[str], Tables]]:
    """The pair of a trial: written lines, plain letters of each line and the tables, for "real" and "shuffled".

    Both use the same tables. The shuffled text has the letters that the real text used, in random order. Deals that
    must be repeated differ, so it can use a few letters more or fewer; further ones come from the same passage.
    """
    rng = stream("route b check", language, layout, seed)
    counts = word_counts(sources.manuscript_unit(layout))
    tables = draw_tables(RANDOM, language, sources.load(language).alphabet, rng)
    passage = "".join(plaintext(language, sum(counts), rng))
    out = {}
    for text in ("real", "shuffled"):
        written, plain = encipher(tables, passage, counts, stream("route b check", "deal", language, layout, seed))
        out[text] = ([Line("-", "-", tuple(x)) for x in written], plain, tables)
        used = sum(map(len, plain))
        passage = "".join(rng.permutation(list(passage[:used]))) + passage[used:]
    return out


def seeds(language: str, layout: str, seed: int) -> tuple[int, int]:
    """One for the disguise and one for the solver. The solver never gets the first."""
    a, b = (int(stream("route b check", x, language, layout, seed).integers(2**32)) for x in ("signs", "solver"))
    return a, b


def judged_text(key: KeyJson, model: LangModel, lines: list[Line]) -> str:
    """What the judge makes of the judged part. The key is on the original signs."""
    return rule.decode(parse(key, model), lines).text      # type: ignore[attr-defined]


def one(job: tuple[str, str, int, str]) -> dict[str, Any]:
    language, layout, seed, text = job
    lines, plain, tables = made(language, layout, seed)["shuffled" if text == "shuffled" else "real"]
    n = len(sources.manuscript_unit(layout).solving)
    true, (sign_seed, solver_seed) = "".join(plain[n:]), seeds(language, layout, seed)
    seen, back = disguise(lines[:n], sign_seed)
    model = sources.load(language)
    searched = sources.load(OTHER[language]) if text == "wrong language" else model
    ids = to_ids(lines[:n], {g: g for g in grammar().glyphs})
    out: dict[str, Any] = {"language": language, "layout": layout, "seed": seed, "text": text,
                           "solving_letters": len("".join(plain[:n])), "judged_letters": len(true),
                           "strings_seen": len(np.unique(ids))}
    if searched is model:
        truth, a = np.array([*tables.letters, len(model.alphabet)], dtype=np.int32), len(model.alphabet) + 1
        out["true_key_score"] = full_score(ids, truth, np.asarray(model.table()).ravel(), a, 5) / len(ids)
    for layer in ("glyphs given", "signs hidden"):
        begin = time.perf_counter()
        found = back if layer == "glyphs given" else align([x.words for x in seen], solver_seed, SIGN_STARTS)
        score, letters = letters_for(seen, searched, solver_seed, SETTINGS, found)
        key = restore(export(letters, searched.alphabet, searched.name, signs_of(found)), back)
        seconds = round(time.perf_counter() - begin, 2)
        edits = rule.edit_distance(judged_text(key, searched, lines[n:]), true)
        out[layer] = {"score": score / len(ids), "seconds": seconds, "edits": edits, "edit_share": edits / len(true),
                      "signs_wrong": sum(found[s] != back[s] for s in back)}
    return out


def main(workers: int) -> None:
    jobs = [(language, layout, seed, text) for text in ("real", "shuffled", "wrong language") for language in OTHER
            for layout in "AB" for seed in SEEDS]
    with multiprocessing.get_context("spawn").Pool(workers) as pool:
        rows = pool.map(one, jobs, chunksize=2)
    write_text(OUT, json.dumps({"settings": SETTINGS, "rows": rows}, indent=1) + "\n")
    for text in ("real", "shuffled", "wrong language"):
        for language in OTHER:
            for layer in ("glyphs given", "signs hidden"):
                got = [r[layer]["edit_share"] for r in rows if (r["text"], r["language"]) == (text, language)]
                time_s = max(r[layer]["seconds"] for r in rows if (r["text"], r["language"]) == (text, language))
                print(f"{text:15} {language:8} {layer:13} edit share {min(got):.4f} to {max(got):.4f}, "
                      f"middle {float(np.median(got)):.4f}, {len(got)} texts, at most {time_s:.1f} s")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 6)

"""One serial run. Keep every draw, including the reasons for missing comparisons."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from dataclasses import asdict
from pathlib import Path

from routes.i.checks import Record, code_hash, encode, require_checks, scores
from routes.i.families import DRAWS, FAMILIES, NATIVE, Unavailable, draw, learn
from routes.i.lines import EXPECTED, FORMS, ROOT, Part, Text, counts, layout
from routes.i.report import comparisons, findings
from routes.i.score import RESAMPLES, bootstrap, measure

FOLDER = ROOT / "results/i"
BASE = {"A": 10000, "B": 20000}
BOOT = {"A": 30001, "B": 30002}


def describe(text: Text, bootstrap_seed: int | None = None) -> Record:
    result = measure(text)
    record: Record = dict(m=result.model.m, scores=scores(result))
    for name, lines in (("fit", text.fit), ("validation", text.validation)):
        record[name] = dict(counts=counts(lines), lengths=[len(x.glyphs) for x in lines])
    if bootstrap_seed is not None:
        intervals = bootstrap(result, bootstrap_seed)
        record["intervals"] = {c: {k: asdict(v) for k, v in row.items()} for c, row in intervals.items()}
    return record


def families(s: str, original: Text) -> Iterator[Record]:
    training = learn(original.fit)
    for index, family in enumerate(FAMILIES):
        inputs = FORMS if family == "shuffled" else ("raw",)
        for form in inputs:
            source = original.form(form)
            for number in range(1, DRAWS + 1):
                seed = BASE[s] + 100 * index + number + (1000 if form == "composite" else 0)
                info = dict(stratum=s, family=family, draw=number, seed=seed)
                outputs = ("native",) if family in NATIVE else (form,) if family == "shuffled" else FORMS
                try:
                    made = draw(family, source, training, seed)
                except Unavailable as exc:
                    for out in outputs:
                        yield dict(**info, form=out, missing=str(exc))
                    continue
                for out in outputs:
                    text = made.text if family == "shuffled" else made.text.form(out)
                    yield dict(**info, form=out, source_start=made.start, **describe(text))
        print(f"{s} {family} finished", flush=True)


def places(lines: Part) -> Record:
    return dict(lines=len(lines), sheets=list(dict.fromkeys(x.sheet for x in lines)),
                pages=list(dict.fromkeys(x.page for x in lines)))


def execute(folder: Path = FOLDER) -> None:
    checks_path = folder / "checks.json"
    require_checks(checks_path)
    if not (folder / "README.md").is_file():
        raise ValueError("record the choices and seeds before scoring")
    if any((folder / name).exists() for name in ("draws.jsonl", "summary.json", "findings.md")):
        raise ValueError("Route I output exists. Keep it and reproduce in a clean copy.")
    source = layout()
    paths = ["data/open/text/ZL3b-n.txt", "data/sheets.csv", "routes/b/naibbe_tables.csv",
             *(f"data/corpora/{lang}/{file}" for lang in ("latin", "italian")
               for file in ("controls.npz", "frozen.json"))]
    summary: Record = dict(code_sha256=code_hash(), checks_sha256=hashlib.sha256(checks_path.read_bytes()).hexdigest(),
                           input_sha256={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths},
                           resamples=RESAMPLES, strata={})
    with (folder / "draws.jsonl").open("x", encoding="utf-8", newline="\n") as log:
        for s in EXPECTED:
            text = source[s]
            draws = []
            for record in families(s, text):
                log.write(json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n")
                log.flush()
                draws.append(record)
            manuscript = {form: describe(text.form(form), BOOT[s]) for form in FORMS}
            summary["strata"][s] = dict(fit=places(text.fit), validation=places(text.validation),
                                        bootstrap_seed=BOOT[s], manuscript=manuscript,
                                        comparisons=comparisons(manuscript, draws))
    summary["draws_sha256"] = hashlib.sha256((folder / "draws.jsonl").read_bytes()).hexdigest()
    (folder / "summary.json").write_text(encode(summary), encoding="utf-8", newline="\n")
    (folder / "findings.md").write_text(findings(summary), encoding="utf-8", newline="\n")

"""The share of coded words that the solver of route C gets right on its controls: the numbers of the table
"The key on the controls" in results/c/findings.md, worked out again from the stored final runs.

For each control of a final run the control is made again from the cell and the seed of its job. The stored input
holds a hash, and the made control must match it, so the plain words and the written words are the ones of the run.
The keys are the solver keys in runs/, for the language of the controls. Only the judged part is counted.

Columns, as means over the controls of a cell (each control counts once):
  letters    of the glyphs of the judged text (as written, with the copying errors, and with the glyphs of the
             codes), the share that the units of the solver key read as the letter of the true key. A glyph that no
             unit covers counts as wrong. A glyph that is also a one-glyph code of the solver key is read by its unit.
  all        of the plain words that have a code in the true key, the share whose written form (damaged or not)
             the solver key reads as that word.
  matching   of the written words that are, after the copying errors, the string of a true code, the share that the
             solver key reads as the word of that code.
  edit       edit distance between the text that the solver key makes of the judged part and the plain text, divided
             by the length of the plain text.
Cells without codes have no "all" and no "matching".

The four Arabic cells have no inputs and runs in git (the texts are CC BY-NC-SA). They can be worked out on a
computer that has them: give the folder of such a checkout with --extra. Without it their rows are kept from the
json that is already there. Their rows say "repeatable_in_a_clean_clone": false.

Use, from the project folder: python -m routes.c.coded_words [--extra FOLDER] [--check]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import arena.lang as lang
from arena.controls.ciphers import Cipher, draw_cipher
from arena.controls.draw import copying_error, plaintext, stream
from arena.controls.make import encipher, make_control, word_counts
from arena.core.units import manuscript_unit
from arena.judge import records
from arena.judge.cell import Cell, cell_from, final_jobs
from arena.judge.decode import decode
from arena.judge.keys import Key, parse
from arena.judge.rule import edit_distance
from arena.judge.status import CONTROL
from arena.types import LangModel, Line

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "results" / "c"
OUT = RESULTS / "coded_words.json"
NO_FILES = (
    "The inputs and runs of the Arabic cells are not in git (the Arabic texts are CC BY-NC-SA), and neither are the "
    "Arabic model and control files. A clean clone keeps these rows from the stored json and cannot repeat them.")


@dataclass(frozen=True)
class Made:
    """What one control holds, for the judged part: plain words, and the written words after the errors."""
    cipher: Cipher
    plain: tuple[str, ...]
    damaged: tuple[str, ...]
    lines: tuple[Line, ...]


def remake(cell: Cell, layout: str, seed: int) -> Made:
    """The control of a job with its words. This repeats arena.controls.make.make_control step by step; the caller
    checks it against make_control."""
    rng = stream("control", cell.family, cell.language, layout, f"{cell.error:g}", seed)
    unit = manuscript_unit(layout)
    cipher = draw_cipher(cell.family, lang.language(cell.language), rng)
    words = plaintext(cell.language, sum(word_counts(unit)), rng)
    written, _ = encipher(cipher, words, unit, rng)
    lines = copying_error(written, cell.error, cipher.glyphs, rng)
    solving, judged = len(unit.solving), unit.judged
    first = sum(len(x.words) for x in unit.solving)
    cut = [len(x) for x in written[:solving]]
    assert sum(cut) == first
    bad = [w for row in lines[solving:] for w in row]
    return Made(cipher, tuple(words[first:]), tuple(bad),
                tuple(Line(a.sheet, a.page, tuple(b)) for a, b in zip(judged, lines[solving:], strict=True)))


def letter_of(key: Key, glyph: str) -> str:
    """What the units of the key make of one glyph inside a spelled word: the cheapest unit of the glyph that can
    stand anywhere, and the first in the list among equals. A glyph with no such unit is "?"."""
    units = [(u.cost, i, u.out) for i, u in enumerate(key.units) if u.glyphs == glyph and u.pos == "any"]
    return min(units)[2] if units else "?"


class Reader:
    """What a solver key makes of one written word, kept for the next time."""

    def __init__(self, key: Key) -> None:
        self.key = key
        self.seen: dict[str, str] = {}

    def read(self, word: str) -> str:
        if word not in self.seen:
            self.seen[word] = str(decode(self.key, [Line("s", "p", (word,))]).text)
        return self.seen[word]


def ratio(right: int, total: int) -> float | None:
    return right / total if total else None


def count_control(model: LangModel, solver_key: Any, made: Made) -> dict[str, Any]:
    """The counts of one control, from the solver key (JSON), the cipher and the words of the judged part."""
    key = parse(solver_key, model)
    reader, cipher = Reader(key), made.cipher
    letter = {strings[0]: c for c, strings in cipher.units.items()}
    book = {written: plain for plain, written in cipher.codes.items()}
    seen = [g for w in made.damaged for g in w]
    glyphs_right = sum(letter_of(key, g) == letter[g] for g in seen)
    coded = [(p, d) for p, d in zip(made.plain, made.damaged, strict=True) if p in cipher.codes]
    matching = [d for d in made.damaged if d in book]
    plain_text = "".join(made.plain)
    got = decode(key, made.lines).text
    return {"glyphs": len(seen), "glyphs_right": glyphs_right,
            "coded": len(coded), "coded_right": sum(reader.read(d) == p for p, d in coded),
            "matching": len(matching), "matching_right": sum(reader.read(d) == book[d] for d in matching),
            "edit": edit_distance(got, plain_text), "letters": len(plain_text)}


def summarize(rows: Sequence[dict[str, Any]], with_codes: bool) -> dict[str, Any]:
    """Means over the controls, each control once, as shares between 0 and 1."""
    def mean(values: list[float | None]) -> float | None:
        found = [v for v in values if v is not None]
        return round(sum(found) / len(found), 4) if found else None
    out: dict[str, Any] = {
        "controls": len(rows),
        "letters": mean([ratio(r["glyphs_right"], r["glyphs"]) for r in rows]),
        "all": None, "matching": None,
        "edit": mean([ratio(r["edit"], r["letters"]) for r in rows])}
    if with_codes:
        out["all"] = mean([ratio(r["coded_right"], r["coded"]) for r in rows])
        out["matching"] = mean([ratio(r["matching_right"], r["matching"]) for r in rows])
    return out


def checked_keys(folder: Path, job_id: str) -> dict[str, Any]:
    """The keys of one stored run, if they match their hash."""
    got = records.read(folder / "runs" / f"{job_id}.json")
    if got["outcome"] != "done" or records.digest(got["keys"]) != got.get("output_sha256"):
        raise ValueError(f"{folder.name} {job_id}: the keys are not those that the run stored")
    return dict(got)


def cell_rows(folder: Path, runs: Path) -> dict[str, Any]:
    """The counts of every control of a final run. folder has run.json; runs holds runs/ (and the inputs hash)."""
    run = records.read(folder / "run.json")
    cell = cell_from(run["cell"])
    model = lang.load(cell.language)
    rows = []
    for job in final_jobs(cell, run["salt"]):
        if job.group != CONTROL:
            continue
        got = checked_keys(runs, job.id)
        control = make_control(cell.family, cell.language, job.layout, cell.error, job.seed)
        known = {"key": control.key, "plain": list(control.plain_judged)}
        if records.digest(records.input_of(job, control.unit.judged, known)) != got["input_sha256"]:
            raise ValueError(f"{folder.name} {job.id}: the control made again is not the stored input")
        made = remake(cell, job.layout, job.seed)
        if made.lines != control.unit.judged or "".join(made.plain) != "".join(control.plain_judged):
            raise ValueError(f"{folder.name} {job.id}: the words made again do not match the control")
        rows.append(count_control(model, got["keys"][cell.language], made))
    out: dict[str, Any] = {"cell": cell.name, "language": cell.language, "error": cell.error, "family": cell.family,
            **summarize(rows, cell.family == "nomenclator")}
    return out


def final_folders() -> list[Path]:
    return sorted(p for p in RESULTS.glob("20*") if (p / "run.json").is_file())


def have_runs(folder: Path) -> bool:
    return (folder / "runs").is_dir() and any((folder / "runs").glob("*.json"))


def in_git(language: str) -> bool:
    """The inputs and runs of a cell are distributed with the repository, unless its texts are Arabic (CC BY-NC-SA;
    results/c/.gitignore). This does not depend on what files this computer has."""
    return language != "arabic"


def runs_of(folder: Path, language: str, extra: Path | None) -> Path | None:
    """The folder that holds the runs of a final run, or None if the stored row has to be kept. Only an Arabic cell may
    use another checkout or keep its row; the runs of any other cell must be in the folder itself."""
    if have_runs(folder):
        return folder
    if in_git(language):
        raise FileNotFoundError(f"{folder.name} has no runs, and they are part of the repository")
    other = None if extra is None else extra / "results" / "c" / folder.name
    return other if other is not None and have_runs(other) else None


def compute(extra: Path | None, old: dict[str, Any]) -> dict[str, Any]:
    cells: dict[str, Any] = {}
    for folder in final_folders():
        language = cell_from(records.read(folder / "run.json")["cell"]).language
        runs = runs_of(folder, language, extra)
        flag = {"run": folder.name, "repeatable_in_a_clean_clone": in_git(language)}
        if runs is None:
            kept = old.get("cells", {}).get(folder.name)
            if kept is None:
                raise FileNotFoundError(f"{folder.name} has no runs here, and no stored row")
            cells[folder.name] = {**kept, **flag}
            print(f"{kept['cell']:24} kept from the stored json", file=sys.stderr)
            continue
        if runs != folder:
            lang.FOLDER = (extra or Path()) / "data" / "corpora"
        try:
            cells[folder.name] = {**cell_rows(folder, runs), **flag}
        finally:
            lang.FOLDER = Path(lang.__file__).resolve().parents[2] / "data" / "corpora"
    return {"what": "Share of coded words that the solver key gets right on the controls (judged part, means over "
                    "the controls of a cell, as shares between 0 and 1). Made by routes/c/coded_words.py.",
            "columns": {
                "letters": "of the glyphs of the judged text as written, "
                           "the share that the solver units read as the true letter",
                "all": "of the plain words that have a code, the share whose written form is read as that word",
                "matching": "of the written words that are the string of a true code, the share read as its word",
                "edit": "edit distance of the judged text to the plain text, over the length of the plain text"},
            "not_repeatable_in_a_clean_clone": NO_FILES,
            "cells": cells}


def main(argv: Sequence[str]) -> int:
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else "")
    ask.add_argument("--extra", type=Path, help="a checkout that has the runs and files of the Arabic cells")
    ask.add_argument("--check", action="store_true", help="do not write; say if the json differs")
    args = ask.parse_args(argv)
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {}
    found = compute(args.extra, old)
    text = json.dumps(found, indent=1, ensure_ascii=False) + "\n"
    if args.check:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print("the json is the same" if same else "the json differs")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8", newline="\n")
    for row in found["cells"].values():
        print(f"{row['cell']:24} " + " ".join(
            "-" if row[k] is None else f"{100 * row[k]:5.1f}%" for k in ("letters", "all", "matching", "edit")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

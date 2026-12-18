"""Builds the frozen files of a language from the raw works: python -m arena.lang.build latin italian

T(length) is the 5th percentile of the mean log2 probability over 200 passages of the calibration works. For each
passage a work is drawn (all works alike, so that a short herbal weighs as much as a long chronicle), then a start in
it. The passage runs on from there; passages may overlap. 20% of its letters, drawn without repeat, are replaced by
letters drawn by the letter frequency of the model works; a letter can be replaced by itself. A passage is scored as
one string.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from arena.core.files import sha256, write_text
from arena.lang import FOLDER
from arena.lang.fold import Folding
from arena.lang.model import LetterModel, indices, ngram_counts

ROLES = ("model", "calibration", "controls")
LENGTHS = (1000, 2000, 4000, 8000)
PASSAGES = 200
NOISE = 0.20
WORDS = 100


class BuildError(ValueError):
    """A raw work is missing, changed, or used in two roles."""


def check_works(works: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
    """Model, calibration and controls must be disjoint: no work, no path and no file content in two roles."""
    seen: dict[tuple[str, str], str] = {}
    for role in ROLES:
        if not works.get(role):
            raise BuildError(f"no work for {role}")
        for w in works[role]:
            for mark in ("work", "path", "sha256"):
                if mark in w and (first := seen.setdefault((mark, w[mark]), role)) != role:
                    raise BuildError(f"{mark} {w[mark]} is in two roles: {first} and {role}")


def read_work(raw: Path, work: Mapping[str, Any], folding: Folding) -> list[str]:
    """The folded words of one raw file. "skip" lists ranges of raw words [from, to) that are left out."""
    path = raw / work["path"] / "clean.txt"
    if not path.is_file() or sha256(path) != work["sha256"]:
        raise BuildError(f"missing or changed: {path}")
    text = path.read_text(encoding="utf-8")
    if skip := work.get("skip"):
        tokens = text.split()
        for start, end in sorted(skip, reverse=True):
            del tokens[start:end]
        text = " ".join(tokens)
    return folding.words(text)


def read_works(config: Mapping[str, Any], raw: Path) -> dict[str, dict[str, list[str]]]:
    """[role][work] = folded words. The volumes of one work are joined."""
    check_works(config["works"])
    folding = Folding.from_config(config)
    words: dict[str, dict[str, list[str]]] = {role: {} for role in ROLES}
    for role in ROLES:
        for w in config["works"][role]:
            words[role].setdefault(w["work"], []).extend(read_work(raw, w, folding))
    return words


def frequent_words(works: Sequence[Sequence[str]]) -> list[str]:
    """The 100 most frequent words; equal counts in alphabetical order."""
    found = Counter(w for words in works for w in words)
    return sorted(found, key=lambda w: (-found[w], w))[:WORDS]


def limits(model: LetterModel, works: Sequence[str], frequency: NDArray[np.float64]) -> dict[int, float]:
    """T for each length. See the docstring of this file. A work shorter than the length is left out for that length."""
    seed = hashlib.sha256(f"voynich-lang-v1:{model.name}".encode()).digest()
    rng = np.random.default_rng(int.from_bytes(seed[:8], "big"))
    letters = np.array(list(model.alphabet))
    out = {}
    for n in LENGTHS:
        scores, fit = [], [w for w in works if len(w) >= n]
        if not fit:
            raise BuildError(f"{model.name}: no calibration work has {n} letters")
        for _ in range(PASSAGES):
            work = fit[int(rng.integers(len(fit)))]
            start = int(rng.integers(len(work) - n + 1))
            passage = np.array(list(work[start:start + n]))
            places = rng.choice(n, round(NOISE * n), replace=False)
            passage[places] = rng.choice(letters, len(places), p=frequency)
            scores.append(model.log2prob("".join(passage)) / n)
        out[n] = round(float(np.percentile(scores, 5)), 6)
    return out


def packed(**arrays: NDArray[Any]) -> bytes:
    """The bytes of a compressed npz file."""
    out = io.BytesIO()
    np.savez_compressed(out, **arrays)      # type: ignore[arg-type]
    return out.getvalue()


def build(folder: Path, raw: Path) -> dict[str, Any]:
    """Write model.npz, controls.npz and frozen.json for the language whose config.json is in this folder.

    Everything is computed before the first old file is replaced, so a build that fails before that point leaves the
    old files as they were. The three files are then replaced one after the other, frozen.json last. If that step is
    interrupted, new and old files can stand side by side: run "python -m arena verify", then build again or restore
    the folder with git."""
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    words = read_works(config, raw)
    alphabet, size = config["alphabet"], len(config["alphabet"])
    streams = [indices("".join(w), alphabet) for w in words["model"].values()]
    codes, counts = ngram_counts(streams, size)
    letter_counts = np.bincount(np.concatenate(streams), minlength=size)
    control = " ".join(w for work in words["controls"].values() for w in work)
    place = {c: i for i, c in enumerate(alphabet + " ")}
    top = frequent_words(list(words["model"].values()))
    model = LetterModel(config["name"], alphabet, top, {}, codes, counts)
    t = limits(model, ["".join(w) for w in words["calibration"].values()], letter_counts / letter_counts.sum())
    files = {"model.npz": packed(steps=np.diff(codes, prepend=0).astype(np.uint32), counts=counts.astype(np.uint32)),
             "controls.npz": packed(text=np.array([place[c] for c in control], dtype=np.uint8))}
    frozen = {
        "name": config["name"], "alphabet": alphabet, "words": top,
        "T": {str(n): v for n, v in t.items()},
        "letter_counts": [int(n) for n in letter_counts],
        "words_by_role": {role: {k: len(v) for k, v in words[role].items()} for role in ROLES},
        "sha256": {"config.json": sha256(folder / "config.json")}
        | {f: hashlib.sha256(data).hexdigest() for f, data in files.items()},
    }
    for f, data in files.items():
        (folder / (f + ".tmp")).write_bytes(data)
    for f in files:
        os.replace(folder / (f + ".tmp"), folder / f)
    write_text(folder / "frozen.json", json.dumps(frozen, ensure_ascii=False, indent=1) + "\n")
    return frozen


if __name__ == "__main__":
    for lang in sys.argv[1:]:
        done = build(FOLDER / lang, FOLDER / "raw")
        print(lang, done["T"], done["words_by_role"])

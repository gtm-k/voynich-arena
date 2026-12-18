"""Frozen languages. Each has a folder data/corpora/<name>/ with
config.json    alphabet, folding rules and works (written by hand)
model.npz      counts of the letter 5-grams
frozen.json    the 100 most frequent words, T by length, letter counts, hashes
controls.npz   the folded words of the control works, so that a clean clone can make controls
All but config.json are written by "python -m arena.lang.build <name>" from data/corpora/raw.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np

from arena.lang.model import LetterModel

FOLDER = Path(__file__).resolve().parents[2] / "data" / "corpora"


@dataclass(frozen=True)
class Language:
    """What can be known of a language without its scoring model."""
    name: str
    alphabet: str
    words: tuple[str, ...]
    letter_counts: tuple[int, ...]      # in the order of the alphabet, from the model works


def names() -> list[str]:
    return sorted(p.parent.name for p in FOLDER.glob("*/frozen.json"))


@cache
def language(name: str) -> Language:
    if name not in names():
        raise ValueError(f"no frozen language: {name}")
    f = json.loads((FOLDER / name / "frozen.json").read_text(encoding="utf-8"))
    return Language(name, f["alphabet"], tuple(f["words"]), tuple(f["letter_counts"]))


@cache
def control_words(name: str) -> tuple[str, ...]:
    """The folded words of the control works, in text order."""
    info = language(name)
    with np.load(FOLDER / name / "controls.npz") as z:
        places = z["text"]
    signs = np.array([*info.alphabet, " "], dtype="<U1")
    return tuple(signs[places].tobytes().decode("utf-32-le").split(" "))


@cache
def load(name: str) -> LetterModel:
    """The frozen model. It has the interface LangModel of arena/types.py."""
    info = language(name)
    f = json.loads((FOLDER / name / "frozen.json").read_text(encoding="utf-8"))
    with np.load(FOLDER / name / "model.npz") as z:
        codes, counts = np.cumsum(z["steps"], dtype=np.int64), z["counts"].astype(np.int64)
    limits = {int(n): float(t) for n, t in f["T"].items()}
    return LetterModel(name, info.alphabet, info.words, limits, codes, counts)

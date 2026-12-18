"""How much of the calibration and control works stands in the model works?

python -m arena.lang.overlap     writes results/p2/overlap.json; it needs the raw works in data/corpora/raw.

Two measures on folded letters without spaces, for each work:

windows    the share of all windows of 40 letters that also occur in a model work, letter for letter. No window crosses
           two works. Another spelling or a reading error hides a copy from this measure.
passages   the share of blocks of 2,000 letters that share a passage with a model work, when spelling or reading errors
           differ. Runs of 12 letters that both texts have, and that are rare in the model, must line up: at least 6 of
           the 40 stretches of 50 letters of a block have such a run at the same distance from its copy, within 300
           letters. A short quotation is not found. Two unrelated works give almost none.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from arena.core.files import write_text
from arena.core.units import ROOT
from arena.lang import FOLDER, names
from arena.lang.build import read_works
from arena.lang.model import indices

WINDOW = 40
RUN = 12            # letters of a run; 34 ** 12 still fits 63 bits
RARE = 5            # a run that the model has more often says nothing
BLOCK = 2000
STRETCH = 50
BAND = 300
LINED_UP = 6
FACTORS = (0x9E3779B97F4A7C15, 0xC2B2AE3D27D4EB4F, 0x165667B19E3779F9)     # odd numbers of 64 bits


def window_hashes(text: str) -> NDArray[np.uint64]:
    """A 64-bit hash of every window. With some 10 million windows a chance match is less likely than 1 in 100,000."""
    if len(text) < WINDOW:
        return np.empty(0, dtype=np.uint64)
    letters = np.frombuffer(text.encode("utf-32-le"), dtype=np.uint32).astype(np.uint64)

    def mixed(h: NDArray[np.uint64], factor: int) -> NDArray[np.uint64]:
        h = (h ^ (h >> np.uint64(31))) * np.uint64(factor)
        return h ^ (h >> np.uint64(29))

    # Windows of 5 letters, then 10, 20 and 40, each made from two halves side by side.
    size = len(letters) - 4
    h = np.zeros(size, dtype=np.uint64)
    for k in range(5):
        h = mixed(h + letters[k:k + size], FACTORS[0])
    for step in (5, 10, 20):
        h = mixed(mixed(h[:-step], FACTORS[1]) + h[step:], FACTORS[2])
    return h


def share_found(text: str, known: Sequence[str]) -> float:
    """Share of the windows of the text that occur in at least one of the known texts."""
    mine = window_hashes(text)
    if not len(mine):
        return 0.0
    return float(np.isin(mine, np.unique(np.concatenate([window_hashes(k) for k in known]))).mean())


def _runs(letters: NDArray[np.int64], size: int) -> NDArray[np.int64]:
    """Every run of 12 letters as one exact number."""
    out = np.zeros(max(len(letters) - RUN + 1, 0), dtype=np.int64)
    for k in range(RUN):
        out = out * size + letters[k:k + len(out)]
    return out


def shared_passages(text: NDArray[np.int64], known: NDArray[np.int64], size: int) -> list[tuple[int, int, int]]:
    """(block of the text, first and last letter of its copy in the known text), one for each block that has one."""
    runs = _runs(known, size)
    order = np.argsort(runs, kind="stable")
    mine, ranked = _runs(text, size), runs[order]
    low = np.searchsorted(ranked, mine, "left")
    copies = np.searchsorted(ranked, mine, "right") - low
    pairs = [(np.flatnonzero((copies > j) & (copies <= RARE)), j) for j in range(RARE)]
    here = np.concatenate([p for p, _ in pairs])
    there = np.concatenate([order[low[p] + j] for p, j in pairs])
    best: dict[int, tuple[int, int, int]] = {}
    for shift in (0, BAND // 2):
        band = (there - here + len(text) + shift) // BAND
        key = here // BLOCK * (int(band.max(initial=0)) + 1) + band
        for group in _groups(key):
            stretches = len(np.unique(here[group] // STRETCH))
            block = int(here[group[0]]) // BLOCK
            if stretches >= max(LINED_UP, best.get(block, (0, 0, 0))[0]):
                best[block] = (stretches, int(there[group].min()), int(there[group].max()) + RUN)
    return [(b, start, end) for b, (_, start, end) in sorted(best.items())]


def _groups(key: NDArray[np.int64]) -> list[NDArray[np.int64]]:
    """The places of equal keys, for keys that occur at least LINED_UP times."""
    order = np.argsort(key, kind="stable")
    cuts = np.flatnonzero(np.diff(key[order])) + 1
    return [g for g in np.split(order, cuts) if len(g) >= LINED_UP]


def measure(raw: Path) -> dict[str, dict[str, dict[str, dict[str, float]]]]:
    """[measure][language][role][work] = share."""
    out: dict[str, dict[str, dict[str, dict[str, float]]]] = {"windows": {}, "passages": {}}
    for name in names():
        config = json.loads((FOLDER / name / "config.json").read_text(encoding="utf-8"))
        alphabet, words = config["alphabet"], read_works(config, raw)
        model = ["".join(w) for w in words["model"].values()]
        known = indices("".join(model), alphabet)
        for m in out:
            out[m][name] = {role: {} for role in ("calibration", "controls")}
        for role in ("calibration", "controls"):
            for work, w in words[role].items():
                text = "".join(w)
                found = shared_passages(indices(text, alphabet), known, len(alphabet))
                out["windows"][name][role][work] = round(share_found(text, model), 5)
                out["passages"][name][role][work] = round(len(found) / max(len(text) / BLOCK, 1), 5)
    return out


if __name__ == "__main__":
    found = measure(FOLDER / "raw")
    write_text(ROOT / "results" / "p2" / "overlap.json", json.dumps(found, ensure_ascii=False, indent=1) + "\n")

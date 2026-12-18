"""Does each model separate its own language from the others and from shuffled letters?

python -m arena.lang.check     takes 40 stretches of each language's control works, each long enough for 4,000 letters
in its own alphabet. Every model gets the same stretch of source words, folded into its alphabet; a word with a sign
that this alphabet lacks is dropped, so the kept letters differ and are printed. F - T uses the T for the kept length,
and a stretch that keeps fewer letters than the shortest T is not ranked. Only corpus text is read here, never the
manuscript. The result describes these texts. It does not say how many controls a solver will read.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np

from arena.lang import FOLDER, control_words, load, names
from arena.lang.fold import Folding
from arena.lang.model import LetterModel

PASSAGES = 40
LETTERS = 4000


@dataclass(frozen=True)
class Score:
    kept: int               # letters after folding into the model's alphabet
    gap: float | None       # F - T, or None when too few letters are kept


def score(model: LetterModel, text: str) -> Score:
    limit = model.threshold(len(text))
    return Score(len(text), None if limit is None else model.log2prob(text) / len(text) - limit)


def stretches(words: tuple[str, ...]) -> list[str]:
    """Stretches of whole source words with at least 4,000 letters, from places spread over the text; a shorter text
    gives itself, whole, each time."""
    ends = np.cumsum([len(w) for w in words])
    last = int(np.searchsorted(ends, ends[-1] - LETTERS, side="right")) if ends[-1] > LETTERS else 0
    out = []
    for start in np.random.default_rng(1).integers(last + 1, size=PASSAGES):
        before = int(ends[start - 1]) if start else 0
        end = int(np.searchsorted(ends, before + LETTERS)) + 1
        out.append(" ".join(words[start:end]))
    return out


def scores() -> dict[str, dict[str, list[Score]]]:
    """[model][text] = one score for each stretch. The text "shuffled" is the model's own language in random order."""
    sources = {name: stretches(control_words(name)) for name in names()}
    out: dict[str, dict[str, list[Score]]] = {}
    for name in names():
        model, rng = load(name), np.random.default_rng(2)
        folding = Folding.from_config(json.loads((FOLDER / name / "config.json").read_text(encoding="utf-8")))
        texts = {other: ["".join(folding.words(s)) for s in parts] for other, parts in sources.items()}
        texts["shuffled"] = ["".join(rng.permutation(list(t))) for t in texts[name]]
        out[name] = {text: [score(model, p) for p in parts] for text, parts in texts.items()}
    return out


def first_ranked(found: dict[str, dict[str, list[Score]]]) -> dict[str, dict[str, int]]:
    """[text][model] = how many stretches of this language have their largest F - T under this model."""
    out = {text: dict.fromkeys(found, 0) for text in found}
    for text in found:
        for i in range(PASSAGES):
            gaps = {m: g for m in found if (g := found[m][text][i].gap) is not None}
            if gaps:
                out[text][max(gaps, key=lambda m: gaps[m])] += 1
    return out


def cell(row: list[Score]) -> str:
    """Mean F - T, how many are at or above T, and the mean number of kept letters."""
    gaps = [s.gap for s in row if s.gap is not None]
    mean = f"{np.mean(gaps):+.2f}" if gaps else "none"
    return f"{mean} {sum(g >= 0 for g in gaps)}/{len(gaps)} {np.mean([s.kept for s in row]):.0f}"


if __name__ == "__main__":
    result = scores()
    print("Mean F - T, stretches at or above T of those ranked, mean letters kept\n")
    print("model \\ text".ljust(14) + "".join(t.rjust(20) for t in next(iter(result.values()))))
    for model_name, row in result.items():
        print(model_name.ljust(14) + "".join(cell(r).rjust(20) for r in row.values()))
    print("\nfirst ranked model, stretches of each text")
    for text_name, counts in first_ranked(result).items():
        print(text_name.ljust(14) + "  ".join(f"{m} {n}" for m, n in counts.items()))

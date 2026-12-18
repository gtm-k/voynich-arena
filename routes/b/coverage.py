"""How many written words of a text can the string list make at all? No letter, key or language model takes part.

    python -m routes.b.coverage

The texts are the two manuscript texts of the arena, whole and judged part alone, and the meaningless texts that imitate
them. A word fits when it is one string of the list, or a "start" and an "end" string: the judge can then cut it with a
key of this route. Some of these words the encoder may not write, because it refuses a pair that has a second reading;
the words that it may write are counted too. Beside them stand the words that would fit if one written space were
missing (the published program deletes 3% of the spaces), and shares of glyphs in place of words.
Writes results/b/coverage.json.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

from arena.core.files import write_text
from arena.types import TextUnit
from routes.b import sources
from routes.b.tables import grammar

OUT = Path(__file__).resolve().parents[2] / "results" / "b" / "coverage.json"
SEEDS = (1, 2, 3)


def coverage(words: Sequence[str]) -> dict[str, float]:
    known, legal = grammar().reading, grammar().legal
    fits = [w for w in words if w in known]
    written = [w for w in fits if w in legal]
    joined = [w for w in words if w not in known and any(w[:i] in known and w[i:] in known for i in range(1, len(w)))]
    types = set(words)
    n = len(words)
    return {"words": n, "fit": len(fits) / n, "one_string": sum(len(known[w]) == 1 for w in fits) / n,
            "two_strings": sum(len(known[w]) == 2 for w in fits) / n, "two_words_joined": len(joined) / n,
            "glyphs_in_fitting_words": sum(map(len, fits)) / sum(map(len, words)),
            "encoder_may_write": len(written) / n,
            "glyphs_encoder_may_write": sum(map(len, written)) / sum(map(len, words)),
            "word_types": len(types), "types_that_fit": sum(w in known for w in types) / len(types)}


def words_of(unit: TextUnit) -> list[str]:
    return [w for x in unit.solving + unit.judged for w in x.words]


def judged_words(unit: TextUnit) -> list[str]:
    return [w for x in unit.judged for w in x.words]


def main() -> None:
    out = {}
    for layout in "AB":
        out[f"manuscript {layout}"] = coverage(words_of(sources.manuscript_unit(layout)))
        out[f"manuscript {layout} judged part"] = coverage(judged_words(sources.manuscript_unit(layout)))
        for family in ("markov", "copying", "scrambled"):
            for seed in SEEDS:
                made = sources.make_negative(family, "naibbe-random", "latin", layout, 0.0, seed)
                out[f"{family} {layout} {seed}"] = coverage(words_of(made.unit))
    write_text(OUT, json.dumps(out, indent=1) + "\n")
    for name, row in out.items():
        print(f"{name:16}", "  ".join(f"{k} {v:.3f}" if isinstance(v, float) else f"{k} {v}" for k, v in row.items()))


if __name__ == "__main__":
    main()

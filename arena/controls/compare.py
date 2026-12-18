"""The comparison table of SPEC section 5: python -m arena.controls.compare

It measures the solving parts of the manuscript and of the negative families markov, copying and scrambled, and writes
results/p2/negatives.json and results/p2/negatives.md. These are counts of glyphs and words. No text is decoded here,
and the table gates nothing.
"""
from __future__ import annotations

import json
import subprocess
from collections import Counter
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from arena.controls.draw import plaintext, stream
from arena.controls.negatives import make_negative, mixed_plaintext, unchanged_share
from arena.core.files import write_text
from arena.core.units import LAYOUTS, ROOT, count, manuscript_unit
from arena.lang import control_words, language, names
from arena.types import Line

SEEDS = range(1, 11)        # tuning seeds
SHUFFLES = 100
DRAWS = 20                  # positive controls of a cell
FAMILIES = ("markov", "copying", "scrambled")
Lines = Sequence[Line]


def entropy(counts: Counter[str]) -> float:
    n = np.array(list(counts.values()), dtype=np.float64)
    return float(-(n / n.sum() * np.log2(n / n.sum())).sum())


def second_order_entropy(lines: Lines) -> float:
    """Bits for a glyph when the glyph before it is known. The space is a glyph; pairs do not cross a line end."""
    texts = [" ".join(x.words) for x in lines]
    pairs = Counter(t[i:i + 2] for t in texts for i in range(len(t) - 1))
    first = Counter(c for t in texts for c in t[:-1])
    return entropy(pairs) - entropy(first)


def _lengths(lines: Lines) -> NDArray[np.int64]:
    return np.array([len(w) for x in lines for w in x.words], dtype=np.int64)


def word_length(lines: Lines) -> float:
    return float(_lengths(lines).mean())


def word_length_spread(lines: Lines) -> float:
    return float(_lengths(lines).std())


def edge_link(lines: Lines) -> float:
    """Mutual information, in bits, between the last glyph of a word and the first glyph of the next word of the line,
    minus its mean over 100 shuffles of the word order inside the lines."""
    words = [w for x in lines for w in x.words]
    row = np.repeat(np.arange(len(lines)), [len(x.words) for x in lines])
    place = {g: i for i, g in enumerate(sorted({g for w in words for g in w[0] + w[-1]}))}
    first, last = (np.array([place[w[i]] for w in words]) for i in (0, -1))
    joined = row[1:] == row[:-1]

    def information(order: NDArray[np.int64]) -> float:
        n = np.zeros((len(place), len(place)))
        np.add.at(n, (last[order][:-1][joined], first[order][1:][joined]), 1)
        p = n / n.sum()
        free = p.sum(axis=1, keepdims=True) * p.sum(axis=0, keepdims=True)
        return float((p[p > 0] * np.log2(p[p > 0] / free[p > 0])).sum())

    rng = stream("edge-link")
    mixed = [information(np.lexsort((rng.random(len(words)), row))) for _ in range(SHUFFLES)]
    return information(np.arange(len(words))) - float(np.mean(mixed))


def used_once(lines: Lines) -> float:
    """Share of the word types that occur once."""
    types = Counter(w for x in lines for w in x.words)
    return sum(n == 1 for n in types.values()) / len(types)


def adjacent_repeats(lines: Lines) -> float:
    """Share of neighbouring words of a line that are equal."""
    pairs = [a == b for x in lines for a, b in zip(x.words, x.words[1:], strict=False)]
    return sum(pairs) / len(pairs)


MEASURES: dict[str, tuple[str, Callable[[Lines], float]]] = {
    "second_order_entropy": ("Second-order entropy (bits)", second_order_entropy),
    "word_length_mean": ("Word length, mean (glyphs)", word_length),
    "word_length_sd": ("Word length, standard deviation", word_length_spread),
    "edge_link": ("Edge link (bits)", edge_link),
    "types_used_once": ("Share of word types used once", used_once),
    "adjacent_repeats": ("Share of adjacent repeats", adjacent_repeats),
}


Table = dict[str, dict[str, dict[str, dict[str, float]]]]


def compare() -> Table:
    """[layout][text][measure] = value of the manuscript, or mean and standard deviation of 10 negatives."""
    out: Table = {}
    for layout in LAYOUTS:
        real = manuscript_unit(layout).solving
        out[layout] = {"manuscript": {m: {"value": round(f(real), 4)} for m, (_, f) in MEASURES.items()}}
        for family in FAMILIES:
            made = [make_negative(family, "none", "none", layout, 0.0, s).unit.solving for s in SEEDS]
            out[layout][family] = {}
            for m, (_, f) in MEASURES.items():
                values = [f(x) for x in made]
                out[layout][family][m] = {"mean": round(float(np.mean(values)), 4),
                                          "sd": round(float(np.std(values, ddof=1)), 4)}
    return out


def code_word_shares(name: str, words: int) -> dict[str, float]:
    """Share of the written words that a nomenclator writes as a code: in controls, and in twins."""
    listed = set(language(name).words)
    out = {}
    for text, draw in (("control", plaintext), ("twin", mixed_plaintext)):
        made = [w for s in SEEDS for w in draw(name, words, stream("code-words", text, name, s))]
        out[text] = round(sum(w in listed for w in made) / len(made), 4)
    return out


def shared_with_other_draws(total: int, words: int, draws: int = DRAWS) -> float:
    """Expected share of a control's plaintext that at least one of the other controls of the cell also has. Starts are
    uniform over a text of this many words, and each control takes this many words in one run."""
    starts = total - words + 1
    place = np.arange(total)
    covering = np.minimum(place, starts - 1) - np.maximum(place - words + 1, 0) + 1     # starts that reach a place
    chance = covering / starts
    return float((covering * (1 - (1 - chance) ** (draws - 1))).sum() / covering.sum())


def facts() -> dict[str, Any]:
    """What negatives.json holds."""
    units = [manuscript_unit(x) for x in LAYOUTS]
    words = round(sum(count(u.solving + u.judged) for u in units) / len(units))
    return {
        "commit": subprocess.run(["git", "describe", "--always", "--dirty", "--exclude=*"], cwd=ROOT, check=True,
                                 capture_output=True, text=True).stdout.strip(),
        "layouts": compare(),
        "copying_changes_not_found": {x: round(unchanged_share(x, SEEDS), 4) for x in LAYOUTS},
        "nomenclator_code_words": {name: code_word_shares(name, words) for name in names()},
        "control_draws": {name: {"control_text_words": len(control_words(name)), "words_per_control": words,
                                 "shared_with_other_draws": round(
                                     shared_with_other_draws(len(control_words(name)), words), 4)}
                          for name in names()},
    }


def _pair(table: Table, family: str, measure: str) -> str:
    """"A 0.001 for 0.092, B 0.000 for 0.215": the family's mean, then the manuscript's value."""
    return ", ".join(f"{x} {t[family][measure]['mean']:.3f} for {t['manuscript'][measure]['value']:.3f}"
                     for x, t in table.items())


def _gaps(found: dict[str, Any]) -> list[str]:
    table: Table = found["layouts"]

    def gap(family: str, *measures: str) -> str:
        return "; ".join(f"{MEASURES[m][0].split(' (')[0].lower()} ({_pair(table, family, m)})" for m in measures)

    out = ["## Where the families differ from the manuscript", "",
           "Each pair is the mean of the family, then the value of the manuscript.", "",
           f"- **copying**: {gap('copying', 'edge_link', 'types_used_once', 'second_order_entropy')}.",
           f"- **scrambled**: {gap('scrambled', 'second_order_entropy', 'edge_link')}.",
           f"- **markov**: {gap('markov', 'edge_link', 'word_length_sd', 'types_used_once', 'adjacent_repeats')}.", "",
           "## Limits", ""]
    stayed = ", ".join(f"{s:.1%} in {x}" for x, s in found["copying_changes_not_found"].items())
    out += [f"- **Copies without a change.** Of the copies that were to get one change, {stayed} found none in 30 "
            "tries and stay exact copies.",
            "- **Nomenclator twin.** Mixed letters make few words of the list, nearly all of one to three letters, so "
            "the twin holds far fewer code words than a control (table below). It hardly tests the code layer of a "
            "solver.",
            "- **Draws of controls overlap.** The 20 controls of a cell start at random places of one control text. "
            "The last column is the share of a control's plaintext that another control of the cell is expected to "
            "have too (families that use the whole run of words; verbose_free uses less).", "",
            "| Language | Code words in a control | Code words in a twin | Words of control text | Words in a control "
            "| Expected share in another control |", "|---|---|---|---|---|---|"]
    for name, d in found["control_draws"].items():
        codes = found["nomenclator_code_words"][name]
        out.append(f"| {name} | {codes['control']:.1%} | {codes['twin']:.1%} | {d['control_text_words']:,} "
                   f"| {d['words_per_control']:,} | {d['shared_with_other_draws']:.0%} |")
    return [*out, ""]


def as_markdown(found: dict[str, Any]) -> str:
    table: Table = found["layouts"]
    out = ["# Negative families beside the manuscript", "",
           f"A snapshot, made with the code of commit {found['commit']}. Later changes of the code do not show here.",
           "", "Solving parts only. Negatives: mean of 10 texts (seeds 1 to 10), standard deviation in brackets.",
           "The table describes the texts. It gates nothing and draws no conclusion.", ""]
    for layout, texts in table.items():
        out += [f"## Layout {layout}", "", "| Measure | " + " | ".join(texts) + " |", "|---" * (len(texts) + 1) + "|"]
        for m, (title, _) in MEASURES.items():
            cells = [f"{c['value']:.4f}" if "value" in c else f"{c['mean']:.4f} ({c['sd']:.4f})"
                     for c in (t[m] for t in texts.values())]
            out.append(f"| {title} | " + " | ".join(cells) + " |")
        out.append("")
    out += _gaps(found)
    out += ["## How it is measured", ""]
    for title, f in MEASURES.values():
        doc = " ".join((f.__doc__ or "").split())
        out.append(f"- **{title}**" + (f": {doc}" if doc else ": over all written words."))
    return "\n".join(out) + "\n"


def main(folder: Path = ROOT / "results" / "p2") -> None:
    found = facts()
    write_text(folder / "negatives.json", json.dumps(found, indent=1) + "\n")
    write_text(folder / "negatives.md", as_markdown(found))


if __name__ == "__main__":
    main()

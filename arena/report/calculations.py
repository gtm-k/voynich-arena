"""Short accounts of the stored calculations. This step reads counts and never starts an experiment."""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from arena.judge import records


def spaces(data: dict[str, Any]) -> str:
    """Use the same predictor, spelling and measure for both groups and every comparison."""
    families = {"latin": "Latin", "italian": "Italian", "naibbe": "random Naibbe tables", "markov": "Markov"}
    rows = []
    for name in ("A", "B"):
        group = data["strata"][name]
        score = group["manuscript"]["raw"]["scores"]["p1"]
        gain = score["reduction"]
        if gain is None:
            rows.append(f"In {name}, the reduction was unavailable ({score['reason']}).")
        else:
            effect = "decreased" if gain > 0 else "increased" if gain < 0 else "was unchanged"
            rows.append(f"In {name}, log loss {effect} (reduction {gain:.3%}).")
        comparisons = {x["family"]: x["reduction"] for x in group["comparisons"]
                       if x["form"] == "raw" and x["context"] == "p1"}
        below = []
        unavailable = []
        for family, label in families.items():
            result = comparisons[family]
            if result["below"] is None:
                unavailable.append(f"{label} ({result['reason']})")
            elif gain is not None:
                below.append(f"{result['below']} of 20 for {label}")
        if below:
            rows.append("Draws with a smaller reduction numbered " + ", ".join(below) + ".")
        if unavailable:
            rows.append("No comparison was available for " + ", ".join(unavailable) + ".")
    return (
        "On open paragraph lines, the predictor uses the sign on each side of a gap to estimate the chance of a "
        "space. The baseline always uses the space rate from the fit sheets. Lower log loss means better predictions. "
        + " ".join(rows)
        + " These figures use raw EVA signs and one split of the sheets. The Markov texts learn space patterns. "
        "The ranks measure this predictor only. They cannot tell whether spaces mark words or the text has meaning."
    )


def coded_words(data: dict[str, Any]) -> str:
    rows = data["cells"]
    often = Counter(row["cell"] for row in rows.values())
    rates = []
    for run, row in sorted(rows.items()):
        name = row["cell"]
        label = f"{name} ({run})" if often[name] > 1 else name
        label += f" ({row['error'] * 100:g}% copying error)"
        if row["all"] is None:
            reason = "had no codes" if row["family"] == "simple" else "had no measured share"
            rates.append(f"{label} {reason}.")
        else:
            rates.append(f"{label} averaged {row['all']:.2%} over {row['controls']} controls.")
    return (
        "What share of words with a code did the solver get right? " + " ".join(rates)
        + " The count includes damaged codes. A control can pass with some words wrong. "
        "The Arabic inputs are absent, so their shares come from the stored table alone."
    )


def checks(data: dict[str, Any]) -> str:
    case = data["hebrew_56"]

    def change(version: str) -> str:
        row = case["by_rule"][version]
        return f"{row['stored_keys']['read']} to {row['without_slip_units']['read']}"

    largest = max(abs(x) for lang in data["t_without"].values() for x in lang["difference"].values())
    return (
        f"At 56% copying error in Hebrew, removing the units for misspelled codes changed the number of controls "
        f"read out of {case['controls']} from {change('2.2')} under rule 2.2 and from {change('2.1')} under rule 2.1. "
        "This check used the same keys and one cell. A second check removed passages shared with the language "
        f"model from the Hebrew and Arabic calibration texts. The largest change in the rule 2.1 threshold was "
        f"{largest:.3f} bits per letter. Rule 2.2 uses no such passages for T. The raw works are absent."
    )


def tuning(data: dict[str, Any]) -> str:
    # The installed judge also works without the repository's results tree.
    from results.p2 import rule22

    counts = rule22.by_error(data)
    if {row["keys"] for row in counts.values()} != {190} or "frozen_judge" not in data:
        raise ValueError("results/p2/rule22.json needs 190 keys per error rate and the stored replay")

    def series(field: str) -> str:
        a, b, c, d = (row[field] for row in counts.values())
        return f"{a}, {b}, {c} and {d}"

    batches = rule22.texts(data)

    def accepted(version: str) -> str:
        a, b = batches["calibration"], batches["negative_check"]
        return f"{a[version]} of {a['texts']} in calibration and {b[version]} of {b['texts']} in the check"

    return (
        "The tuning used 760 true keys. At 0%, 5%, 37% and 56% copying error, rule 2.2 accepted "
        f"{series('2.2')} of 190. Rule 2.1 accepted {series('2.1')}. In the stored replay with the final "
        f"language files the counts were {series('2.2 now')} and {series('2.1 now')}, respectively. "
        "The cause of the difference is unknown. Among texts without meaning, "
        f"rule 2.2 accepted {accepted('2.2')}. Rule 2.1 accepted {accepted('2.1')}. "
        "These are tuning cases. Latin accounts for 100 of each 190 keys. A missed detection carries little "
        "weight at 37% error and none at 56%."
    )


SOURCES: dict[str, list[tuple[str, str, Callable[[dict[str, Any]], str]]]] = {
    "i": [("Predicting a space", "summary.json", spaces)],
    "c": [("Words with a code", "coded_words.json", coded_words),
          ("Misspelled codes and shared passages", "checks.json", checks)],
    "rule22": [("The cost of rule 2.2", "rule22.json", tuning)],
}


def summaries(folder: Path, route: str) -> list[tuple[str, str, str]]:
    return [(title, name, describe(records.read(folder / name))) for title, name, describe in SOURCES.get(route, [])
            if (folder / name).is_file()]

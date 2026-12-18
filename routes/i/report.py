"""Summaries use unrounded scores. The report compares the two predictors separately."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from statistics import median

from routes.i.checks import Record
from routes.i.families import DRAWS, FAMILIES, KNOWN, NATIVE
from routes.i.lines import FORMS
from routes.i.score import CONTEXTS, METRICS

NAMES = dict(latin="Latin", italian="Italian", homophonic="homophonic", naibbe="random Naibbe tables",
             free="free-space", shuffled="shuffled lengths", markov="Markov", copying="copying", scrambled="scrambled")
LABEL = {"raw": "raw EVA", "composite": "composite EVA", "native": "native"}
METRIC = {"reduction": "relative log-loss reduction", "auc": "AUC"}


@dataclass(frozen=True)
class Comparison:
    low: float | None
    median: float | None
    high: float | None
    below: int | None
    reason: str | None


def compare(score: float | None, values: Sequence[float | None], reason: str = "") -> Comparison:
    valid = [v for v in values if v is not None]
    if len(values) != DRAWS or len(valid) != DRAWS:
        why = reason or f"{len(valid)} defined draws of {DRAWS}"
        return Comparison(None, None, None, None, why)
    k = sum(v < score for v in valid) if score is not None else None
    return Comparison(min(valid), median(valid), max(valid), k, None if k is not None else "no manuscript score")


def comparisons(manuscript: Record, draws: list[Record]) -> list[Record]:
    out = []
    for form in FORMS:
        for c in CONTEXTS:
            for family in FAMILIES:
                other = "native" if family in NATIVE else form
                group = [x for x in draws if x["family"] == family and x["form"] == other]
                row: Record = dict(form=form, context=c, family=family, family_form=other)
                for metric in METRICS:
                    actual = manuscript[form]["scores"][c][metric]
                    values = [x["scores"][c][metric] for x in group if "scores" in x]
                    errors = [x.get("missing") or x["scores"][c]["reason"] for x in group
                              if "missing" in x or x["scores"][c][metric] is None]
                    row[metric] = asdict(compare(actual, values, next(iter(errors), "")))
                out.append(row)
    return out


def number(value: float | None, metric: str) -> str:
    if value is None:
        return "not available"
    return f"{value:.3%}" if metric == "reduction" else f"{value:.5f}"


def with_interval(entry: Record, c: str, metric: str) -> str:
    score = number(entry["scores"][c][metric], metric)
    interval = entry["intervals"][c][metric]
    if interval["bounds"] is None:
        return f"{score} (no interval, {interval['reason']})"
    low, high = interval["bounds"]
    return f"{score} [{number(low, metric)}, {number(high, metric)}]"


def family_cell(row: Record, metric: str) -> str:
    stats = row[metric]
    if stats["median"] is None:
        return f"not available ({stats['reason']}) | —"
    mid, lo, hi = (number(stats[k], metric) for k in ("median", "low", "high"))
    k = stats["below"] if stats["below"] is not None else "—"
    return f"{mid} [{lo}, {hi}] | {k}"


def manuscript_table(strata: Record) -> list[str]:
    out = ["## Open paragraph lines", "",
           "We used ZL3b and kept A and B separate. The fit and validation sheets stayed fixed.",
           "We omitted uncertain spaces, drawing gaps and gaps beside ?. The composite form also drops internal gaps.",
           "p1 uses one glyph on each side. p2 uses two. Both use five prior observations at each step.",
           "Reduction is the share of log loss removed against the space rate in the fit lines.", "",
           "| Stratum | Fit pages / lines | Validation pages / lines | Validation sheets | Seed |",
           "|---|---:|---:|---|---:|"]
    for s, data in strata.items():
        fit, valid = data["fit"], data["validation"]
        out.append(f"| {s} | {len(fit['pages'])} / {fit['lines']:,} | {len(valid['pages'])} / {valid['lines']:,} "
                   f"| {len(valid['sheets'])} ({', '.join(valid['sheets'])}) | {data['bootstrap_seed']} |")
    out += ["", "Brackets give 95% intervals. The final column counts valid draws for reduction and AUC out of 2,000.",
            "", "| Stratum | Form | Predictor | Validation gaps | Spaces | Reduction | AUC | Valid draws |",
            "|---|---|---|---:|---:|---|---|---|",
            "| Published | Rozanova and Temerev | pair | 162,330 in the paper | — | 71.9% | 0.980 | — |"]
    for s, data in strata.items():
        for form, entry in data["manuscript"].items():
            info = entry["validation"]["counts"]
            for c in CONTEXTS:
                cells = " | ".join(with_interval(entry, c, k) for k in METRICS)
                draws = " / ".join(str(entry["intervals"][c][k]["valid"]) for k in METRICS)
                out.append(f"| {s} | {LABEL[form]} | {c} | {info['eligible']:,} | {info['spaces']:,} "
                           f"| {cells} | {draws} |")
    out += ["", "The published row is for orientation only, and no difference to it is read.",
            "The pages, exclusions and fit differ. We used one sheet split and two forms. The paper rotated quires.",
            "", "### Gaps left out", "",
            "The three reasons can overlap. Excluded counts each gap once. Internal gaps are counted apart.", "",
            "| Stratum | Form | Part | Uncertain | Drawing | Beside ? | Excluded | Internal | Eligible |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for s, data in strata.items():
        for form, entry in data["manuscript"].items():
            for part in ("fit", "validation"):
                counts = entry[part]["counts"]
                keys = ("uncertain", "drawing", "beside_unknown", "excluded", "internal", "eligible")
                cells = " | ".join(f"{counts[k]:,}" for k in keys)
                out.append(f"| {s} | {LABEL[form]} | {part} | {cells} |")
    return out


def family_table(s: str, rows: list[Record]) -> list[str]:
    out = [f"### Stratum {s}", "",
           "| Manuscript | Predictor | Family | Draw form | Reduction [low, high] | Below | AUC [low, high] | Below |",
           "|---|---|---|---|---|---:|---|---:|"]
    statements = []
    for row in rows:
        form, c = LABEL[row["form"]], row["context"]
        family, other = NAMES[row["family"]], LABEL[row["family_form"]]
        cells = " | ".join(family_cell(row, k) for k in METRICS)
        out.append(f"| {form} | {c} | {family} | {other} | {cells} |")
        for k in METRICS:
            n = row[k]["below"]
            if n is None:
                statements.append(f"For {s}, {form} and {c}, the {METRIC[k]} comparison with {family} ({other}) "
                                  f"is missing ({row[k]['reason']}).")
            else:
                statements.append(f"For {s}, {form} and {c}, the manuscript's {METRIC[k]} exceeded {n} of 20 "
                                  f"draws from {family} ({other}).")
    for form in FORMS:
        for c in CONTEXTS:
            known = [r for r in rows if r["family"] in KNOWN and r["form"] == form and r["context"] == c]
            for k in METRICS:
                if not any(r[k]["below"] is not None for r in known):
                    statements.append(f"{s}, {LABEL[form]}, {c}, {METRIC[k]}. "
                                      "No comparison with known word ends available.")
    return [*out, "", f"<details><summary>Counts for each score in {s}</summary>", "",
            *[f"- {x}" for x in statements], "", "</details>", ""]


def findings(summary: Record) -> str:
    strata = summary["strata"]
    out = ["# Predicting spaces inside lines", "", "## Published work", "",
           "P. Feaster (2020, Ruminations on the Voynich Manuscript, part 4) used seven rules on adjacent glyphs.",
           "The rules gave about 95% correct decisions and missed 4.9%.",
           "Without gaps beside e and i, accuracy was 93.2%.",
           "Accuracy and AUC measure different things.", "",
           "L. Rozanova and A. Temerev (2026, arXiv 2608.17096, sections 2.9 and 3) used the pair beside each gap.",
           "They fitted on 15 quires and tested on the other quire in turn. They counted 162,330 gaps.",
           "They reported AUC 0.980 and a 71.9% reduction in cross-entropy.",
           "Their Table 8 compares known texts on a different task. It does not give pair scores for known texts.",
           "We knew these figures before this comparison. See [the source notes](../../research/spaces.md).", "",
           *manuscript_table(strata), "", "## Comparison texts", "",
           "Each cell gives the median with the lowest and highest of 20 draws.",
           "Below counts scores strictly below the manuscript before rounding.",
           "Latin, Italian and the homophonic cipher have known word ends.",
           "The Naibbe family uses Latin, random tables in place of the published ones, and encoder boundaries.",
           "M. A. Greshko made that cipher to write Voynich-like text",
           "(2025, Cryptologia, https://doi.org/10.1080/01611194.2025.2566408).",
           "Its native signs merge some EVA letters in a way of their own, so they match neither form exactly.",
           "The free-space cipher and shuffled lengths are descriptive baselines.",
           "Markov, copying and scrambled texts learn or keep spaces. They are not null models.",
           "A Markov word that did not fit on a line starts the next one, though it was drawn in the earlier context.",
           "Scrambling permutes each piece between two marks. A ? moves with it, so the left-out gaps can move too.",
           ""]
    missing = 0
    for s, data in strata.items():
        rows = data["comparisons"]
        out.extend(family_table(s, rows))
        missing += sum(row[k]["below"] is None for row in rows for k in METRICS)
    out += [f"The tables have {missing} missing score comparisons.", "", "## What this does not show", "",
            "A rank is not a significance test. Draws can share source passages. Alphabets and sign systems differ.",
            "The intervals cover resampling validation sheets only. They omit variation in the fit and the 20 draws.",
            "These scores measure the two predictors. They do not establish how much information spaces carry,",
            "where spaces came from, whether they mark words or whether the text has meaning.", "",
            "## Review and limits of the record", "",
            "This report is interim. A program writes it, so it cannot tell if this run was reviewed.",
            "The README of this folder has the history and the review of the first run (commit 7f75efb).", ""]
    return "\n".join(out)

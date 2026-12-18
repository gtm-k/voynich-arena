"""Rebuild the three paper figures and the grouped-sign appendix from stored results.

From the repository root, run python -IB paper/figures/make_figures.py .
From a separate paper folder, run python -IB figures/make_figures.py ../tree
Requires NumPy, Matplotlib and a local copy of the repository with its frozen models.
"""

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path
from statistics import median, quantiles

HERE = Path(__file__).resolve().parent
# Keep the font cache outside the checkout even if a build is interrupted.
_cache = tempfile.TemporaryDirectory(prefix=".mpl-")
os.environ["MPLCONFIGDIR"] = _cache.name
os.environ["MPLBACKEND"] = "Agg"

WIDTH = 16 / 2.54 * 72  # layout in printer's points
DPI = 200
INK, MUTED, GUIDE, RULE = "#192934", "#455766", "#DFE5E8", "#AFBBC1"
CONTROL, OTHER = "#246499", "#465764"
MANUSCRIPT = {"A": "#AE4610", "B": "#006C61"}
BAND = {"A": "#F7DFD0", "B": "#D1E9E4"}
RULES = {"2.1": "First rule", "2.2": "Second rule"}
LANGUAGES = {"latin": "Latin", "italian": "Italian", "latin_abbr": "Abbreviated\nLatin"}
GROUPS = ("control", "twin", "markov", "copying", "scrambled")

FORMS = {"raw": "Separate signs", "composite": "Grouped signs"}
FAMILIES = {
    "latin": "Plain Latin",
    "italian": "Plain Italian",
    "homophonic": "Homophonic Latin",
    "naibbe": "Latin with random\nNaibbe tables",
    "free": "Enciphered Latin\nwith random spaces",
    "shuffled": "Shuffled word lengths",
    "markov": "Markov text",
    "copying": "Copying",
    "scrambled": "Scrambled words",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def records(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def rescore(folder, cell):
    """Apply the repository's judge to stored keys only. Do not rerun the search."""
    from arena.judge.rule import RULES as scoring_rules
    from arena.judge.rule import ranked
    from arena.lang import load
    from arena.types import Line

    models = [load(lang) for lang in cell["languages"]]
    scores = {rule: {g: [] for g in (*GROUPS, *MANUSCRIPT)} for rule in RULES}
    for path in sorted((folder / "inputs").glob("*.json")):
        given = read(path)
        result = read(folder / "runs" / path.name)
        if result["outcome"] != "done":
            raise ValueError(f"Missing keys for {path}")
        lines = [Line(s, p, tuple(t.split())) for s, p, t in given["judged"]]
        group = given["layout"] if given["group"] == "manuscript" else given["group"]
        for rule in scoring_rules:
            verdict = ranked(result["keys"], lines, models, rule)
            if not verdict.valid or verdict.over is None:
                raise ValueError(f"Invalid score for {path}, rule {rule.name}")
            scores[rule.name][group].append(verdict.over)
    return scores


def conditions(folder):
    """Use final runs only. The published ranges exclude both manuscript texts."""
    ranges = {row["run"]: row for row in read(folder / "ranges.json")}
    final = {item["run"] for item in records(folder / "final_runs.jsonl")
             if item["event"] == "finished"}
    rows = []
    for path in sorted(folder.glob("20*-free-*/run.json")):
        run = read(path)
        if run["run"] not in final or run["mode"] != "final":
            continue
        cell = run["cell"]
        ref = ranges[run["run"]]
        if (cell["settings"]["space_mode"] != "free" or ref["cell"] != cell["name"]
                or run["run"] != path.parent.name):
            raise ValueError(f"Run and range disagree for {path}")
        print(f"Checking saved keys for {cell['name']}...", flush=True)
        computed = rescore(path.parent, cell)
        scores = {}
        for result in read(path.with_name("status.json"))["rules"]:
            rule = result["rule"]
            if result["cell"] != cell:
                raise ValueError(f"Wrong condition in {path.parent}/status.json")
            spans = {}
            for group in GROUPS:
                info = result["groups"][group]
                xs = computed[rule][group]
                lo, hi = min(xs), max(xs)
                if len(xs) != info["required"] or [round(lo, 2), round(hi, 2)] != ref["over"][rule][group]:
                    raise ValueError(f"Stored range disagrees for {path}, {rule}, {group}")
                spans[group] = (lo, *quantiles(xs, n=4, method="inclusive"), hi)
                if (info["valid"] != info["required"] or lo > hi
                        or (hi < 0 and info["hits"])
                        or (group != "control" and lo > 0 and not info["hits"])):
                    raise ValueError(f"Inconsistent range for {cell['name']} {rule} {group}")
            points = {}
            for text in MANUSCRIPT:
                sample = result["manuscript"][text]
                value = sample["over"]  # score minus threshold, distinct from 'margin'
                if sample["outcome"] != "valid" or sample["d"] != (value >= 0):
                    raise ValueError(f"Check manuscript outcome in {path.parent}, rule {rule}")
                observed, = computed[rule][text]
                if not math.isclose(observed, value, abs_tol=1e-6):
                    raise ValueError(f"Stored manuscript score disagrees for {path}, {rule}, {text}")
                points[text] = value
            scores[rule] = spans, points
        rows.append((cell["language"], cell["error"], scores))
    rows.sort(key=lambda row: (list(LANGUAGES).index(row[0]), row[1]))
    if len(rows) != 5 or len({(lang, err) for lang, err, _ in rows}) != len(rows):
        raise ValueError("Expected five distinct final free-solver conditions")
    return rows


def compare_ranges(rows):
    """Check the draft's comparison against the full precision scores."""
    total = below = inside = 0
    for language, error, rules in rows:
        for rule, (spans, points) in rules.items():
            negatives = [spans[key] for key in GROUPS if key != "control"]
            low = min(row[0] for row in negatives)
            high = max(row[-1] for row in negatives)
            for text, value in points.items():
                total += 1
                below += value < spans["control"][0]
                inside += low <= value <= high
                if not any(row[0] <= value <= row[-1] for row in negatives):
                    print(f"{language} {error:.0%}, rule {rule}, sample {text}: "
                          f"{value:.5f} lies outside each individual negative range.")
    print(f"Manuscript points below every control: {below}/{total}. "
          f"Within the combined range of negative comparisons: {inside}/{total}.")


def spaces(folder):
    """Join on family_form: the same native draws appear in both sign panels."""
    summary = read(folder / "summary.json")
    draws = {}
    for d in records(folder / "draws.jsonl"):
        key = d["stratum"], d["family"], d["form"], d["draw"]
        if key in draws:
            raise ValueError(f"Duplicate draw {key}")
        draws[key] = d["scores"]["p1"]["reduction"]
    panels = {}
    for group, stratum in summary["strata"].items():
        for form in FORMS:
            ms = stratum["manuscript"][form]
            score = ms["scores"]["p1"]["reduction"]
            interval = ms["intervals"]["p1"]["reduction"]
            if interval["valid"] != summary["resamples"]:
                raise ValueError(f"Incomplete interval for {group} {form}")
            families = {}
            for row in stratum["comparisons"]:
                if row["form"] != form or row["context"] != "p1":
                    continue
                family = row["family"]
                xs = [draws[group, family, row["family_form"], i] for i in range(1, 21)]
                stats = row["reduction"]
                if (family in families or min(xs) != stats["low"] or max(xs) != stats["high"]
                        or not math.isclose(median(xs), stats["median"])
                        or sum(x < score for x in xs) != stats["below"]):
                    raise ValueError(f"Draws disagree with summary for {group} {form} {family}")
                families[family] = [100 * x for x in xs]
            if families.keys() != FAMILIES.keys():
                raise ValueError(f"Unexpected families for {group} {form}")
            panels[group, form] = (100 * score, [100 * x for x in interval["bounds"]], families)
    return panels


def canvas(height):
    from matplotlib.figure import Figure

    return Figure(figsize=(WIDTH / 72, height / 72), dpi=DPI, facecolor="white")


def label(fig, x, y, words, *, size=8.6, align="center", color=INK, bold=False):
    """Place a label in points measured from the upper left of the page figure."""
    return fig.text(x / WIDTH, 1 - y / (fig.get_figheight() * 72), words,
                    ha=align, va="center", fontsize=size, color=color,
                    weight="bold" if bold else "normal", linespacing=1.13)


def panel(fig, left, top, width, height):
    h = fig.get_figheight() * 72
    ax = fig.add_axes([left / WIDTH, 1 - (top + height) / h, width / WIDTH, height / h])
    ax.spines[:].set_visible(False)
    ax.set_yticks([])
    ax.tick_params(length=0, pad=4, colors=MUTED)
    return ax


def save(fig, name):
    for extension in ("png", "svg"):
        metadata = {"Date": None} if extension == "svg" else None
        fig.savefig(HERE / f"{name}.{extension}", dpi=DPI, facecolor="white",
                    transparent=False, metadata=metadata)


def score_marks(ax, rows, rule, row_height, step):
    for j, (lang, error, by_rule) in enumerate(rows):
        spans, points = by_rule[rule]
        middle = (j + 0.5) * row_height
        key = f"{lang}-{error:.0%}-{rule}".replace("%", "pct")
        for k, group in enumerate(GROUPS):
            y = middle + (k - 3) * step
            color = CONTROL if group == "control" else OTHER
            low, q1, med, q3, high = spans[group]
            ax.plot([low, high], [y, y], color=color, lw=0.85, solid_capstyle="butt",
                    marker="|", ms=3.8, mew=0.85, gid=f"{key}-{group}-range")
            ax.plot([q1, q3], [y, y], color=color, lw=5.0, solid_capstyle="butt",
                    gid=f"{key}-{group}-middle")
            ax.plot(med, y, color="white", marker="|", ms=4.6, mew=0.7,
                    gid=f"{key}-{group}-median")
        for k, (text, marker) in enumerate(zip(MANUSCRIPT, ("o", "D"), strict=True)):
            ax.plot(points[text], middle + (k + 2) * step, ls="none", marker=marker,
                    ms=5.5 if text == "A" else 5, mew=0, color=MANUSCRIPT[text],
                    gid=f"{key}-text-{text}")


def figure1(rows):
    from matplotlib.lines import Line2D

    # Both rules use the same distance per score unit, with different limits.
    limits = {"2.1": (-0.55, 3.4), "2.2": (-3.22, 1.6)}
    ticks = {"2.1": range(4), "2.2": range(-3, 2)}
    left, gap, top = 137, 19, 25
    label_x = (left + WIDTH - 7) / 2
    step, row_height = 10.3, 83
    height = row_height * len(rows)
    unit = (WIDTH - left - gap - 7) / sum(b - a for a, b in limits.values())
    fig = canvas(top + height + 36)
    label(fig, 5, 11, "Condition", size=9.2, bold=True, align="left")
    label(fig, left - 9, 11, "Input", size=9.2, align="right", bold=True)
    for j, (language, error, _) in enumerate(rows):
        middle = top + (j + 0.5) * row_height
        label(fig, 5, middle - 7, LANGUAGES[language], align="left", bold=True)
        label(fig, 5, middle + (12 if language == "latin_abbr" else 6),
              f"{error:.0%} errors added", color=MUTED, align="left", size=8.3)
        for k, group in enumerate((*GROUPS, *MANUSCRIPT)):
            text = {"twin": "shuffled", "markov": "Markov",
                    "A": "sample A", "B": "sample B"}.get(group, group)
            color = MANUSCRIPT.get(group, CONTROL if group == "control" else INK)
            label(fig, left - 9, middle + (k - 3) * step, text, color=color, align="right")
    for rule, name in RULES.items():
        lo, hi = limits[rule]
        width = unit * (hi - lo)
        ax = panel(fig, left, top, width, height)
        ax.set_gid(f"rule-{rule}")
        ax.set(xlim=(lo, hi), ylim=(height, 0), xticks=list(ticks[rule]))
        label(fig, left + width / 2, 11, name, size=9.6, bold=True)
        for x in ticks[rule]:
            ax.axvline(x, lw=0.95 if x == 0 else 0.45, color=INK if x == 0 else GUIDE,
                       zorder=0, gid=f"rule-{rule}-tick-{x}")
        score_marks(ax, rows, rule, row_height, step)
        start = 5 if rule == "2.1" else left
        for j in range(len(rows) + 1):
            y = 1 - (top + j * row_height) / (fig.get_figheight() * 72)
            fig.add_artist(Line2D([start / WIDTH, (left + width) / WIDTH], [y, y],
                                  transform=fig.transFigure, lw=0.5, color=RULE))
        left += width + gap
    label(fig, label_x, top + height + 26,
          "Score minus threshold (bits per letter)", size=9.6)
    save(fig, "figure1")


def figure2(data):
    """Show the counts and unweighted proportions. Lines connect points on one sheet."""
    from matplotlib.lines import Line2D
    from matplotlib.ticker import PercentFormatter

    records = sorted(data["by_sheet"].items())
    totals = [sum(col) for col in zip(*data["by_sheet"].values(), strict=True)]
    keys = ("places", "hits", "spaces", "hits_at_spaces")
    if len(records) != data["sheets"] or totals != [data[k] for k in keys]:
        raise ValueError("Counts by sheet disagree with the primary totals")
    records.append(("Pooled", totals))
    top, left, step = 36, 180, 19
    width = WIDTH - left - 10
    height = step * len(records)
    fig = canvas(top + height + 27)
    ax = panel(fig, left, top, width, height)
    ax.set(xlim=(-1.5, 51.5), ylim=(len(records), 0), xticks=range(0, 51, 10))
    ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=GUIDE, lw=0.55)
    label(fig, 6, 21, "Sheet", align="left", size=9, bold=True)
    label(fig, left + width / 2, 21, "Words beginning with y and a tall sign",
          size=9.5, bold=True)
    for x, head, marker, fill in [(78, "After a\nmark", "D", CONTROL),
                                 (142, "After an\nordinary space", "o", "white")]:
        label(fig, x, 13, head, size=8.6, bold=True)
        fig.add_artist(Line2D([x / WIDTH], [1 - 28 / (fig.get_figheight() * 72)],
                              marker=marker, ms=5, mfc=fill, mec=INK, mew=0.8,
                              ls="none", transform=fig.transFigure))
    for i, (sheet, (marks, hits, spaces, other)) in enumerate(records):
        y = i + 0.5
        pooled = i == len(records) - 1
        line_y = 1 - (top + step * i) / (fig.get_figheight() * 72)
        fig.add_artist(Line2D([5 / WIDTH, (WIDTH - 7) / WIDTH], [line_y, line_y],
                              transform=fig.transFigure, color=RULE if pooled or not i else GUIDE,
                              lw=0.85 if pooled or not i else 0.4))
        label(fig, 6, top + y * step, sheet, align="left", bold=True, size=8.8)
        for x, num, den in [(78, hits, marks), (142, other, spaces)]:
            label(fig, x, top + y * step, f"{num} of {den:,}", size=8.7, bold=pooled)
        a, b = 100 * hits / marks, 100 * other / spaces
        if max(a, b) > 50 or min(a, b) < 0:
            raise ValueError(f"Share outside figure for {sheet}")
        # Vertically separate the symbols even when both rates are exactly zero.
        ax.plot([a, b], [y - 0.20, y + 0.20], lw=1, color=RULE, gid=f"pair-{sheet}")
        ax.plot(a, y - 0.20, marker="D", ms=5, mfc=CONTROL, mec=INK, mew=0.8,
                ls="none", gid=f"marks-{sheet}")
        ax.plot(b, y + 0.20, marker="o", ms=5, mfc="white", mec=INK, mew=1.0,
                ls="none", gid=f"spaces-{sheet}")
    ax.axhline(len(records), lw=0.6, color=RULE, clip_on=False)
    save(fig, "figure2")


def stack(xs, scale, spacing=1.76):
    """Pack dots vertically, leaving their horizontal data coordinates unchanged."""
    placed = []
    offsets = [0.0] * len(xs)
    for i in sorted(range(len(xs)), key=xs.__getitem__):
        x = xs[i] * scale
        neighbours = [(x - u, v) for u, v in placed if x - u < spacing]
        candidates = [0.0]
        for dx, v in neighbours:
            dy = math.sqrt(spacing**2 - dx**2)
            candidates.extend((v + dy, v - dy))
        y = min((z for z in candidates
                 if all(math.hypot(dx, z - v) >= spacing - 1e-8 for dx, v in neighbours)),
                key=abs)
        placed.append((x, y))
        offsets[i] = y
    centre = (max(offsets) + min(offsets)) / 2
    return [y - centre for y in offsets]


def prediction_labels(fig, panels, form, left, width, gap):
    label(fig, 5, 12, FORMS[form], align="left", size=9.6, bold=True)
    label(fig, 5, 27, "Comparison text", align="left", size=8.9, color=MUTED)
    for j, group in enumerate(MANUSCRIPT):
        score, bounds, _ = panels[group, form]
        middle = left + j * (width + gap) + width / 2
        label(fig, middle, 12, f"Currier {group}", bold=True, size=10.5)
        label(fig, middle, 27, f"Manuscript {score:.1f}%  ({bounds[0]:.1f} to {bounds[1]:.1f}%)",
              size=8.5, color=MANUSCRIPT[group])


def figure3(panels, form, name):
    """Three aligned scales devote the most space to the manuscript comparison."""
    left, gap = 112, 19
    width = (WIDTH - left - gap - 12) / 2
    blocks = [
        (("markov", "naibbe", "copying"), (55, 85), range(55, 86, 5)),
        (("italian", "latin", "homophonic", "scrambled"), (5, 50), (5, 15, 25, 35, 45)),
        (("shuffled", "free"), (-2, 3), range(-2, 4)),
    ]
    step, gap_y, top = 40, 32, 39
    fig = canvas(top + step * len(FAMILIES) + gap_y * (len(blocks) - 1) + 44)
    prediction_labels(fig, panels, form, left, width, gap)
    for block, (keys, (lo, hi), ticks) in enumerate(blocks):
        height = step * len(keys)
        scale = width / (hi - lo)
        for j, group in enumerate(MANUSCRIPT):
            score, bounds, families = panels[group, form]
            x = left + j * (width + gap)
            prefix = f"{group}-{form}-{block}"
            ax = panel(fig, x, top, width, height)
            ax.set_gid(prefix)
            ax.set(xlim=(lo, hi), ylim=(height, 0), xticks=list(ticks))
            if block == 0:
                ax.axvspan(*bounds, fc=BAND[group], ec="none", gid=f"{prefix}-interval")
                ax.axvline(score, lw=1.3, color=MANUSCRIPT[group], gid=f"{prefix}-score", zorder=2)
            for t in ticks:
                ax.axvline(t, lw=1.0 if t == 0 else 0.45, color=MUTED if t == 0 else GUIDE,
                           ls="--" if t == 0 else "-", zorder=0)
            for i, key in enumerate(keys):
                y = step * (i + 0.5)
                if j == 0:
                    label(fig, left - 10, top + y, FAMILIES[key], size=8.8, align="right")
                xs = families[key]
                if min(xs) < lo or max(xs) > hi:
                    raise ValueError(f"Scores outside scale for {group}, {form}, {key}")
                offsets = stack(xs, scale, spacing=3.2)
                if max(abs(dy) for dy in offsets) + 2 >= step / 2:
                    raise ValueError(f"Dots would overlap neighbouring rows for {group}, {form}, {key}")
                ax.plot(xs, [y + d for d in offsets], marker="o", ls="none", ms=3.05,
                        color=INK, mec="white", mew=0.25, gid=f"{prefix}-{key}", zorder=3)
                ax.axhline(step * i, color=GUIDE, lw=0.5, clip_on=False, zorder=0)
                if key == "markov":
                    inside = sum(bounds[0] <= v <= bounds[1] for v in xs)
                    print(f"{group} {form}: {inside}/{len(xs)} Markov scores in the band.")
            ax.axhline(height, color=RULE, lw=0.65, clip_on=False)
        top += height + gap_y
    label(fig, (WIDTH + left - 12) / 2, top + 1, "Reduction in log loss (%)", size=9.6)
    save(fig, name)


def main():
    from matplotlib import rcParams

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path, help="directory containing results/")
    repository = parser.parse_args().repository.resolve()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(repository))
    results = repository / "results"
    rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.6,
                     "text.color": INK, "axes.labelcolor": INK,
                     "svg.hashsalt": "voynich-paper", "svg.fonttype": "path"})
    rows = conditions(results / "a")
    compare_ranges(rows)
    marks = read(results / "g" / "restart.json")["primary"]
    panels = spaces(results / "i")
    figure1(rows)
    figure2(marks)
    figure3(panels, "raw", "figure3")
    figure3(panels, "composite", "figure3-grouped")


if __name__ == "__main__":
    main()

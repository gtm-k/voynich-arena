"""Power on the fixed design. Donors never come from a tested sheet."""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass

from arena.core.ivtff import Page
from routes.d.match import mapping, stats
from routes.d.match.common import MEASURES, SEEDS, Pair, Row, Rows

WANTED = (0, 10, 25, 50)
RUNS = 200


@dataclass
class Donors:
    labels: list[str]
    pages: list[list[str]]


def donors(pages: list[Page], sheets: dict[str, str], used: set[str]) -> Donors:
    other = [p for p in pages if sheets[p.name] not in used]
    sources = [(sheets[p.name], s) for p in other for line in p.lines
               if line.kind.startswith("L") and (s := mapping.label(line))]
    label_sheets = {q for q, _ in sources}
    paragraphs = [words for p in other if sheets[p.name] not in label_sheets and (words := mapping.paragraph(p))]
    return Donors([s for _, s in sources], paragraphs)


def independent(pairs: list[Pair], count: int, rng: random.Random) -> list[Pair]:
    """Shuffle, then seek the requested number of disjoint edges. Keep the most possible up to that number."""
    edges = pairs.copy()
    rng.shuffle(edges)
    best: list[Pair] = []

    def visit(left: list[Pair], picked: list[Pair]) -> None:
        nonlocal best
        if len(picked) > len(best):
            best = picked
        degree = Counter(k for edge in left for k in edge)
        if len(best) >= count or len(picked) + len(degree) // 2 <= len(best):
            return
        pivot = min(degree, key=lambda k: degree[k])
        for edge in left:
            if pivot in edge:
                visit([(a, b) for a, b in left if a not in edge and b not in edge], [*picked, edge])
                if len(best) == count:
                    return
        visit([edge for edge in left if pivot not in edge], picked)

    visit(edges, [])
    return best


def copy_word(word: str, rng: random.Random, alphabet: str) -> str:
    if rng.random() < .5:
        i = rng.randrange(len(word))
        return word[:i] + rng.choice(alphabet.replace(word[i], "")) + word[i + 1:]
    return word


def target(n: int, percent: int) -> int:
    return (n * percent + 50) // 100


def plant(rows: Rows, groups: stats.Design, labels: dict[str, str], pages: stats.Words,
          percent: int, rng: random.Random, alphabet: str) -> dict[str, int]:
    zodiac, plants = groups["M1"].yes, groups["M2"].yes
    chosen = independent(zodiac, target(len(zodiac), percent), rng)
    for a, b in chosen:
        if rng.randrange(2):
            a, b = b, a
        labels[b] = copy_word(labels[a], rng, alphabet)
    parts = rng.sample(plants, target(len(plants), percent))
    for a, b in parts:
        pages[rows[b]["page"]].append(copy_word(labels[a], rng, alphabet))
    return {"M1": len(chosen), "M2": len(parts)}


def simulate(rows: Rows, groups: stats.Design, catalog: tuple[list[Page], dict[str, str]]) -> Row:
    objects = {m: groups[m].labels(m) for m in MEASURES}
    plants = {y for _, y in groups["M2"].yes + groups["M2"].no}
    targets = sorted({rows[k]["page"] for k in plants})
    used = {rows[k]["sheet"] for k in plants.union(*objects.values())}
    pool = donors(*catalog, used)
    choices = {"M1": pool.labels, "M2": [s for s in pool.labels if len(s) >= 4]}
    alphabet = "".join(sorted(set("".join(pool.labels))))
    if ((any(objects.values()) and len(alphabet) < 2) or (targets and not pool.pages)
            or any(objects[m] and not choices[m] for m in MEASURES)):
        raise ValueError("insufficient other open sources")
    result: Row = {"M1": [], "M2": [], "donor_labels": len(pool.labels), "donor_pages": len(pool.pages),
                   "excluded_sheets": sorted(used), "seed": SEEDS["power"]}
    rng = random.Random(SEEDS["power"])
    for percent in WANTED:
        significant: Counter[str] = Counter()
        failures: dict[str, Counter[str]] = {m: Counter() for m in MEASURES}
        copies: dict[str, list[int]] = {m: [] for m in MEASURES}
        for _ in range(RUNS):
            labels = {k: rng.choice(choices[m]) for m in MEASURES for k in objects[m]}
            pages = {p: rng.choice(pool.pages).copy() for p in targets}
            reached = plant(rows, groups, labels, pages, percent, rng, alphabet)
            scores = stats.evaluate(rows, groups, labels, pages, rng.getrandbits(63))
            for m in MEASURES:
                copies[m].append(reached[m])
                if "p" not in scores[m]:
                    failures[m][scores[m]["reason"]] += 1
                elif scores[m]["p"] <= .05:
                    significant[m] += 1
        for m in MEASURES:
            n = len(groups[m].yes)
            counts = copies[m]
            planted = {"least": min(counts), "mean": sum(counts) / RUNS, "most": max(counts)}
            possible = n and (not percent or planted["most"] > 0)
            result[m].append({"wanted": percent, "matches": n, "planted": planted,
                              "reached": {k: v / n for k, v in planted.items()} if possible else "not possible",
                              "runs": RUNS, "significant": significant[m], "untestable": sum(failures[m].values()),
                              "reasons": dict(failures[m])})
    return result

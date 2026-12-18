"""Prospective address challenges on the open transcriptions. No photographic outcomes."""

import random
from collections import Counter
from functools import lru_cache

from routes.v import address, packets, reader
from routes.v.design import SEED, Row

REPEATS = 50
SAMPLES = 1024
MODES = ("substitution", "omission", "insertion", "mixed")
Sign = tuple[str, int]  # EVA and original raw offset. An insertion has no physical box.
Stream = list[Sign]


def streams(text: str, at: int) -> tuple[Stream, Stream]:
    """Read from the gap outwards. Keep the rest of the line for replenishment."""
    left = [(m.group(), m.start()) for m in address.SIGN.finditer(text, 0, at)]
    right = [(m.group(), m.start()) for m in address.SIGN.finditer(text, at)]
    return left[::-1], right


@lru_cache(maxsize=256)
def alphabet(page: address.Page) -> tuple[str, ...]:
    return tuple(sorted({s for line in page for s in address.SIGN.findall(line)} - {"?"}))


def draw(rng: random.Random, stream: Stream, symbols: tuple[str, ...], rate: float, mode: str) -> Stream:
    """One independent opportunity per physical sign, including those read after an omission."""
    seen: Stream = []
    for sign, offset in stream:
        if rng.random() < rate:
            error = rng.choice(MODES[:3]) if mode == "mixed" else mode
            if error == "omission":
                continue
            extra = rng.choice(symbols)
            if error == "substitution":
                while extra == sign:
                    extra = rng.choice(symbols)
                sign = extra
            else:
                seen.append((extra, -1))
        seen.append((sign, offset))
        if len(seen) >= 7:
            break
    return seen[:7]


def locate(site: Row, window: Stream) -> bool | None:
    """Return correct, wrong or rejected. Check BOTH original offsets, never the new indices."""
    pair = packets.align(site, [dict(sign=s, box=[i]) for s, i in window])
    if pair is None:
        return None
    start = site["start"]
    return pair == [[start], [start + len(site["pair"][0])]]


@lru_cache(maxsize=2048)
def success(page: address.Page, pos: address.Position, p: float, samples: int) -> float:
    """Estimate a site's correct-pair probability with independent mixed readings."""
    n, at = pos
    line = page[n]
    left, right = streams(line, at)
    symbols = alphabet(page)
    rng = random.Random(f"{SEED}:{line}:{at}:{p}")
    ok = 0
    cache: dict[tuple[str, ...], int | None] = {}
    for _ in range(samples):
        window = draw(rng, left, symbols, 1 - p, "mixed")[::-1] + draw(rng, right, symbols, 1 - p, "mixed")
        signs = tuple(s for s, _ in window)
        if signs not in cache:
            cache[signs] = address.split(page, pos, signs)
        i = cache[signs]
        if i is not None:
            ok += window[i][1] == left[0][1] and window[i + 1][1] == at
    return ok / samples


def probability(site: Row, p: float) -> float:
    page, pos = packets.target(site)
    return success(page, pos, p, SAMPLES if "copy" in site else 8 * SAMPLES)


def challenge(plan: Row, source: str = "ZL") -> Row:
    """Preserve the wrong-band and next-space probes as well as the intended-address trials."""
    data = reader.corpus(source)
    sites = plan.get("sites", {})
    targets = [
        (x["page"], x["line"], x["start"] + len(x["pair"][0]), x)
        for x in sites.values()
        if x["page"] != "plant" and not x["copy"]
    ]
    if not sites:
        for item in plan["pages"].values():
            page = item["page"]
            if item["copy"] or len(data[page]) != item["lines"]:
                continue
            targets.extend((page, n, j, {}) for n, line in enumerate(data[page], 1) for j in line["marks"])
    rng = random.Random(SEED + 4300 + plan.get("test", 1))
    counts: dict[str, Counter[str]] = {}
    scenarios = [("clean", 0)] + [(mode, rate) for mode in MODES for rate in (3, 6, 10)]
    for name, n, j, site in sorted(targets, key=lambda v: v[:3]):
        lines = data[name]
        symbols = alphabet(tuple(x["text"] for x in lines))
        other = n % len(lines) + 1
        nxt = next((v for v in lines[n - 1]["spaces"] if v > j), None)
        probes = [("intended", n, j)]
        if other != n and len(lines[other - 1]["text"]) > 1:
            probes.append(("wrong_line", other, min(j, len(lines[other - 1]["text"]) - 1)))
        if nxt:
            probes.append(("next_space", n, nxt))
        for kind, band, at in probes:
            left, right = streams(lines[band - 1]["text"], at)
            for mode, rate in scenarios:
                key = f"{kind}_{mode}_{rate}"
                c = counts.setdefault(key, Counter(offered=0, accepted=0, wrong=0))
                for _ in range(REPEATS if rate else 1):
                    a = draw(rng, left, symbols, rate / 100, mode)[::-1]
                    b = draw(rng, right, symbols, rate / 100, mode)
                    c["offered"] += 1
                    if site:
                        correct = locate(site, a + b)
                        if correct is None:
                            continue
                        wrong = band != n or not correct
                    else:
                        mark = dict(before="".join(s for s, _ in a)[-6:], after="".join(s for s, _ in b)[:6])
                        joined = reader.join(lines, n, mark)
                        if joined is None:
                            continue
                        wrong = band != n or joined != at
                    c["accepted"] += 1
                    c["wrong"] += int(wrong)
    return {name: dict(c) for name, c in counts.items()}

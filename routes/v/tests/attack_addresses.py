"""Black-box attack. Run with python -m routes.v.tests.attack_addresses. No calls or photos."""

import json
import re
from collections import Counter
from pathlib import Path

from routes.v import packets, reader
from routes.v.design import Row

ROOT = Path(__file__).resolve().parents[3] / "results/v"


def attack() -> None:
    for deck, source in (("reader", "ZL"), ("reader", "IT"), ("locations-2", "ZL"), ("locations-3", "ZL")):
        plan = json.loads((ROOT / f"{deck}.json").read_bytes())
        lines = reader.corpus(source)
        cases: list[tuple[list[Row], int, int, Row]] = []
        if deck == "reader":
            for page in plan["pages"].values():
                bands = lines[page["page"]]
                if not page["copy"] and len(bands) == page["lines"]:
                    cases.extend((bands, n, j, {}) for n, row in enumerate(bands, 1) for j in row["marks"])
        else:
            for site in plan["sites"].values():
                if site["page"] != "plant" and not site["copy"]:
                    cases.append((lines[site["page"]], site["line"], site["start"] + len(site["pair"][0]), site))
        counts: Counter[str] = Counter()
        for bands, n, gap, site in cases:
            text = bands[n - 1]["text"]
            # Keep original ink coordinates. No matcher or noise-generator helpers.
            ink = [(m.group(), m.start()) for m in re.finditer(r"c[ktpf]h|[cs]h|.", text)]
            pivot = next(i for i, (_, x) in enumerate(ink) if x == gap)
            for left in (True, False):
                side = ink[:pivot][::-1] if left else ink[pivot:]
                for i, (glyph, _) in enumerate(side[:7]):
                    for kind, change in (
                        ("omit", side[i + 1 :]),
                        ("double", [(glyph, -1)] + side[i:]),
                        ("omit_two", side[i + 2 :]),
                    ):
                        if kind == "omit_two" and i + 1 == len(side):
                            continue
                        edited = (side[:i] + change)[:7]
                        a = edited[::-1] if left else ink[max(0, pivot - 7) : pivot]
                        b = ink[pivot : pivot + 7] if left else edited
                        counts["offered"] += 1
                        if site:
                            pair = packets.align(site, [dict(sign=g, box=[x]) for g, x in a + b])
                            if pair is None:
                                continue
                            wrong = pair != [[ink[pivot - 1][1]], [gap]]
                        else:
                            mark = dict(before="".join(g for g, _ in a)[-6:], after="".join(g for g, _ in b)[:6])
                            at = reader.join(bands, n, mark)
                            if at is None:
                                continue
                            wrong = at != gap
                        counts[kind] += 1
                        counts[kind + "_wrong"] += wrong
        print(deck, source, dict(counts), flush=True)


if __name__ == "__main__":
    attack()

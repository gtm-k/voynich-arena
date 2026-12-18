"""The exploratory report has no arena status."""
from __future__ import annotations

import json

from routes.d.match.common import MEASURES, Row, Rows


def findings(result: Row, simulations: Row, rows: Rows) -> str:
    unclear = {k for pair in result["matches"] for k in pair if rows[k]["state"] == "unclear"}
    lines = ["# Route D2. Do drawings that match carry similar labels?", "", result["result"], "",
             "Interim. Opinion of the other model — not yet checked.", "",
             f"Both sessions named {len(result['matches'])} pairs. Distinct unclear objects in these pairs — "
             f"{len(unclear)}.", "",
             "Both matchers use the same model (Astra) on the same pictures.",
             "Agreement shows only that an answer repeats under other names and in another order.",
             "The same agreement can arise by chance or from a shared error.",
             "Astra also built the code. The Codex reviewer is the same model.", "",
             "“Non-match” means “named by neither session”. It does not mean “judged different”.",
             "The rows show which figures share a sign. Matches in one row are not independent.",
             "The earlier test used cuts of one drawing. It did not measure skill at matching across drawings.", ""]
    for kind, counts in result["counts"].items():
        lines.append(f"- {kind} — {counts['objects']} objects. {json.dumps(counts['states'])}. "
                     f"Reasons {json.dumps(counts['reasons'])}.")
        lines.append(f"  Hands {json.dumps(counts['hands'])}. "
                     f"Label exclusions {json.dumps(counts['label_exclusions'])}.")
        if "paragraphs" in counts:
            lines.append(f"  Paragraph counts on known pages {json.dumps(counts['paragraphs'])}.")
    for m in MEASURES:
        r = result[m]
        lines += ["", f"## {m}", "", f"Pairs named by each group of sessions {json.dumps(result['votes'][m])}.",
                  f"{r['matches']} matches and {r['non_matches']} non-matches in the test.",
                  f"Excluded pairs by reason {json.dumps(r['excluded'])}.", "",
                  f"{r['assignments']} distinct assignments. Blocks {json.dumps(r['blocks'])}.", ""]
        if "p" in r:
            lines += [f"{r['result']}. Corrected p = {r['p']:.4f}.",
                      f"Difference {r['statistic']:.6g}. Null mean {r['null_mean']:.6g}. "
                      f"Null SD {r['null_sd']:.6g}. {r['draws']} draws."]
        else:
            lines.append(f"Not testable. Reason — {r['reason']}.")
            if "null_mean" in r:
                lines.append(f"Difference {r['statistic']:.6g}. Null mean {r['null_mean']:.6g}.")
            else:
                lines.append("Null mean unavailable.")
        lines += ["", "Power on other open sheets. The 0% row gives false alarms. Each row has 200 simulations.", "",
                  "| Wanted | Copies (least / mean / most) | Least reached | Mean reached | Most reached | "
                  "Corrected p ≤ 0.05 | Could not test |",
                  "|---|---|---|---|---|---|---|"]
        for row in simulations[m]:
            got = row["reached"]
            keys = ("least", "mean", "most")
            copies = " / ".join(f"{row['planted'][k]:g}" for k in keys)
            shares = " | ".join(got if isinstance(got, str) else f"{got[k]:.2%}" for k in keys)
            lines.append(f"| {row['wanted']}% | {copies} | {shares} | "
                         f"{row['significant']} | {row['untestable']} |")
    lines += ["", "A miss excludes nothing. This test assigns no meaning to any word.", "",
              "## All pairs named by both sessions", ""]
    lines += [f"- {x} and {y}" for x, y in result["matches"]] or ["None."]
    return "\n".join(lines) + "\n"

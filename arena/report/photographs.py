"""The photograph results, from the closing replay and two later inspections of the same lines."""
from __future__ import annotations

import importlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from arena.judge import records
from arena.report import observers

Detail = tuple[str, str, str]


def verify_layout(root: Path, counts: observers.Counts, stored: bytes) -> None:
    """Replay in the requested tree. The route's CLI otherwise uses its own checkout."""
    closing = importlib.import_module("routes.v.closing")
    record, rows = closing.collect_with_differences(root)
    expected = json.dumps(record, indent=1, allow_nan=False) + "\n"
    if stored != expected.encode():
        raise ValueError("closing.json failed the Route V closing record replay")
    if len(rows) != len(counts) or any(counts.get((p, i), ())[:2] != (a, z) for p, i, a, z in rows):
        raise ValueError("differences.md disagrees with the frozen layout and ZL")


def _experiments(folder: Path, closed: dict[str, Any], disputed: int) -> list[Detail]:
    layout = closed["layout"]
    zl, repeat = layout["ZL"]["total"], layout["repeat"]
    masked = records.read(folder / "design.json")["mask"]
    starts, gaps = closed["starts"], closed["test_3"]
    controls = starts["strict"]["controls"]
    retained, passed = closed["test_2"]["powered_of_joint_passes_at_97_percent"]
    hits, pairs = gaps["inverse_orders"]["all"]
    mask_opinion = closed["mask_opinion_of_the_other_model"]
    mask_note = ("The separate opinion on the mask test is still pending." if mask_opinion == "not yet checked"
                 else f"The other model's opinion on the mask test was “{mask_opinion}”.")
    answer = "It contained only question marks. " if starts["valid_answer_all_unknown"] else ""
    return [
        ("Where the writing breaks", "closing.json",
         f"Astra and ZL both marked a break on {zl['both']} of {zl['either']} lines where either did. "
         f"They gave the same count on {zl['either'] - disputed} of those lines. "
         f"Across all comparable lines the counts matched on {zl['same_count']:,} of {zl['compared']:,}. "
         f"Most had no break. Astra skipped {zl['skipped']} of {zl['offered']:,} lines."),
        ("What Astra saw", "score-1b.json",
         f"Astra saw {layout['pages']} anonymous page photographs from {layout['sheets']} sheets. "
         "Numbered guides used ZL line counts. Astra marked both edges of each drawing that crossed the band "
         "of small signs with writing on both sides. The answers were fixed before comparison. "
         f"Astra flagged {layout['recognised_pages']} pages as familiar. "
         f"It marked {layout['correct_control_items']} of {layout['offered_control_items']} constructed control "
         f"items correctly. Counts matched on {repeat['same_count']} of {repeat['compared']} comparable lines "
         f"on {layout['repeat_pages']} repeated pages. The edge tolerance was 1.5% of page width."),
        ("Could the writing be hidden?", "design.json",
         f"The colour filter lost {masked['each'] - masked['cross_correct']} of {masked['each']} unpainted "
         f"crossings. The masked test stopped. {mask_note}"),
        ("Was y followed by k, t, p or f more common after a drawing than after a space?", "closing.json",
         f"The last pilot scored {controls['correct_letters']} of {controls['letters']:,} control signs under "
         f"the strict rule. Of {controls['n']} control strips, {controls['lost']} were lost and "
         f"{controls['unclear']} were unclear. Only {starts['valid_calls']} of {starts['calls']} calls returned "
         f"a valid answer. {answer}The pilot needed {starts['required']:.0%}. "
         "The main comparison of word beginnings never ran."),
        ("Was the next gap inside a word or between words?", "closing.json",
         f"At 97% simulated accuracy, only {retained / passed:.2%} of trials that passed the controls kept enough "
         "comparisons. The design required 80%, so the test stopped before observation."),
        ("Could neighbouring signs predict gap width?", "closing.json",
         f"A narrower left sign predicted the wider gap in {hits} of {pairs} control pairs, above the "
         f"{gaps['veto']:.0%} limit. Width used the declared box divided by printed body height, with half credit "
         "for ties. The revised test stopped before any calls."),
    ]


def summaries(root: Path) -> list[Detail]:
    folder = root / "results/v"
    counts = observers.differences(folder / "differences.md")
    path = folder / "closing.json"
    if path.is_symlink():
        raise ValueError("closing.json must be a regular file")
    stored = path.read_bytes()
    verify_layout(root, counts, stored)
    closed = json.loads(stored)
    second = observers.second_look(folder, counts)
    if (folder / "second-look.md").read_text(encoding="utf-8") != observers.markdown(second):
        raise ValueError("second-look.md differs from the recorded replies or informed judgments")
    votes = Counter(v for _, _, v in counts.values())
    return [
        *_experiments(folder, closed, len(counts)),
        ("An informed look after scoring", "differences.md",
         f"Astra inspected the {len(counts)} differences with the photographs, guides, counts and ZL text in view. "
         f"It favoured its own count on {votes['Astra']} lines and ZL on {votes['ZL']} lines, leaving "
         f"{votes['open']} open. This was an informed judgment."),
        ("What the observers received", "second-look.json", second.brief()),
        ("The second look", "second-look.md", " ".join(filter(None, (second.result(), second.disagreements())))),
        ("What agreement means", "second-look.md",
         "The observers used a rule that ignores holes. ZL can mark damage, as at the hole on f99v. "
         f"{second.alignment()} Agreement supports using ZL marks to find interrupted lines in Route G. "
         f"It cannot establish a ZL error or identify signs after drawings. {observers.SHARED_ERRORS} "
         "The two later inspections changed no score. The file findings.md is the record at closure. "
         "The file second-look.md came later."),
    ]

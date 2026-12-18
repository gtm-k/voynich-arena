"""The run itself: the jobs reach worker processes, and a thin group gives no number."""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

from routes.g.run import by_kind, inside_line
from routes.g.tests.synth import linked_text
from routes.g.text import CERTAIN, UNCERTAIN


def test_jobs_run_in_worker_processes_and_give_plain_json() -> None:
    lines = linked_text(17, frozenset())[:60]
    with ProcessPoolExecutor(1) as pool:
        found = pool.submit(by_kind, lines, True).result()
        pooled = pool.submit(inside_line, lines).result()
    assert found["link"]["gap"]["status"] == "no support" and "value" not in found["link"]["gap"]
    assert found["certain_minus"]["gap"] == {"status": "no support"}
    assert found["matched"]["gap"]["certain"] == {"status": "no support"}
    json.dumps([found, pooled], allow_nan=False)


def test_a_kind_with_no_readable_junction_gives_counts_only() -> None:
    """Such a group has no information at all, and the result must still be plain JSON."""
    lines = [replace(ln, words=tuple(w[:-1] + "?" for w in ln.words), runs_on=False,
                     gaps=tuple(CERTAIN for _ in ln.gaps)) for ln in linked_text(18, frozenset(), sheets=6)]
    found = by_kind(lines, True)
    assert found["link"]["certain"] == {"status": "no support", "junctions": 0, "sheets": 0,
                                        "dropped_unreadable": 6 * 40 * 7}
    assert found["link"]["uncertain"]["junctions"] == 0
    json.dumps(found, allow_nan=False)


def test_fewer_than_five_sheets_give_a_value_without_an_interval() -> None:
    found = by_kind(linked_text(19, frozenset({CERTAIN}), sheets=3), True)
    for part in (found["link"][CERTAIN], found["certain_minus"][UNCERTAIN],
                 found["matched"][UNCERTAIN]["certain_minus_this_kind"]):
        assert part["status"] == "too few sheets" and "value" in part and "low" not in part

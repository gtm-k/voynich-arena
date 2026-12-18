"""python -m routes.d.inventory STEP --photos FOLDER

Steps in order, after routes.d.inventory.detect has the first photos: collect, crops, calibration, ask (in one queue:
calibration, space audit, and the photos that are still open), collect, crops, masks, prompts, spaces, counts.
Then calibration-b, ask-b and measures. When Fable has answered: take-in RUN TRANSCRIPT START. Then the second mask
round: ask-repaint, paint-again, masks-2, prompts, take-in. Last: scores, which also writes usable_crops.json and
usable_map.json; then compare-photos, and scores again.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from routes.d.inventory import crops, detect, measures, steps
from routes.d.inventory.calls import run_jobs, stored_reply


def ask(jobs: list[Any]) -> dict[str, Any]:
    todo = [j for j in jobs if stored_reply(detect.OUT, j.run_id) is None]
    done = run_jobs(todo, detect.OUT, detect.INPUTS)
    return {k: o.record.outcome for k, o in done.items()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step")
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--photos", type=Path, default=detect.ROOT / "data/open/images")
    ap.add_argument("--attempt", type=int, default=1)
    a = ap.parse_args()
    if a.step == "take-in":
        run, transcript, start = a.rest
        o = steps.take_in(run, Path(transcript), start, a.attempt)
        got: Any = {"outcome": o.record.outcome, "faults": o.record.faults}
    elif a.step == "scores":
        rounds = [n for n, plan in steps.MASK_PLAN.items() if (steps.OUT / plan).exists()]
        got = {"astra": steps.score_both(), "fable": steps.score_both("fable-"),
               "mask_check": {n: steps.score_mask_check(n) for n in rounds}}
        steps.save("scores.json", got)
        got["usable_crops"] = steps.write_usable(a.photos)
    else:
        got = {"collect": steps.collect, "calibration": lambda: steps.build_calibration(a.photos),
               "crops": lambda: len(crops.make(detect.OUT, a.photos, steps.CROPS)["crops"]),
               "masks": lambda: steps.build_mask_check(a.photos), "prompts": steps.write_prompts,
               "ask": lambda: ask([*steps.calibration_jobs(), *steps.space_jobs(a.photos),
                                   *detect.all_jobs(a.photos, 4, detect.audit_photos())]),
               "calibration-b": lambda: steps.build_calibration_b(a.photos),
               "ask-repaint": lambda: ask(steps.repaint_jobs(a.photos)),
               "compare-photos": lambda: steps.compare_photos(a.photos),
               "paint-again": lambda: steps.paint_again(a.photos),
               "masks-2": lambda: steps.build_mask_check(a.photos, 2),
               "ask-b": lambda: ask(steps.calibration_jobs("b")), "measures": measures.write,
               "spaces": lambda: steps.measure_spaces(detect.INPUTS), "counts": steps.count}[a.step]()
    print(json.dumps(got, indent=1))


if __name__ == "__main__":
    main()

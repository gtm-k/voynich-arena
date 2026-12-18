"""Command line.

    python -m arena verify                         hashes of the committed data
    python -m arena verify --images                also the open photos
    python -m arena verify --originals             also the originals; opens the seal folder
    python -m arena audit FILE --deny              transcript of a build agent
    python -m arena audit FILE --allow FOLDER      transcript of a model judgment
    python -m arena score FILE                     D of an attempt; always "unrated"
    python -m arena tune CELL                      controls and negatives on tuning seeds
    python -m arena final CELL [CELL]              a whole cell, or a pair on the same inputs, from committed code
    python -m arena final --resume RUN_FOLDER      go on with a stopped final run
    python -m arena recheck RUN_FOLDER             compute a stored status again
    python -m arena report                         judge every stored final cell again and write report/index.html
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from arena import runner
from arena.audit import UNKNOWN, audit, project_deny_list
from arena.core import manifest
from arena.core.files import write_text
from arena.core.seal import default_seal
from arena.judge import attempt
from arena.report import collect, page

ROOT = Path(__file__).resolve().parents[1]


def _verify(args: argparse.Namespace) -> int:
    faults = manifest.verify(ROOT, photos=args.images, originals=default_seal() if args.originals else None)
    for f in faults:
        print(f)
    print(f"{len(manifest.load(ROOT)['required'])} required files, {len(faults)} faults")
    return 1 if faults else 0


def _audit(args: argparse.Namespace) -> int:
    request = Path(args.request).read_text(encoding="utf-8") if args.request else None
    deny = project_deny_list(ROOT) if args.deny else None
    allow = str(Path(args.allow).resolve()) if args.allow else None
    got = audit(Path(args.transcript), deny=deny, allow=allow, request=request, cwd=args.cwd or allow or UNKNOWN)
    print(json.dumps(got.as_dict(), indent=1, ensure_ascii=False))
    return 0 if got.passed else 1


def _score(args: argparse.Namespace) -> int:
    print(attempt.score(Path(args.file), runner.load, Path(args.text) if args.text else None))
    return 0


def _tune(args: argparse.Namespace) -> int:
    folder, report = runner.tune(Path(args.cell), ROOT, args.controls, args.negatives, args.first_seed)
    print(f"{runner.render(report)}\n{folder}")
    return 0


def _final(args: argparse.Namespace) -> int:
    if bool(args.resume) == bool(args.cells) or len(args.cells) > 2:
        print("give one cell, a pair of cells, or --resume RUN_FOLDER", file=sys.stderr)
        return 2
    if args.resume:
        done = runner.resume(Path(args.resume), ROOT)
    else:
        done = runner.finals([Path(x) for x in args.cells], ROOT)
    for folder, report in done:
        print(f"{runner.render(report)}\n{folder}")
    return 0


def _recheck(args: argparse.Namespace) -> int:
    report, found = runner.recheck(Path(args.folder))
    print(runner.render(report))
    for x in found:
        print(f"DIFFERENT {x}")
    print(f"{len(found)} differences from the stored status")
    return 1 if found else 0


def _report(args: argparse.Namespace) -> int:
    """No page is written when one cell differs from its stored status."""
    root = Path(args.root)
    got = collect.collect(root, args.jobs)
    for x in got.faults:
        print(f"DIFFERENT {x}")
    if got.faults:
        print(f"{len(got.faults)} differences; no report was written")
        return 1
    out = Path(args.out) if args.out else root / "report" / "index.html"
    write_text(out, page.build(root, got, out=out))
    for c in got.cells:
        if not c.recomputed:
            print(f"{c.route}/{c.run}: {collect.NOT_RECOMPUTED}")
    again = sum(c.recomputed for c in got.cells)
    print(f"{again} cells recomputed with 0 differences, {len(got.cells) - again} stored only\n{out}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m arena", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    v = sub.add_parser("verify", help="check the data against data/manifest.json")
    v.add_argument("--images", action="store_true")
    v.add_argument("--originals", action="store_true")
    v.set_defaults(run=_verify)
    a = sub.add_parser("audit", help="check a transcript; exit code 1 when it fails")
    a.add_argument("transcript")
    mode = a.add_mutually_exclusive_group(required=True)
    mode.add_argument("--deny", action="store_true")
    mode.add_argument("--allow", metavar="FOLDER")
    a.add_argument("--request", help="file with the prompt; the JSON lines of Codex do not hold it")
    a.add_argument("--cwd", help="folder in which the call started, if the transcript does not say")
    a.set_defaults(run=_audit)
    s = sub.add_parser("score", help="D and its parts for one key on one text")
    s.add_argument("file", help="an attempt file, or a bare key")
    s.add_argument("--text", help="for a bare key: a text file with one written line in each row")
    s.set_defaults(run=_score)
    t = sub.add_parser("tune", help="controls and negatives on seeds 1 to 999, no manuscript text")
    t.add_argument("cell")
    t.add_argument("--controls", type=int, default=4)
    t.add_argument("--negatives", type=int, default=1, help="of each family")
    t.add_argument("--first-seed", type=int, default=1)
    t.set_defaults(run=_tune)
    f = sub.add_parser("final", help="the 102 runs of a cell; needs a clean git tree")
    f.add_argument("cells", nargs="*", help="a cell file, or two that differ only in the solver and its settings")
    f.add_argument("--resume", metavar="RUN_FOLDER")
    f.set_defaults(run=_final)
    r = sub.add_parser("recheck", help="exit code 1 when the stored status differs")
    r.add_argument("folder")
    r.set_defaults(run=_recheck)
    p = sub.add_parser("report", help="exit code 1, and no page, when one stored status differs")
    p.add_argument("--out", metavar="FILE", help="default: report/index.html")
    p.add_argument("--jobs", type=int, default=max(1, min(8, (os.cpu_count() or 2) // 2)),
                   help="cells at the same time")
    p.add_argument("--root", default=str(ROOT), help=argparse.SUPPRESS)
    p.set_defaults(run=_report)
    args = ap.parse_args(argv)
    code: int = args.run(args)
    return code


if __name__ == "__main__":
    sys.exit(main())

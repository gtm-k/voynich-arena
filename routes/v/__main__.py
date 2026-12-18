"""Route V. Preparation, replay and closing use no observer."""

import argparse

from routes.v import build, closing, pipeline, revision


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="step", required=True)
    commands.add_parser("prepare")
    commands.add_parser("prepare-2")
    commands.add_parser("prepare-starts")
    commands.add_parser("replay-2")
    close = commands.add_parser("close-2", help="write once, then replay the closing record offline")
    close.add_argument("--check", action="store_true", help="require an existing, identical record")
    for step in revision.COMMANDS:
        commands.add_parser(step).add_argument("--reviewed", required=True)
    for step in ("pilot", "freeze-pilot", "score-pilot", "pilot-2", "freeze-pilot-2", "score-pilot-2"):
        cmd = commands.add_parser(step)
        cmd.set_defaults(test=0)
        cmd.add_argument("--reviewed", required=True)
    for step in (
        "reader-pilot",
        "freeze-reader-pilot",
        "score-reader-pilot",
        "reader-pilot-2",
        "freeze-reader-pilot-2",
        "score-reader-pilot-2",
        "read",
        "freeze-reader",
        "score-reader",
    ):
        cmd = commands.add_parser(step)
        cmd.set_defaults(test=1)
        cmd.add_argument("--reviewed", required=True)
    for step in ("locate", "freeze-locations", "crops", "grade", "freeze-grades", "score"):
        cmd = commands.add_parser(step)
        cmd.add_argument("test", type=int, choices=(3,))
        cmd.add_argument("--reviewed", required=True, help="full Step A commit after external review")
    args = parser.parse_args()
    if args.step == "prepare":
        build.prepare(build.base())
    elif args.step in ("prepare-2", "prepare-starts"):
        revision.prepare(starts_only=args.step == "prepare-starts")
    elif args.step == "replay-2":
        revision.replay()
    elif args.step == "close-2":
        closing.close(args.check)
    elif args.step in revision.COMMANDS:
        revision.step(args.step, args.reviewed)
    else:
        pipeline.step(args.step, args.test, args.reviewed)


if __name__ == "__main__":
    main()

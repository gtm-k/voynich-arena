"""Run one boundary of Route D2. Preparation never calls a matcher."""
from __future__ import annotations

import argparse
import json

from routes.d.inventory import calibrate, steps
from routes.d.match import cards, mapping, pipeline, session
from routes.d.match.common import BASE, OUT, load, save


def build_map() -> None:
    if any((OUT / name).exists() for name in ("map.json", "offered.json", "calls.jsonl")):
        raise ValueError("map, offers or calls exist")
    private = mapping.make_map()
    offered = mapping.offer(private["crops"])
    save(OUT / "map.json", private)
    save(OUT / "offered.json", offered)
    print(json.dumps(private["counts"], indent=1))
    print({m: len(pairs) for m, pairs in offered.items()})


def packets() -> None:
    if not (OUT / "README.md").exists() or (OUT / "calls.jsonl").exists():
        raise ValueError("packets need the plan and no calls")
    rows = pipeline.sources(OUT)
    offered = load(OUT / "offered.json")
    inventory = steps.load("usable_crops.json")
    if inventory["matcher_cell_pixels"] != calibrate.CELL or not steps.load("scores.json")["astra"]["qualified"]:
        raise ValueError("calibration changed")
    for who in pipeline.MATCHERS:
        if (OUT / f"{who}.json").exists() or (BASE / who).exists():
            raise ValueError(f"{who} exists")
    for who in pipeline.MATCHERS:
        m = cards.prepare(who, BASE / who, rows, offered, steps.CROPS, inventory["usable"])
        save(OUT / f"{who}.json", m)
        for call in m["calls"]:
            print(BASE / who / call["prompt"], list(call["images"]), len(cards.pairs(m, call)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="step", required=True)
    for step in ("map", "packets", "audit", "freeze", "power", "join"):
        commands.add_parser(step)
    commands.add_parser("call").add_argument("who", choices=pipeline.MATCHERS)
    args = parser.parse_args()
    match args.step:
        case "map":
            build_map()
        case "packets":
            packets()
        case "call":
            pipeline.committed(OUT, pipeline.PREPARED)
            session.run(OUT, BASE, args.who, pipeline.manifest(OUT, args.who))
        case "audit":
            pipeline.collect(OUT, BASE)
        case "freeze":
            pipeline.freeze(OUT, BASE)
        case "power":
            pipeline.simulate(OUT)
        case "join":
            pipeline.join(OUT)


if __name__ == "__main__":
    main()

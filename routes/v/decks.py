"""New gap controls. Keep the old natural sample, printed heights and repeat identities."""

import random
from collections import Counter, defaultdict
from pathlib import Path

from routes.v import bands, build, design, packets, pictures, pilot, real_lines, scoring
from routes.v.design import Row


def plants(rng, small, sites, images):
    controls = []
    cards = {}
    for pair in real_lines.controls(small):
        members = []
        for site, strip in pair:
            key = packets.name(rng)
            sites[key] = site
            images[key] = real_lines.isolate(strip, site["line"])
            cards[key] = real_lines.prove(site, strip)
            members.append(key)
        controls.append(members)
    votes = scoring.cue_votes(controls, cards, sites)
    screens = {
        str(n): {k: scoring.advantage(v[:n]) for k, v in votes.items()} for n in {len(controls), min(60, len(controls))}
    }
    if any(max(values.values()) >= 0.75 for values in screens.values()):
        raise ValueError("planted cue veto")
    return dict(
        controls=controls,
        cue_votes=votes,
        screens=screens,
        appearances=dict(sorted(Counter(str(sites[k]["line"]) for k in cards).items())),
    ), cards


def gap_pilot(base: Path | None) -> Row:
    rng = random.Random(design.SEED + 8201)
    sites, images = {}, {}
    plan, cards = plants(rng, True, sites, images)
    pilot.natural(rng, sites, images, 1)
    for k, site in sites.items():
        if site["page"] == design.PILOT:
            images[k] = real_lines.isolate(images[k], site["line"])
    if len({s["line"] for s in sites.values()}) != 16:
        raise ValueError("pilot repeats a line")
    keys = list(sites)
    rng.shuffle(keys)
    calls = [packets.location_call(base, rng, keys, sites, images)]
    grades, heights, pairs = {}, {}, []
    for group in plan["controls"]:
        aliases = []
        for k in group:
            alias = packets.name(rng)
            heights[alias] = sites[k]["size"]
            grades[alias] = pictures.labelled(cards[k], heights[alias])
            aliases.append(alias)
        pairs.append([*aliases, *(sites[k]["truth"]["gap"] for k in group)])
    calls.extend(packets.deal(base, rng, grades, [p[:2] for p in pairs], heights))
    return dict(plan, pages=[design.PILOT], sites=sites, calls=packets.revised(calls), by_test={"3": pairs})


def locations(base: Path | None) -> Row:
    old = build.read(build.OUT / "locations-3.json")
    packets.loads(3, len(old["groups"]))
    rng = random.Random(design.SEED + 8202)
    groups = old["groups"]
    sites = {k: v for k, v in old["sites"].items() if v["page"] != "plant"}
    families = [g.copy() for g in groups]
    pages = defaultdict(list)
    for k, site in sites.items():
        if site["copy"]:
            next(g for g in families if site["copy"] in g).append(k)
        else:
            pages[site["page"]].append(k)
    if design.PILOT in pages:
        raise ValueError("shared calibration page")
    images = {}
    plan, _ = plants(rng, False, sites, images)
    families.extend(g.copy() for g in plan["controls"])
    piles = real_lines.distribute(rng, sites, families, packets.LOCATION_LOAD)
    images.update(packets.strips(pages, bands.table(), sites))
    calls = [packets.location_call(base, rng, pile, sites, images) for pile in piles]
    return dict(plan, test=3, sites=sites, groups=groups, calls=packets.revised(calls))

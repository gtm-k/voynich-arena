"""The report as one HTML page. It asks for nothing from outside, and the same results give the same bytes."""

from __future__ import annotations

import html
import os
import re
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from urllib.parse import quote

from arena.judge import records
from arena.judge.status import CONFIRM, CONTROL, DRAWS, MANUSCRIPT, NEGATIVES, NOTES, TRUE_KEY
from arena.models import usable
from arena.report import calculations, text
from arena.report.collect import NOT_RECOMPUTED, CellResult, Collected
from arena.report.pictures import Crops
from arena.report.routes import (
    DECIDED,
    NEXT,
    NOBODY,
    OLD_FILE,
    OLD_WORDS,
    OWNER,
    ROUTES,
    RULES,
    SAME_MODEL,
    ReplySet,
    Route,
)

ND = "not detected"
LABELS = {
    CONTROL: "Controls read",
    TRUE_KEY: "True key accepted",
    "twin": "False alarms, twin",
    "markov": "False alarms, Markov",
    "copying": "False alarms, copying",
    "scrambled": "False alarms, scrambled",
    MANUSCRIPT: "Manuscript texts",
}
STATUSES = (
    ("incomplete", "A run is missing, invalid or without a passed audit."),
    (
        "unspecific",
        "The rule also accepts texts without meaning: 2 or more of 20 in one family. The manuscript result "
        "carries no weight.",
    ),
    (
        "candidate",
        "D is true on a manuscript text, and both control counts are at least 10 of 20. It is worth a separate "
        "confirmation, and no more.",
    ),
    ("lead", "As a candidate, but a control count is below 10 of 20."),
    ("rule blind", "The rule accepts fewer than 10 of 20 texts even with the true key. Silence means nothing."),
    ("solver blind", "The solver reads fewer than 10 of 20 controls. Silence means nothing."),
    (
        ND,
        "None of the above. It stands beside the number of controls read, such as 20 of 20, and its 95% interval. It "
        "speaks about one solver, one kind of cipher and one language.",
    ),
)
EXPLAINED = ("rule blind", "lead", "candidate")
STYLE = """
:root{color-scheme:light dark;--page:#eef2f0;--sheet:#fbfcfb;--ink:#1d2b2f;--soft:#4b5d61;--line:#c3cfcb;
--verdigris:#23695c;--ochre:#8a4312;--wash:#f4e7da}
@media(prefers-color-scheme:dark){:root{--page:#162124;--sheet:#1d2a2d;--ink:#e6edea;--soft:#a9bab6;--line:#3c4d50;
--verdigris:#82c9b8;--ochre:#eaa877;--wash:#33291f}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);
font:1.0625rem/1.6 Charter,"Bitstream Charter","Sitka Text",Cambria,serif}
main,header,footer{max-width:70rem;margin:0 auto;padding:0 1.25rem}
h1,h2,h3,h4,table,nav,.mark{font-family:Seravek,"Gill Sans Nova",Candara,Ubuntu,Calibri,sans-serif}
h1{font-size:clamp(1.9rem,5vw,3rem);line-height:1.1;margin:2.5rem 0 1rem;max-width:22ch;text-wrap:balance}
h2{font-size:1.6rem;line-height:1.2;margin:3.5rem 0 .75rem}
h3{font-size:1.25rem;line-height:1.25;margin:2.5rem 0 .5rem}
h4{font-size:1.05rem;margin:0 0 .25rem}
p,li,dd{max-width:72ch}
p{margin:.6rem 0}
a{color:var(--verdigris);text-underline-offset:.15em}
a:focus-visible,summary:focus-visible,.wide:focus-visible{outline:3px solid var(--ochre);outline-offset:2px}
code{font-size:.9em;overflow-wrap:anywhere}
.skip{position:absolute;left:-99rem}.skip:focus{left:1rem;top:1rem;background:var(--sheet);padding:.5rem}
.lead{font-size:1.2rem;line-height:1.5}
nav ul{display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;list-style:none;padding:0}
.owner{background:var(--wash);border-left:.4rem solid var(--ochre);padding:.25rem 1.25rem 1rem;margin-top:2rem}
.owner h2{margin-top:1.25rem}
.parked{border:2px dashed var(--ochre);padding:.5rem 1rem;max-width:74ch}
.wide{overflow-x:auto;background:var(--sheet);border:1px solid var(--line)}
table{border-collapse:collapse;width:100%;font-size:.95rem;line-height:1.4;font-variant-numeric:tabular-nums}
th,td{text-align:left;vertical-align:top;padding:.45rem .7rem;border-bottom:1px solid var(--line)}
thead th{color:var(--soft);font-weight:600}
tbody tr:last-child>*{border-bottom:0}
.overview{min-width:58rem}
details{margin:.6rem 0;background:var(--sheet);border:1px solid var(--line)}
summary{padding:.6rem .9rem;cursor:pointer}
.cell{padding:0 .9rem .9rem}
.rules{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,27rem),1fr));gap:1.5rem}
.tally{margin-top:.6rem}.tally th{font-weight:400}.tally th,.tally td{padding:.2rem .5rem .2rem 0}
.mark{display:inline-block;width:100px;height:.7rem;border:1px solid var(--soft);vertical-align:-.05rem}
.mark i{display:block;height:100%;
background:repeating-linear-gradient(90deg,var(--verdigris) 0 4px,transparent 4px 5px)}
.false i{background:repeating-linear-gradient(135deg,var(--ochre) 0 2px,transparent 2px 4px)}
.soft{color:var(--soft)}
.flag{display:inline-block;border:1px solid var(--ochre);padding:0 .35rem;font-size:.85em;font-weight:400}
dt{font-weight:700;margin-top:.6rem}dd{margin:0}
footer{padding-bottom:3rem;margin-top:3rem}
@media(max-width:30rem){body{font-size:1rem}.mark{width:60px}.mark i{background:var(--verdigris)}.false i{
background:repeating-linear-gradient(135deg,var(--ochre) 0 2px,transparent 2px 4px)}}
@media(prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
@media print{details>*{display:block}.wide{overflow:visible}}
"""


CSP = "default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'"


def esc(x: object) -> str:
    return html.escape(str(x))


def count(x: object) -> int:
    """A whole number from a stored file. Anything else stops the build, so no markup can stand in its place."""
    if isinstance(x, bool) or not isinstance(x, int):
        raise ValueError(f"not a count: {x!r}")
    return int(x)


def number(x: object) -> float:
    if isinstance(x, bool) or not isinstance(x, int | float):
        raise ValueError(f"not a number: {x!r}")
    return float(x)


def of_20(group: dict[str, Any]) -> str:
    """A count with its interval, or the reason why there is none."""
    if group["hits"] is None:
        return f"no count, {count(group['valid'])} of {count(group['required'])} runs are valid"
    low, high = map(number, group["interval"])
    return f"{count(group['hits'])} of {count(group['required'])}, 95% interval {low:.2f} to {high:.2f}"


def by_rule(c: CellResult) -> list[tuple[str, dict[str, Any]]]:
    """The evaluation under each rule with its name, in the order of RULES, whatever the order in the stored file is."""
    stored = records.by_version(c.report)
    return [(f"Rule {name}, {label}", stored[name]) for name, label in RULES]


def short(part: dict[str, Any]) -> str:
    """The status, always with the controls read and their interval. Where a low count decides what the status means,
    the explanation of the judge and both counts stand there too."""
    read = f"Controls read: {of_20(part['groups'][CONTROL])}."
    if part["status"] not in EXPLAINED:
        return f"<strong>{esc(part['status'])}</strong>. {read}"
    opening = f"{part['status']}. "
    if not str(part["text"][0]).startswith(opening):
        raise ValueError(f"the text of the judge does not fit the status {part['status']!r}")
    why = [str(part["text"][0]).removeprefix(opening), read, f"True keys accepted: {of_20(part['groups'][TRUE_KEY])}."]
    why += [CONFIRM] if part["status"] != "rule blind" else []
    return f"<strong>{esc(part['status'])}</strong>. {esc(' '.join(why))}"


def labels(cells: Iterable[CellResult]) -> dict[tuple[str, str], str]:
    """The name of each run in the report: that of its cell, with the run folder when the name stands twice."""
    cells = list(cells)
    often = Counter(c.name for c in cells)
    return {(c.route, c.run): c.name if often[c.name] == 1 else f"{c.name} ({c.run})" for c in cells}


def _tally(name: str, part: dict[str, Any]) -> str:
    rows = []
    for g in (CONTROL, TRUE_KEY, *NEGATIVES, MANUSCRIPT):
        group = part["groups"][g]
        lost = ", ".join(str(count(group[x])) for x in ("invalid", "missing", "unaudited"))
        if g == MANUSCRIPT:
            shown = f"{count(group['valid'])} of {count(group['required'])} valid"
        else:
            n, kind = count(group["hits"] or 0), " false" if g in NEGATIVES else ""
            shown = (
                f'<span class="mark{kind}" aria-hidden="true"><i style="width:{100 * n / DRAWS:.0f}%"></i></span> '
                f"{of_20(group)}"
            )
        rows.append(f'<tr><th scope="row">{LABELS[g]}</th><td>{shown}</td><td>{lost}</td></tr>')
    return (
        f'<table class="tally" aria-label="Counts, {esc(name)}"><thead><tr><th scope="col">Group</th>'
        '<th scope="col">Count</th><th scope="col">Invalid, missing, unaudited</th></tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table>"
    )


def _signed(x: object) -> str:
    return "none" if x is None else f"{number(x):+.2f}"


def _failures(c: CellResult, part: dict[str, Any]) -> str:
    """The first comma separates the job and outcome from the diagnostic in status.json."""
    if not part["not_valid"]:
        return ""
    jobs = []
    for line in part["not_valid"]:
        description = line.partition(", ")[0]
        job = c.job_ids.get(description.partition(":")[0])
        jobs.append(f"{job} ({description})" if job else description)
    record = f"results/{c.route}/{c.run}/status.json"
    return _items(jobs) + f"<p>See <code>{esc(record)}</code> for the full reason for each job.</p>"


def _texts(part: dict[str, Any]) -> str:
    out = []
    for layout, m in part["manuscript"].items():
        d = {True: "true", False: "false", None: m["outcome"]}[m["d"]]
        out.append(
            f"Text {esc(layout)}: D {esc(d)}, best language {esc(m['language'])}, F - T {_signed(m['over'])}, margin "
            f"over the next language {_signed(m['margin'])}."
        )
    weak = part["status"] in ("incomplete", "unspecific")
    missed = part["misses_with_d"]
    listed = f"{len(missed)}. Layout, number and best language: {esc('; '.join(missed))}" if missed else "none"
    return (
        f"<p>Manuscript. {' '.join(out)}{' This carries no weight.' if weak else ''}</p>"
        f"<p>Controls with D true that still count as not read (wrong language, or too many wrong letters): "
        f"{listed}.</p>"
    )


def _noted(c: CellResult) -> str:
    """The note from limits.json. It stands at every status of the cell."""
    return f" <em>{esc(c.beside)}</em>" if c.beside else ""


def _cell(c: CellResult, label: str = "") -> str:
    """label: the name of the run, when that of the cell is not enough."""
    label = label or c.name
    about = c.report["rules"][0]["cell"]
    rules = "".join(
        f"<section><h4>{esc(name)}</h4><p>{short(p)}{_noted(c)}</p>{_tally(f'{label}, {name}', p)}"
        f"{_failures(c, p)}{_texts(p)}</section>"
        for name, p in by_rule(c)
    )
    how = (
        "Recomputed from the stored inputs: no difference." if c.recomputed else f"{esc(NOT_RECOMPUTED.capitalize())}."
    )
    return (
        f"<details><summary><strong>{esc(label)}</strong>: {short(by_rule(c)[0][1])}{_noted(c)}</summary>"
        '<div class="cell">'
        f"<p>{how} Cipher: {esc(about['family'])}. Language: {esc(about['language'])}. Copying error: "
        f"{100 * number(about['error']):.0f}% of the written words. Languages searched: "
        f"{esc(', '.join(about['languages']))}. "
        f"Solver: <code>{esc(about['solver'])}</code>. Run folder: <code>results/{esc(c.route)}/{esc(c.run)}</code></p>"
        f'<div class="rules">{rules}</div></div></details>'
    )


def _overview(cells: Iterable[CellResult], name: str) -> str:
    rows, cells = [], list(cells)
    often = Counter(c.name for c in cells)
    for c in cells:
        shown = "".join(f"<td>{short(p)}{_noted(c)}</td>" for _, p in by_rule(c))
        check = "recomputed, no difference" if c.recomputed else NOT_RECOMPUTED
        first = esc(c.name)
        if often[c.name] > 1:  # two runs of one cell
            first += f"<br><code>{esc(c.run)}</code>"
        if not c.recomputed:  # in the first column, which a narrow screen shows without scrolling
            first += '<br><span class="flag">stored only</span>'
        rows.append(f'<tr><th scope="row">{first}</th>{shown}<td>{esc(check)}</td></tr>')
    if not rows:
        return ""
    heads = "".join(f'<th scope="col">Rule {esc(rule)}, {esc(label)}</th>' for rule, label in RULES)
    return (
        f'<div class="wide" role="region" aria-label="{esc(name)}" tabindex="0">'
        f'<table class="overview"><thead><tr><th scope="col">Cell</th>{heads}'
        f'<th scope="col">Check in this build</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    )


def beside_of(cells: Iterable[CellResult]) -> str:
    """What has to stand beside "not detected" in a sentence about the whole route."""
    found = {
        (count(g["hits"]), *map(number, g["interval"]))
        for c in cells
        for p in c.report["rules"]
        if p["status"] == ND
        for g in [p["groups"][CONTROL]]
    }
    each = [f"{n} of {DRAWS}, 95% interval {low:.2f} to {high:.2f}" for n, low, high in sorted(found)]
    return "controls read in each such cell: " + " or ".join(each) if each else ""


def _crops(crops: Crops) -> str:
    """Route D1 in numbers, counted from its records when the build checked them."""
    n = crops.kinds
    return (
        f"{crops.looked_at} cut-outs were looked at one by one. {crops.left_out} were left out, and {sum(n.values())} "
        f"can be used for matching: {n.get('plant_part', 0)} parts of plants, {n.get('figure', 0)} figures and "
        f"{n.get('plant', 0)} plants. This build worked out the list again from the stored replies, with the rules of "
        "the route. The photos are absent, so some records stand as stored. "
        "results/README.md lists them under “What is taken as stored”."
    )


def _audits(one: ReplySet, model: str, calls: Iterable[tuple[str, dict[str, Any]]]) -> tuple[int, int]:
    """The calls of a set whose audit did not pass, and all its calls. The outcome of a call does not tell: a broken
    transcript makes the call "failed", and its audit does not pass either. The replay has checked the names."""
    name = re.compile(rf"{re.escape(one.route)}-{re.escape(model)}-\d+-1")
    rows = [x for route, x in calls if route == one.route and name.fullmatch(str(x.get("run_id")))]
    return sum(x["audit"].get("passed") is not True for x in rows), len(rows)


GROUPS = (("controls", "control"), ("negatives", "negative"), ("extracts", "extract"))


def _groups(counts: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    return [(name, counts[kind]) for name, kind in GROUPS]


def _usable(n: object, group: dict[str, Any]) -> str:
    """A count out of the packets of its group that have a usable reply. A lost reply is no answer."""
    return f"{count(n)} of {count(group['packets']) - count(group['unusable'])}"


def _of_usable(counts: dict[str, Any], what: str) -> list[str]:
    return [f"{_usable(x[what], x)} {name}" for name, x in _groups(counts) if what in x]


def _replayed(one: ReplySet, report: dict[str, Any], calls: Iterable[tuple[str, dict[str, Any]]]) -> str:
    """The counts of one set of replies, as this build has scored them again."""
    out = []
    for model, got in report["models"].items():
        who = model.split("-")[0].capitalize()  # "astra-2" is the second set of the same model
        if "parked" in got:
            continue
        n = got["counts"]
        rules = " ".join(
            f"Rule {r}: {_of_usable(n, f'read, rule {r}')[0]} read, and D true for "
            f"{' and '.join(_of_usable(n, f'D true, rule {r}')[1:])} of the manuscript."
            for r, _ in RULES
        )
        lost = ", ".join(f"{count(x['unusable'])} of {count(x['packets'])} {name}" for name, x in _groups(n))
        bad, tried = _audits(one, model, calls)
        if tried != count(got["tries"]["calls"]):
            raise ValueError(f"Route {one.route}, {one.name}: {tried} records of calls, and its report counts others")
        blind = {True: "It counts as blind", False: "It was not blind"}.get(n["guess"]["blind"], "Blindness is open")
        out.append(
            f"<p><strong>{esc(one.name.capitalize())}, {esc(who)}.</strong> Its stored replies were scored again "
            f"in this build, with no difference. These counts are out of the packets with a usable reply. {rules} "
            f"A key was given for {', '.join(_of_usable(n, 'key'))}. {blind}: it took "
            f"{_usable(n['guess']['extracts called Voynich'], n['extract'])} extracts for the Voynich Manuscript. "
            f"Packets without a usable reply: {lost}. Calls that failed the audit: {bad} of {tried}.</p>"
        )
    return "".join(out)


NONE_STORED = "No results are stored."


class Story:
    """One route with what its files say."""

    def __init__(self, root: Path, route: Route, got: Collected, first: bool) -> None:
        """first: the cells and replies of the folder belong to this entry. Two entries can share a folder."""
        folder = root / "results" / route.folder
        self.route = route
        self.cells = [c for c in got.cells if first and c.route == route.folder]
        self.replays = [(s, r) for s, r in got.replays if first and s.route == route.folder]
        self.calls = got.calls
        self.files = [folder / x for x in route.findings if (folder / x).is_file()]
        self.stored = folder.is_dir() and any(folder.iterdir())
        self.texts = [p.read_text(encoding="utf-8") for p in self.files]
        self.numbers = _crops(got.crops) if first and route.key == "d1" and got.crops else ""
        self.details = calculations.summaries(folder, route.key)
        if route.key == "v" and folder.exists():
            if not got.photos:
                raise ValueError("Route V needs the closing replay and both later inspections")
            self.details.extend(got.photos)
        self.there = bool(self.texts or self.cells or self.replays or self.numbers or self.details)
        some = self.there or self.stored
        self.lost = [f"results/{route.folder}/{x}" for x in route.findings if some and not (folder / x).is_file()]
        opinion = "" if self.lost else f" Opinion by: {esc(route.judge)}."
        self.byline = f'<p class="soft">Built by: {esc(route.built)}.{opinion}</p>'
        self.labels = labels(got.cells)
        self.beside = beside_of(self.cells)
        self.opinions = [x for t in self.texts for x in text.opinion(t)]
        if route.key == "v" and self.opinions:
            self.opinions.append(("After closure", [
                "Two other Fable sessions later examined the differing lines. Their counts appear in Route V."
            ]))
        if route.key == "i" and (folder / "README.md").is_file():
            review = text.parts((folder / "README.md").read_text(encoding="utf-8"))
            self.opinions = [(p.title, list(p.blocks)) for p in review if p.title.startswith("Review (")]

    def quoted(self, blocks: list[tuple[str, str]]) -> str:
        """Text of a file as (heading, block), with a note in front when it uses words from before the owner's
        decision."""
        note = f'<p class="soft">{esc(OLD_WORDS)}</p>' if text.old_words(b for _, b in blocks) else ""
        return note + "".join(
            (f"<h4>{esc(title.removeprefix('Phase 6, '))}</h4>" if title else "")
            + text.block(text.current_names(b), self.beside, self.route.name)
            for title, b in blocks
        )

    def section(self, observer_dir: str) -> str:
        r = self.route
        about = f"<p>{esc(r.about)}</p>" if self.there or not r.findings else ""
        out = [f'<section aria-labelledby="{r.key}"><h3 id="{r.key}">{esc(r.name)}</h3>{about}']
        if not self.there and not self.lost:
            why = esc((r.parked or "Its files are stored, and they hold no result.") if self.stored else NONE_STORED)
            return f'{out[0]}<p class="parked"><strong>Nothing to show here yet.</strong> {why}</p></section>'
        out.append(self.byline)
        out += [f"<p>{esc(self.numbers)}</p>"] if self.numbers else []
        for at, t in zip(self.files, self.texts, strict=True):
            if r.key not in ("i", "rule22", "v"):  # Take measurements from the tables.
                out.append(self.quoted(text.lead(t)) or "<p>No main result was found in this file.</p>")
            out.append(
                f'<p class="soft">From <code>results/{r.folder}/{at.name}</code>, which has the numbers and limits.'
                f"{' ' + esc(OLD_FILE) if r.old_words else ''}</p>"
            )
        for title, source, result in self.details:
            out.append(f"<h4>{esc(title)}</h4><p>{esc(result)}</p>"
                       f'<p class="soft">Source: <code>results/{r.folder}/{esc(source)}</code>.</p>')
            if r.key == "v" and source == "second-look.json":
                out.append(f'<p>See the <a href="{observer_dir}/brief.txt">observer brief</a> and '
                           f'<a href="{observer_dir}/README.md">limits of the record</a>.</p>')
        shown = "only what the build counted can be shown" if self.there else "nothing of it can be shown"
        for x in self.lost:
            out.append(
                f'<p class="parked"><strong>The text of this route is not here.</strong> {esc(x)} is missing, so '
                f"{shown}.</p>"
            )
        out += [_replayed(*x, self.calls) for x in self.replays]
        if r.note and self.files:
            out.append(f'<p class="parked">{esc(r.note)}</p>')
        return "".join([*out, *(_cell(c, self.labels[c.route, c.run]) for c in self.cells), "</section>"])

    def opinion(self) -> str:
        r = self.route
        out = [f"<h3>{esc(r.name)}</h3>{self.byline}"]
        if not self.opinions and self.lost:
            out.append(f"<p>{esc(' and '.join(self.lost))} is missing, so no opinion can be shown.</p>")
        elif not self.opinions and r.judge == NOBODY:
            out.append(f"<p>{text.NOT_YET.capitalize()}.</p>")
        elif not self.opinions:
            out.append("<p>This opinion was not found in the files of the route, so it cannot be shown.</p>")
        for title, blocks in self.opinions:
            if title and not title.startswith("Opinion"):
                out.append(f"<h4>{esc(title.removeprefix('Phase 6, '))}</h4>")
            out.append(self.quoted([("", b) for b in blocks]))
        return "".join(out)


def _calls(root: Path, got: Collected) -> str:
    """The audits of all stored model calls. A lost call is named."""
    lost = [(route, x) for route, x in got.calls if not usable(x)]
    out = f"<p>Of {len(got.calls)} logged calls, {len(got.calls) - len(lost)} passed according to their records."
    if got.photos:
        out += " The two later Route V observers are outside this log and its access audit."
    out += "</p>"
    checked = {
        "d1": " No credited cut-out rests on one of these: this build worked out the cut-outs again without them.",
        "f": " This build scored the packets of both sets again and credits none of these.",
    }
    if lost:
        named = [(route, f"{x['run_id']} ({x['outcome']})") for route, x in lost]
        names = "".join(
            f"<li>results/{esc(r)}: {esc(', '.join(x for at, x in named if at == r))}.{checked.get(r, '')}</li>"
            for r in dict.fromkeys(r for r, _ in named)
        )
        out += (
            "<p>These did not, by route. Where this build can show that no credited result rests on them, the line "
            f"says so.</p><ul>{names}</ul>"
        )
    if got.crops and got.crops.rejected:
        names = esc(", ".join(got.crops.rejected))
        out += f"<p>The Route D1 replay rejected replies from {names} despite their recorded passes. "
        out += "No credited cut-out needs them.</p>"
    return out + _open_attempt(root) + _second_attempt(root)


def _open_attempt(root: Path) -> str:
    """The audit of the open attempt. Its record decides what is said. The build stops before this when it is lost."""
    folder = root / "results" / "h"
    if not folder.is_dir():
        return ""
    entry = records.record_of(folder / "scores.json").get("astra")
    entry = entry if isinstance(entry, dict) else {}
    audit = entry.get("audit")
    if audit == "failed":
        places, keys = records.read(folder / "flagged-astra.json"), len(entry["hand-in"]["keys"])
        real = sum(bool(x["real_read"] or x["second_real_read"]) for x in places)
        said = "Neither calls any of them a real read of a file outside the folder."
        if real == 1:
            said = "At least one reader reported a real read at 1 place."
        elif real:
            said = f"For each of {real} places, at least one reader reported a real read."
        why = "".join(f"<li>{esc(x['why'])}</li>" for x in places)
        rests = "No key was handed in, so no result rests on it." if not keys else f"Keys handed in: {keys}."
        timing = ""
        if (folder / "README.md").is_file():
            timing = (
                " The session took 78 minutes. The limit was 45 minutes for a call of Astra. The request allowed 80."
            )
        return (
            f"<p>The open attempt of Astra (Route H) failed its audit on {len(places)} places. Two readers looked at "
            f"each place. {said} {rests}{timing} The reasons of the first reader:</p><ul>{why}</ul>"
        )
    if audit == "passed":
        return "<p>The open attempt of Astra (Route H) passed its audit.</p>"
    raise ValueError("results/h/scores.json does not say how the audit of the open attempt ended")


def _second_attempt(root: Path) -> str:
    """The second open attempt was closed without a verdict. The build has checked that no key came with it."""
    closing = records.record_of(root / "results" / "h2" / "closing.json")
    if not closing:
        return ""
    return (
        "<p>The second open attempt of Astra has no verdict of the audit, and that is no pass. No key was handed in, "
        "so no result rests on it. The check that was declared before its start could not trace "
        f"{count(closing['scripts it could not trace'])} of its {count(closing['scripts of the session'])} scripts. "
        "These two numbers are from results/h2/closing.json, and this build did not count them again.</p>"
    )


def _owner(root: Path) -> str:
    """The decisions that nobody but the owner can take. This opens the page."""
    waits = list(OWNER)
    if not any((root / x).is_file() for x in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
        why = (
            "The repository has no LICENSE file. Some language files come from CC BY-SA works. Nobody else may reuse "
            "the "
            "code until you choose."
        )
        waits.insert(0, ("Licence", why))
    return "<ol>" + "".join(f"<li><strong>{esc(a)}.</strong> {esc(b)}</li>" for a, b in waits) + "</ol>"


OPEN = (
    "The page list data/image_pages.csv is wrong for photos 165 to 167 (pages of f90).",
    "An error while judging a key makes that run invalid. Its record gives the job, rule and cause. "
    "A judge error alone says nothing about the key.",
    "No medieval medical or herbal work was found for the Latin language model. Its medicine and plants come from "
    "Pliny only, who is classical. So a text of that kind could score lower than other Latin.",
    "The audit can give false alarms on names that are allowed, such as a letter before a colon or a search pattern.",
    "The four Arabic cells cannot be checked from a clone, because their texts are CC BY-NC-SA and not in git.",
    "The solver is not in a sandbox. A review of its code has to show that it does not read the answers.",
    "This build finds the cells through the logs of final runs and the run folders. When the log lines and the "
    "folder of a "
    "run are both gone, it cannot see that. It also cannot see a lost record of a call that nothing credited needs.",
    "This build takes some records of Routes D1, D2, F, G, H, I and V as stored, because the photos and "
    "the working folders are not in git. results/README.md lists them under “What is taken as stored”.",
    "The markup has automated tests. There is no recorded screen reader check.",
)


def build(root: Path, got: Collected, *, out: Path | None = None) -> str:
    """The page. It refuses to exist with a fault, a lone "not detected" or an unchecked strong word."""
    if got.faults:
        raise ValueError("; ".join(got.faults))
    first = {r.folder: r.key for r in reversed(ROUTES)}
    stories = [Story(root, r, got, first[r.folder] == r.key) for r in ROUTES]
    if strange := {c.route for c in got.cells} - {r.folder for r in ROUTES}:
        raise ValueError(f"final cells of a route that the report does not know: {sorted(strange)}")
    if any(s.route.key == "f" and s.texts and not s.replays for s in stories):
        raise ValueError("Route F has findings, and none of its replies were scored again")
    observer_dir = ""
    if got.photos:
        directory = out.parent if out is not None else root / "report"
        try:
            relative = os.path.relpath(root.resolve() / "results/v/second-look", directory.resolve())
        except ValueError as exc:
            raise ValueError("Write the report on the same drive as the observer records.") from exc
        observer_dir = quote(Path(relative).as_posix())
    page = _page(root, stories, got, observer_dir)
    wrong = [f"stands alone: {x}" for x in text.alone(page)] + [f"claims too much: {x}" for x in text.claims(page)]
    if wrong:
        raise ValueError("; ".join(wrong))
    return page


def _found(got: Collected) -> str:
    every = [p["status"] for c in got.cells for p in c.report["rules"]]
    if not every:
        return "No final cell is stored"
    strong = [x for x in ("candidate", "lead") if x in every]
    if strong:
        return f"There is a {' and a '.join(strong)} among the cells"
    return "Candidates and leads — none under either rule"


def _counted(got: Collected) -> str:
    """What the headline rests on, and what it leaves out. A lead or a candidate stands here with its reason."""
    name = labels(got.cells)
    strong = "".join(
        f'<p class="lead">{esc(name[c.route, c.run])}, {esc(rule)}: {short(p)}{_noted(c)}</p>'
        for c in got.cells
        for rule, p in by_rule(c)
        if p["status"] in ("candidate", "lead")
    )

    def named(what: str, names: Iterable[str], none: str) -> str:
        found = ", ".join(names)
        return f"{what}: {esc(found)}." if found else none

    kept = [name[c.route, c.run] for c in got.cells if not c.recomputed]
    totals, incomplete = [], []
    for version, _ in RULES:
        statuses = [(name[c.route, c.run], records.by_version(c.report)[version]["status"]) for c in got.cells]
        counts = Counter(status for _, status in statuses)
        if counts["incomplete"]:
            names = [label for label, status in statuses if status == "incomplete"]
            incomplete.append(named(f"Incomplete under rule {version}", names, ""))
        n, m = counts["candidate"], counts["lead"]
        totals.append(f"Rule {version}: {n} candidate{'s' if n != 1 else ''}, {m} lead{'s' if m != 1 else ''}.")
    return (
        f"{strong}<p>{' '.join(totals)}</p><p>The headline counts {len(got.cells)} final cells. "
        + " ".join(
            [
                named("Stored status only", kept, "All were judged again."),
                " ".join(incomplete) or "None is incomplete.",
                named("Started, never finished, and not counted", got.stopped, "No final run was stopped."),
            ]
        )
        + "</p>"
    )


def judged_shares(root: Path) -> str:
    """The part of each manuscript text that D sees, from the stored cut of the texts."""
    cut = records.record_of(root / "results" / "p2" / "units.json").get("layouts")
    if not cut:
        return "The shares are not stored here"
    words = {x: (count(v["judged"]["words"]), count(v["solving"]["words"])) for x, v in sorted(cut.items())}
    return " and ".join(f"{100 * a / (a + b):.1f}% of the words of text {esc(x)}" for x, (a, b) in words.items())


LINKS = (
    ("owner", "For the owner"),
    ("rules", "Rules"),
    ("results", "Results"),
    ("routes", "Routes"),
    ("audits", "Audits"),
    ("astra", "Opinions"),
    ("open", "Open points"),
    ("next", "What to try next"),
    ("terms", "Terms"),
)


def _items(rows: Iterable[str]) -> str:
    return "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in rows) + "</ul>"


def _head(got: Collected, interim: bool) -> str:
    dates = [c.run[:8] for c in got.cells]
    until = f"{max(dates)[:4]}-{max(dates)[4:6]}-{max(dates)[6:]}" if dates else "none"
    found = _found(got)
    notice = (
        '<p class="parked">This report is interim. Some findings still lack a separate opinion. '
        'See <code>docs/provenance.md</code> for the code reviews.</p>' if interim else ""
    )
    nav = "".join(f'<li><a href="#{k}">{v}</a></li>' for k, v in LINKS)
    return f"""<header>
<h1>Voynich Arena: {found[0].lower() + found[1:]}</h1>
{notice}
{_counted(got)}
<p class="lead">Voynich Arena tests cipher methods on the Voynich Manuscript. Each method was first
tried on real texts in a known cipher, and on texts without meaning. Only
then does its result on the manuscript say anything, and only about that method.</p>
<p class="soft">Last final run: {esc(until)}.</p>
<nav aria-label="Parts of the report"><ul role="list">{nav}</ul></nav>
</header>"""


def _results(got: Collected) -> str:
    again = sum(c.recomputed for c in got.cells)
    name = labels(got.cells)
    kept = [name[c.route, c.run] for c in got.cells if not c.recomputed]
    stored = f" {len(kept)} show their {NOT_RECOMPUTED}: {esc(', '.join(kept))}." if kept else ""
    return f"""<section aria-labelledby="results"><h2 id="results">Results of all cells</h2>
<p>{again} cells were judged again from their stored inputs in this build, with no difference from the stored
status.{stored}</p>
{_overview(got.cells, "Status of every final cell under both rules")}
<p>The same two manuscript texts stand in every cell, so {len(got.cells)} cells are not {len(got.cells)} independent
looks.</p>
{_items(NOTES)}</section>"""


def _terms(root: Path) -> str:
    terms = "".join(f"<li><strong>{esc(k)}</strong>: {esc(v)}</li>" for k, v in STATUSES)
    return f"""<section aria-labelledby="terms"><h2 id="terms">Terms</h2><dl>
<dt>Cell</dt><dd>One cipher, one language, one rate of copying errors and one solver: 102 runs.</dd>
<dt>Copying error</dt><dd>The share of written words in which one glyph is inserted, deleted or replaced.</dd>
<dt>Controls</dt><dd>20 real texts in the cipher of the cell.</dd>
<dt>Negatives</dt><dd>20 texts of each of four kinds without meaning: twin (letters in random order, then enciphered),
Markov (a random chain of glyphs), copying (words copied with changes) and scrambled (words of the manuscript with their
glyphs in another order).</dd>
<dt>D</dt><dd>The rule that says if the output looks like a language. It sees whole sheets that the solver did not
get: at least 25% of the words of a text, and at least 1,500 words. Here that is {judged_shares(root)}. The test texts
are cut in the same way.</dd>
<dt>F - T</dt><dd>The language score minus its limit, in bits for each letter. D needs 0 or more.</dd>
<dt>95% interval</dt><dd>The share of controls or false alarms that fits the count, from 0 (none) to 1 (all).</dd>
<dt>Astra, Fable</dt><dd>The two models that worked here: gpt-6.3-astra and claude-fable-5-2.</dd>
</dl>
<h3>Statuses, first match wins</h3>
<ul>{terms}</ul></section>"""


def _page(root: Path, stories: list[Story], got: Collected, observer_dir: str) -> str:
    sources = {s.route.key for s in stories if s.files}
    opinions = "".join(s.opinion() for s in stories if s.there or s.lost)
    if not (root / "results/d2/test.json").is_file():
        sources.discard("d2")  # the count of unclear cut-outs comes from the counts by kind
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<title>Voynich Arena: report</title>
<style>{STYLE}</style>
</head>
<body>
<a class="skip" href="#main">Go to the content</a>
{_head(got, bool(got.photos) or text.opinion_pending(opinions))}
<main id="main" tabindex="-1">
<section class="owner" aria-labelledby="owner">
<h2 id="owner">What needs the owner</h2>{_owner(root)}</section>
<section aria-labelledby="rules"><h2 id="rules">Which rule counts</h2>
{"".join(f"<p>{esc(x)}</p>" for x in DECIDED)}</section>
{_results(got)}
<section aria-labelledby="routes"><h2 id="routes">The routes</h2>
<p>A filled bar shows a count out of 20. For controls, more is better. For false alarms (striped), fewer is better.</p>
{"".join(s.section(observer_dir) for s in stories)}</section>
<section aria-labelledby="audits"><h2 id="audits">Failed audits and lost calls</h2>{_calls(root, got)}</section>
<section aria-labelledby="astra"><h2 id="astra">Where the second opinion agrees and disagrees</h2>
<p>{esc(SAME_MODEL)}</p>
<p>An opinion never changes a status. The text comes from the findings of each route.</p>
{opinions}</section>
<section aria-labelledby="open"><h2 id="open">Open points and limits</h2>
{_items(OPEN)}</section>
<section aria-labelledby="next"><h2 id="next">What to try next</h2>
<p>Only points that a stored result shows to be open. Nothing here says that a try will work.</p>
{_items(point for key, point in NEXT.items() if key in sources)}</section>
{_terms(root)}
</main>
<footer>
<p class="soft">Made by <code>python -m arena report</code>. Text of the routes: results/*/findings.md.</p></footer>
</body>
</html>
"""

"""Check the front page against the archive, including its diagrams and figure description."""

import hashlib
import html
import json
import re
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

from arena.judge import records, status
from arena.report import text

ROOT = Path(__file__).resolve().parents[2]
README = (ROOT / "README.md").read_text(encoding="utf-8")
NUMBERS = {r["name"]: r["value"] for r in json.loads((ROOT / "paper/numbers.json").read_bytes())}


@pytest.fixture(scope="module")
def claims() -> tuple[str, ...]:
    return (*identifiers(), *conditions_and_trials(), *word_beginnings(), *route_diagram(), *other_routes(),
            *credits_and_limits(), *release_notes())


def check_claims(page: str, claims: tuple[str, ...]) -> None:
    # Strip only non-printing paths and sizes, keeping image descriptions.
    remaining = re.sub(r' (?:src|width)="[^"]*"|(?<=\])\([^)]+\)', "", page)
    remaining = " ".join(remaining.split())  # A sentence may wrap across lines.
    for phrase in claims:
        before, found, after = remaining.partition(phrase)
        # A negation just before a name can leave the entire expected sentence intact.
        assert found and not re.search(r"\b(?:not|no|never|neither) $", before, re.I), phrase
        remaining = before + after
    assert not re.findall(r"\S*\d\S*", remaining)


def test_front_page_claims(claims: tuple[str, ...]) -> None:
    check_claims(README, claims)


@pytest.mark.parametrize(("old", "new"), [
    ("They found no reading.", "They found a reading."),
    ("no key reached", "one key reached"),
    ("The first rule accepted artificial texts", "The second rule accepted artificial texts"),
    ("The exploratory second rule", "The exploratory first rule"),
    ("The second rule rejected", "The first rule rejected"),
    ("MarcoP (2019)", "Not MarcoP (2019)"),
    ("reported this pattern earlier", "did not report this pattern earlier"),
    ("reported this pattern earlier", "reported this pattern later"),
    ("no qualifying reading", "a qualifying reading"),
    ("Under the second rule", "Under the first rule"),
    ("carries no weight", "carries weight"),
    ("disqualifies the manuscript result", "qualifies the manuscript result"),
    ("Astra noticed", "Fable noticed"),
    ("had included these sheets", "had excluded these sheets"),
    ("weighted excess", "weighted deficit"),
    ("cannot separate", "can separate"),
    ("gives no meaning for any word", "gives meaning for any word"),
    ("none could enter the label test", "all entered the label test"),
    ("Astra read", "Fable read"),
    ("No usable reply gave", "One usable reply gave"),
    ("has no passed audit", "has a passed audit"),
    ("it has no score", "it has a score"),
    ("reduced log loss more", "reduced log loss less"),
    ("Counted by line,", "By matching individual positions,"),
    ("a break on 392", "a break on 380"),
    ("the same count on 380", "the same count on 392"),
    ("Astra saw guides", "Astra saw no guides"),
    ("Fable built the bench and most tests", "Astra built the bench and most tests"),
    ("Astra designed the second rule", "Fable designed the second rule"),
    ("did not repeat every observation", "did repeat every observation"),
    ("agreement is weaker", "agreement is stronger"),
    ("does not show that the manuscript has no message", "does show that the manuscript has no message"),
    ("the manuscript has no message", "the manuscript has a message"),
    ("does not show that a model", "does show that a model"),
    ("could not know the manuscript", "could know the manuscript"),
    ("Astra recognised", "Fable recognised"),
    ("The second rule became", "The first rule became"),
    ("after the results under both rules were known", "before the results under both rules were known"),
    ("treats it as exploratory", "treats it as confirmatory"),
    ("used the same two manuscript samples", "used different manuscript samples"),
    ("would need a separate confirmation", "would not need a separate confirmation"),
    ("approval of the paper is open", "approval of the paper is complete"),
    ("Yale University Library supplied", "Yale University Library did not supply"),
    ("does not include them", "does include them"),
])
def test_reject_reversed_claims(claims: tuple[str, ...], old: str, new: str) -> None:
    assert README.count(old) == 1
    with pytest.raises(AssertionError) as error:
        check_claims(README.replace(old, new), claims)
    assert old in str(error.value)


def identifiers() -> Iterator[str]:
    yield ("Two AI systems tried to read the Voynich Manuscript. They found no reading. "
           "This repository keeps the scoreboard, so that the next attempt can start from measured ground.")
    yield (f"The Voynich Manuscript (Beinecke MS {NUMBERS['material.catalogue']}) "
           "is an illustrated book in an unidentified script.")
    fable, astra = NUMBERS["method.model_versions"]
    fable_name = "Claude Fable " + fable.removeprefix("claude-fable-").replace("-", ".")
    astra_name = "GPT-" + astra.split("-")[1] + " Astra"
    yield f"{fable_name} and {astra_name} worked on it together for one owner, as an exploratory project."
    yield f'OW --> FB["{fable_name}<br/>bench, judge, most tests"]'
    yield f'OW --> AS["{astra_name}<br/>open searches, photographs,<br/>drawings, second rule"]'
    yield "We tested cipher solvers on the manuscript, known ciphers and artificial texts without a message."
    yield "The comparison shows how often a method works and how often it raises a false alarm."


def release_notes() -> Iterator[str]:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["readme"] == "README.md" and project["license"] == {"file": "LICENSE"}
    assert (ROOT / "LICENSE").read_text(encoding="utf-8").startswith("MIT License")
    assert "[MIT licence](LICENSE)" in README and "[CC BY 4.0](LICENSE-CC-BY-4.0)" in README
    yield f"Use Python {project['requires-python'].removeprefix('>=')} or later."
    yield "`verify` checks the hashes of the stored data. `score` judges one sample key under both rules."
    yield "`report` rescores conditions with stored inputs and builds the results page."
    legal = (ROOT / "LICENSE-CC-BY-4.0").read_text(encoding="utf-8")
    version, = re.findall(r"^Attribution ([\d.]+) International$", legal, re.M)
    yield ("The code is under the [MIT licence]. The paper, the documents and the results are under "
           f"[CC BY {version}]. Material from other sources keeps its own terms, and [NOTICE.md] lists it.")
    yield "Yale University Library supplied the manuscript photographs. This repository does not include them."
    yield ("The paper: method, results, limits and attempts that gave no result. An [offline HTML form] is beside it. "
           "The owner's approval of the paper is open.")
    yield "It links to two observer records."
    yield "The first research notes of both systems."
    yield ("The records cite a plan, a specification and numbered phases. "
           "Those documents are private, and this repository omits them.")
    yield "The commits that the records name belong to the development history, which this repository also omits."


@dataclass(frozen=True)
class Condition:
    sizes: tuple[int, int, int]
    alarms: int
    both: bool
    eligible: bool
    high_error: bool


def read_condition(path: Path, limits: dict) -> Condition:
    rules = {part["rule"]: part for part in records.read(path)["rules"]}
    first, second = rules["2.1"], rules["2.2"]
    sizes = set()
    for part in rules.values():
        # The true-key row scores the same controls again. It adds no solver inputs.
        groups = part["groups"]
        sizes.add((groups["manuscript"]["required"], groups["control"]["required"],
                   sum(groups[k]["required"] for k in status.NEGATIVES)))
        assert part["status"] not in ("candidate", "lead", "incomplete")
    size, = sizes
    alarms = sum(first["groups"][k]["hits"] for k in status.NEGATIVES)
    both = all(sample["d"] for sample in first["manuscript"].values())
    if both:
        assert first["status"] == "unspecific"
    assert all(second["groups"][k]["hits"] == 0 for k in status.NEGATIVES)
    assert all(sample["d"] is False for sample in second["manuscript"].values())
    high_error = second["cell"]["error"] in (0.37, 0.56)
    if high_error:
        true_keys = second["groups"][status.TRUE_KEY]
        assert true_keys["hits"] < true_keys["required"] / 2
    # A quiet test with adequate controls still cannot qualify a key below the coverage floor.
    if path.parent.name in limits:
        limit = limits[path.parent.name]
        assert limit["ceiling"]["most_consumed"] * 100 < limit["needed_percent_of_judged_glyphs"]
        assert limit["ceiling"]["d_could_be_true"] is False
    eligible = path.parent.name not in limits and second["status"] == "not detected"
    return Condition(size, alarms, both, eligible, high_error)


def conditions_and_trials() -> Iterator[str]:
    conditions = NUMBERS["bench.2.1.conditions"]
    assert conditions == NUMBERS["bench.2.2.conditions"]
    limits = records.read(ROOT / "results/b/limits.json")
    files = list(ROOT.glob("results/*/20*/status.json"))
    assert len(files) == conditions
    assert {p.parent.parent.name for p in files} == {"a", "b", "c", "p2"}
    assert sum((p.parent / "inputs").is_dir() for p in files) == NUMBERS["release.rescorable"]
    assert set(limits) == {p.parent.name for p in files if p.parent.parent.name == "b"}
    rows = [read_condition(path, limits) for path in files]
    (samples, controls, artificial), = {row.sizes for row in rows}
    alarms = sum(row.alarms for row in rows)
    trials = conditions * artificial
    both = sum(row.both for row in rows)
    eligible = sum(row.eligible for row in rows)
    assert alarms == NUMBERS["bench.2.1.artificial.hits"] and trials == NUMBERS["bench.2.1.artificial.required"]
    assert both == NUMBERS["bench.2.1.both"] == NUMBERS["bench.2.1.both_disqualified"]
    assert eligible == NUMBERS["A4.eligible"]
    assert any(row.high_error for row in rows)
    yield f"**Reading** | None. Across {conditions} test conditions, no key reached the status of candidate or lead."
    yield ("| **A, B, C and Latin check** | Can programs find keys for simple, verbose, Naibbe or whole-word "
           f"ciphers in Latin, Italian, Hebrew or Arabic? | {conditions} conditions. "
           "No candidate and no lead under either rule.")
    yield ("**Repeatable** | Code, scores and most inputs are stored. "
           f"You can rescore {NUMBERS['release.rescorable']} of the {conditions} conditions on your own machine.")
    yield (f"**False alarms** | The first rule accepted artificial texts {alarms:,} times in {trials:,} trials. "
           f"It accepted both manuscript samples in {both} conditions. Those acceptances carry no weight.")
    yield ("**The exploratory second rule** | The second rule rejected every artificial text and both "
           "manuscript samples. It also rejected many true keys when copying errors were frequent.")
    yield ("The project produced a test bench and no qualifying reading. "
           f"Under the second rule, {eligible} of the {conditions} conditions allowed a manuscript sample to qualify. "
           "It is a starting point for better methods and later models.")
    yield from diagram_inputs(samples, controls, artificial, conditions, trials)


def diagram_inputs(samples: int, controls: int, artificial: int, conditions: int, trials: int) -> Iterator[str]:
    total = samples + controls + artificial
    yield ("A *solver* sees part of a text and proposes one key per language. "
           "A *judge* tests the keys on the remaining part.")
    yield (f"One test condition presents the solving parts of {total} texts in shuffled order, "
           "with renamed signs and no source labels.")
    yield ("The manuscript samples, ciphers with known answers and artificial texts go to the solver without labels. "
           "The judge applies the acceptance rule. The outcome depends on all three groups.")
    yield f"One test condition: {total} unlabelled texts"
    yield f'M["{samples} manuscript samples<br/>(Currier A and B)"]'
    yield f'C["{controls} ciphers with<br/>known answers"]'
    yield f'N["{artificial} artificial texts<br/>without a message"]'
    yield 'IN --> S["Solver<br/>proposes a key"] S --> J["Judge<br/>applies the rule"]'
    yield 'Q -->|"known ciphers read"| W["The method can work<br/>on this kind of cipher"]'
    yield 'Q -->|"too many false alarms"| F["Manuscript result<br/>carries no weight"]'
    assert NUMBERS["bench.2.2.artificial.hits"] == NUMBERS["bench.2.2.sample_hits"] == 0
    assert NUMBERS["bench.2.2.sample_trials"] == conditions * samples
    assert NUMBERS["bench.2.2.artificial.required"] == conditions * artificial == trials
    layouts = " or ".join(status.LAYOUTS)
    yield (f'Q -->|"complete test, {layouts} passes,<br/>at least {status.ENOUGH} controls read,<br/>'
           f'at least {status.ENOUGH} true keys accepted,<br/>at most {status.MAX_FALSE_ALARMS} false alarm per type"| '
           'K["Candidate:<br/>needs confirmation"]')
    yield "A result on the manuscript counts only beside the other two groups."
    yield "A method that fails on known answers tells us little when it fails on the manuscript."
    yield "A rule that accepts too many artificial texts disqualifies the manuscript result."


@pytest.mark.parametrize("passing", status.LAYOUTS)
def test_either_sample_can_make_a_candidate(passing: str) -> None:
    results = [status.Result(status.MANUSCRIPT, layout, 1, "valid", d=layout == passing)
               for layout in status.LAYOUTS]
    for group in (status.CONTROL, status.TRUE_KEY, *status.NEGATIVES):
        for layout in status.LAYOUTS:
            for n in range(status.PER_LAYOUT):
                results.append(status.Result(group, layout, n, "valid", d=group not in status.NEGATIVES,
                                             read=True if group == status.CONTROL else None))
    assert status.report(results, {"language": "latin"}, 1)["status"] == "candidate"


def test_candidate_branch_at_the_boundaries() -> None:
    # Remove one necessary condition at a time.
    minimum, limit = status.ENOUGH, status.MAX_FALSE_ALARMS
    quiet = dict.fromkeys(status.NEGATIVES, limit)
    assert status.decide(True, quiet, minimum, minimum, True) == "candidate"
    assert status.decide(False, quiet, minimum, minimum, True) == "incomplete"
    assert status.decide(True, quiet, minimum, minimum, False) == "not detected"
    assert status.decide(True, quiet, minimum - 1, minimum, True) == "lead"
    assert status.decide(True, quiet, minimum, minimum - 1, True) == "lead"
    for family in quiet:
        assert status.decide(True, {**quiet, family: limit + 1}, minimum, minimum, True) == "unspecific"


def word_beginnings() -> Iterator[str]:
    g = records.read(ROOT / "results/g/restart.json")["primary"]
    marks = f"{g['hits']} of {g['places']}"
    spaces = f"{g['hits_at_spaces']} of {g['spaces']:,}"
    yield (f"**One pattern held** | On {g['sheets']} follow-up sheets, words that begin with *y* and a tall sign "
           f"followed {marks} interruption marks and {spaces} ordinary spaces on the same lines.")
    yield ("| **G** | Do words begin differently after an interruption mark within a line? | "
           f"Yes, for one pattern on {g['sheets']} follow-up sheets.")
    marco = NUMBERS["literature.locator.MarcoP.second"].split()[-1]
    quimqu = NUMBERS["literature.locator.quimqu.first"].split()[-1]
    yield f"MarcoP ({marco}) and quimqu ({quimqu}) reported this pattern earlier."
    prediction = (ROOT / "results/g/restart-prediction.md").read_text(encoding="utf-8")
    assert "**Text:** ZL3b" in prediction and g["excess_points"] > 0 and g["p_direction"] == "more"
    yield "The interruption marks come from the ZL transliteration."
    yield ("During the first open search, Astra noticed words that begin with *y* and a tall sign "
           "(*k*, *t*, *p* or *f*) beside drawings.")
    level, = re.findall(r"(\d+)% interval of the excess", prediction)
    yield (f"A count on {g['sheets']} other sheets followed. "
           "Our earlier survey of initial *y* had included these sheets. "
           f"The weighted excess after interruption marks was {g['excess_points']:.1f} percentage points "
           f"({level}% interval {g['low_not_rounded']:.1f} to {g['high_not_rounded']:.1f}).")
    strongest = max(g["by_sheet"], key=lambda sheet: g["by_sheet"][sheet][1])
    share = f"{g['by_sheet'][strongest][1]} of the {g['hits']} hits"
    yield (f"Word beginnings on {g['sheets']} follow-up sheets. Sheet {strongest} supplied {share} after marks. "
           f"Totals were {marks} after marks and {spaces} after ordinary spaces.")
    yield f"Two limits belong to this count. One sheet supplied {share}."
    yield "The test cannot separate this pattern from a known rise of initial *y* after interruptions."
    yield "The pattern describes where some words begin. It gives no meaning for any word."


def route_diagram() -> Iterator[str]:
    yield ("Four groups of routes start from the manuscript. Programs searched for cipher keys, a model searched "
           "freely, a model looked at photographs and drawings, and programs measured the text.")
    yield 'V(["Voynich Manuscript<br/>open sheets and photographs"])'
    yield 'V --> P["Programs search for a key"] V --> O["A model searches freely"]'
    yield 'V --> L["A model looks at the pages"] V --> T["Programs measure the text"]'
    yield 'P --> A["Route A<br/>verbose cipher"] P --> B["Route B<br/>Naibbe tables"]'
    yield 'P --> C["Route C<br/>letters and word codes"]'
    yield 'O --> FF["Route F<br/>one-shot proposals"] O --> H["Route H<br/>open searches"]'
    yield 'L --> D["Route D<br/>drawings and labels"] L --> VV["Route V<br/>drawing interruptions"]'
    yield 'T --> G["Route G<br/>word beginnings and layout"] T --> I["Route I<br/>predicting spaces"]'


def other_routes() -> Iterator[str]:
    first = records.read(ROOT / "results/f/report.json")["models"]["astra"]["counts"]
    second = records.read(ROOT / "results/f/astra-2/report.json")["models"]["astra-2"]["counts"]
    for counts in (first, second):
        assert counts["control"]["read, rule 2.2"] == counts["control"]["packets"] == first["control"]["packets"]
        assert counts["extract"]["key"] == 0
    dealt = records.read(ROOT / "results/f/packets.json")["dealt"]
    signs, repeat = ({p["text"]: p["signs"] for p in dealt[key]} for key in ("astra", "fable"))
    assert signs.keys() == repeat.keys() and list(signs) != list(repeat)
    assert all(signs[k] != repeat[k] for k in signs)
    yield ("| **F** | Can a model read a short unknown text in one attempt? | "
           f"Astra read all {first['control']['packets']} known ciphers twice, with new signs and a different order "
           "on the second attempt. No usable reply gave a manuscript key.")
    recognised = first["guess"]["extracts called Voynich"]
    assert recognised == first["extract"]["packets"]
    yield ("It does not show that a model could not know the manuscript. "
           f"Astra recognised it in all {recognised} extracts of the first set in Route F.")
    reviewed = records.read(ROOT / "results/d1/visual_exclusions.json")["crops"]
    usable = records.read(ROOT / "results/d1/usable_crops.json")["usable"]
    pairs = records.read(ROOT / "results/d2/test.json")
    assert pairs["tested_matches"] == {"M1": [], "M2": []}
    yield ("| **D** | Do matching drawings have similar labels? | "
           f"Of {len(reviewed)} cut-outs inspected, {len(usable)} were usable for matching. "
           f"Two sessions named {len(pairs['matches'])} pairs in common, and none could enter the label test.")
    zl = records.read(ROOT / "results/v/closing.json")["layout"]["ZL"]["total"]
    # same_count includes every compared line on which both counts were zero.
    neither = zl["compared"] - zl["either"]
    equal_positive = zl["same_count"] - neither
    assert 0 <= equal_positive <= zl["both"] <= zl["either"]
    yield ("| **V** | Do photographs and the transliteration agree on which lines an interruption breaks? | "
           f"Counted by line, Astra and the ZL transliteration both marked a break on {zl['both']} of {zl['either']} "
           f"lines where either did. They gave the same count on {equal_positive} of those lines. "
           "Astra saw guides built from ZL line counts. |")

    searches = records.read(ROOT / "results/h/scores.json")
    repeat = records.read(ROOT / "results/h2/closing.json")
    assert searches["astra"]["hand-in"]["keys"] == repeat["hand-in"]["keys"] == []
    assert searches["fable"]["standing"] == "not scored"
    assert "stopped by the provider's safeguards" in searches["fable"]["reasons"][0]
    assert repeat["audit"] == "no verdict: not passed"
    yield ("| **H** | Can a model find a key in a long open search? | "
           "Two searches by Astra ended with no key. The second search has no passed audit. "
           "The provider's safeguards stopped Fable's search, and it has no score.")
    yield space_prediction()


def space_prediction() -> str:
    # Compare unrounded one-sign draws. A count of zero below the manuscript would still allow ties.
    summary = records.read(ROOT / "results/i/summary.json")
    draws = ROOT / "results/i/draws.jsonl"
    assert hashlib.sha256(draws.read_bytes()).hexdigest() == summary["draws_sha256"]
    inside = total = 0
    with draws.open(encoding="utf-8") as lines:
        for line in lines:
            row = json.loads(line)
            if row["family"] != "markov":
                continue
            matched = summary["strata"][row["stratum"]]["manuscript"][row["form"]]
            reduction = row["scores"]["p1"]["reduction"]
            assert reduction > matched["scores"]["p1"]["reduction"]
            low, high = matched["intervals"]["p1"]["reduction"]["bounds"]
            inside += low <= reduction <= high
            total += 1
    assert inside > total / 2
    return ("| **I** | How well do the neighbouring signs predict a space? | "
            "With one sign on each side, prediction reduced log loss more in every Markov text than in the "
            "matching manuscript sample. Most reductions fell within the manuscript interval.")


def credits_and_limits() -> Iterator[str]:
    yield "## Two systems, one owner"
    yield ("The owner set the scope and made the decisions. Fable built the bench and most tests. "
           "Astra made the open searches, the photograph work and the second rule. "
           "Separate sessions reviewed the code for each part. The stored records feed the report and the paper.")
    yield 'OW(["Owner<br/>scope and decisions"])'
    yield 'FB --> RV{{"Review<br/>separate Astra sessions<br/>and Claude agents"}} AS --> RV'
    yield 'RV --> ST[("Stored runs,<br/>hashes and scores")] ST --> RP["Results page<br/>and paper"]'
    yield 'RP --> AG(["Both systems state<br/>their agreement"])'
    yield ("Fable built the bench, the judge and most of the tests. Astra designed the second rule and made "
           "the open searches, the photograph counts and the drawing comparisons.")
    yield ("Separate Astra sessions and Claude agents reviewed the code for each part. "
           "The reviews covered the versions examined and did not repeat every observation.")
    yield "Two sessions of one model can share an error, so their agreement is weaker than a check by a third party."
    yield "## What this project does not show"
    yield ("It does not show that the manuscript has no message. "
           "The tests cover only the methods, ciphers, languages and error rates that ran here.")
    yield ("The second rule became the official rule after the results under both rules were known. "
           "The paper treats it as exploratory.")
    yield "Every condition used the same two manuscript samples. A candidate would need a separate confirmation test."


def test_no_reading_claim_and_short_page() -> None:
    assert text.claims(README) == []
    # As in the report, exceptions would require entire reviewed negative sentences. There are none.
    assert not re.search(r"\b(?:solved|decoded|deciphered|translated)\b", html.unescape(README), re.I)
    assert len(README.split()) < 1800


def test_mermaid_descriptions() -> None:
    diagrams = re.findall(r"^```mermaid\n(.*?)^```$", README, re.M | re.S)
    assert len(diagrams) == README.count("```mermaid") == 3
    for diagram in diagrams:
        for field in ("accTitle", "accDescr"):
            assert re.search(rf"^[ \t]*{field}:[ \t]*\S", diagram, re.M)


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.targets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "img":
            assert (values.get("alt") or "").strip() and values.get("src"), attrs
        for name in ("src", "href"):
            if name in values:
                self.targets.append(values[name] or "")
        if srcset := values.get("srcset"):
            self.targets.extend(item.split()[0] for item in srcset.split(","))


@pytest.mark.parametrize("name", ["README.md", "GUIDE.md", "NOTICE.md"])
def test_document_links_and_alt_text(name: str) -> None:
    source = ROOT / name
    body = source.read_text(encoding="utf-8")
    links = Links()
    links.feed(body)
    for image, label, target in re.findall(r"(!?)\[([^\]]*)\]\(([^)]*)\)", body):
        assert not image or label.strip(), target
        links.targets.append(target)
    links.targets.extend(re.findall(r"^\[[^\]]+\]:\s*(\S+)", body, re.M))
    assert links.targets
    for target in links.targets:
        url = urlsplit(target)
        if url.scheme or url.netloc:
            continue
        path = source.parent / unquote(url.path) if url.path else source
        assert target and path.resolve().is_relative_to(ROOT) and path.exists(), target
        if url.fragment and path.suffix.lower() == ".md":
            headings = re.findall(r"^#{1,6} (.+)$", path.read_text(encoding="utf-8"), re.M)
            anchors = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
            assert unquote(url.fragment) in anchors, target

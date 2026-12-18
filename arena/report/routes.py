"""All that the report says by itself: the rules, the owner's decisions and the routes, in the order of the page.

This is the only place to change when a rule gets another name, a route is added, a phase ends, or the reason of a
parked route changes.
A new route is one more entry in ROUTES. As soon as results/<folder> holds its findings or final cells,
they are shown in place of "parked". A new set of model replies is one more entry in SETS.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from arena.judge import rule

RULES = tuple((r.name, r.standing) for r in rule.RULES)

DECIDED = (
    "Rule 2.2 became official on 2026-12-17. Rule 2.1 is the first rule, replaced.",
    "Our tests give a reason for the change. Rule 2.1 accepted keys fitted to text without meaning.",
    "The choice was made after the results were known under both rules.",
    "Rule 2.2 asks whether the language score F reaches T. Count one use for each unit or code with a nonempty "
    "output and one use of ? for each unknown glyph. Pool equal strings. Let c(s) count uses of string s, M count "
    "all uses and N count letters, including each ?. Add c(s) × log₂(c(s) / M) for all strings and divide by N.",
    "T is the log probability per letter if we draw each string independently at its frequency in this output. "
    "It uses no language model. Other units can give the same letters and a different T. With zero letters, "
    "D fails under both rules.",
    "Rule 2.1 takes T from the fifth percentile of language scores on passages with 20% random letters. "
    "New reports and finished log entries name the rule in status_rule. When it is absent, the top-level status "
    "is the one of rule 2.1. Each result is checked by version.",
)
OLD_WORDS = (
    "This account predates the decision of 2026-12-17. "
    "In quotations, the names of both rules have been brought up to date for display."
)
OLD_FILE = "Its names for the rules date from before the owner's decision of 2026-12-17."
OWNER = (
    ("Open", "The owner has yet to approve the paper."),
    (
        "Decided",
        "The owner chose the repository address and the licences. "
        "On 2026-12-18 the owner chose to replace private paths in Routes D1, F, H and H2. "
        "The original and released hashes are in results/redaction.json.",
    ),
)
SAME_MODEL = (
    "Astra gives an opinion on conclusions, and it also did part of the work. Each route says who built it and who "
    "gave the "
    "opinion. The builder and the Codex reviewer can be the same model. When two sessions of one model agree, that "
    "can come "
    "from chance or from a shared mistake, and it is no independent confirmation. Each opinion was given on the work "
    "as it stood then, at the commit that it names where it names one. It does not cover later changes."
)
# What to try next, by the route whose findings support the point.
NEXT = {
    "a": "Route A, hard cells: the solver that trusts the written spaces read 0 of 20 controls in all five cells. A "
    "solver that "
    "reads them would make these cells say something.",
    "c": "Route C at 37% and 56% copying error: rule 2.2 accepts the true key for 0 to 4 of 20 controls. A test that "
    "keeps its "
    "false alarms low and accepts more true keys is missing.",
    "b": "Route B: no stored solver finds the list of strings itself. It was given.",
    "f": "Route F: all extracts were recognised as the Voynich Manuscript. A blind form of this test is missing.",
    "d2": "Route D2: 83 of the 116 cut-outs have no clear page or label. "
    "The test of the labels cannot use any of these.",
}
# Routes whose cells need a limits.json, with the cells that have no note there by design.
LIMITS: dict[str, tuple[str, ...]] = {
    "b": (),
    "c": ("nomenclator-latin-5", "nomenclator-latin-37", "nomenclator-latin-56"),
}


@dataclass(frozen=True)
class ReplySet:
    """Stored replies of a model that the program of the route scores again: module.replay(folder)."""

    route: str
    name: str
    folder: str  # below results/
    module: str


SETS = (
    ReplySet("f", "first set", "f", "routes.f.run"),
    ReplySet("f", "second set", "f/astra-2", "routes.f.run"),
)


# Results that belong together. Where the first folder is stored, the page speaks of the second place or counts it, so
# that has to be there too.
PARTS = (
    *((one.route, one.folder, Path.is_dir) for one in SETS),
    ("f", "f/pilot", Path.is_dir),
    ("g", "g/picture", Path.is_dir),
    ("h", "h2", Path.is_dir),
    ("h2", "h", Path.is_dir),
    ("d2", "d1", Path.is_dir),
    ("d2", "d2/calls.jsonl", Path.is_file),
    ("i", "i/findings.md", Path.is_file),
    ("i", "i/summary.json", Path.is_file),
    *(("v", f"v/{name}", Path.is_file) for name in (
        "findings.md", "closing.json", "score-1b.json", "differences.md", "second-look.json", "second-look.md",
        "second-look/brief.txt", "second-look/tasks.txt", "second-look/pages.json", "second-look/README.md",
    )),
    ("c/findings.md", "c/coded_words.json", Path.is_file),
    ("c/findings.md", "c/checks.json", Path.is_file),
    ("p2/rule22.md", "p2/rule22.json", Path.is_file),
)


@dataclass(frozen=True)
class Route:
    key: str  # for the link inside the page
    name: str
    folder: str  # below results/
    about: str
    built: str  # who did the work
    judge: str  # who gave the opinion that is quoted
    findings: tuple[str, ...] = ("findings.md",)
    parked: str = ""  # why the stored files of the route are not shown yet
    note: str = ""  # a remark that stands beside its results
    old_words: bool = True  # its files speak of the rules in the words from before the owner's decision


NOBODY = "nobody yet"
ROUTES = (
    Route(
        "a",
        "Route A: verbose cipher without word spaces",
        "a",
        "Each letter becomes one of up to three short strings of glyphs, and the written spaces are random. One solver "
        "ignores the spaces (free). Its partner trusts them (hard).",
        "Fable",
        "Astra",
    ),
    Route(
        "b",
        "Route B: random tables",
        "b",
        "Tables in the manner of the Naibbe cipher of Greshko (2025, doi 10.1080/01611194.2025.2566408). Its list of "
        "strings is given, and the letters are to be found.",
        "Fable",
        "Astra",
    ),
    Route(
        "c",
        "Route C: code words and letters (nomenclator) in Hebrew, Arabic and Latin",
        "c",
        "Each letter has one sign, and the 100 most frequent words have a code of their own. Two cells have no codes. "
        "The copying error rate is the share of written words with one glyph inserted, deleted or replaced.",
        "Fable",
        "Astra",
    ),
    Route(
        "d1",
        "Route D1: inventory of the pictures",
        "d1",
        "Cut-outs of drawings, as a base for matching the same object on two pages.",
        "Fable agents (inventory and mask checks) and Astra (writing marks and last repair)",
        "another session of Astra, so it is a repeat and no outside opinion",
        old_words=False,
    ),
    Route(
        "d2",
        "Route D2: matching of pictures, and a test of their labels",
        "d2",
        "Do drawings that match carry similar labels? Two blind sessions of Astra compared the cut-outs of Route D1.",
        "Astra",
        NOBODY,
        note="The sessions named 37 and 71 pairs of drawings, and 25 pairs stand in both lists. In each of "
        "these 25 pairs the page or the label of at least one drawing is not clear, so none could enter the test of "
        "the labels. The stored "
        "map of pages and labels had fixed this before the sessions began. So the question is open, and this is no "
        "answer against it. Both lists come from one model, and nobody has checked the pairs.",
        old_words=False,
    ),
    Route(
        "i",
        "Route I: the written spaces",
        "i",
        "Are the spaces of the manuscript easier to predict than those of known texts?",
        "Astra",
        "another Astra session and four Claude reviewers of the first run (results/i/README.md)",
        old_words=False,
    ),
    Route(
        "f",
        "Route F: free proposals of a model",
        "f",
        "A model gets 12 texts in unknown signs, one at a time, and gives a key or abstains. Counts only, no status.",
        "Fable wrote the test, and Astra gave the replies",
        NOBODY,
        note="Fable was not asked. The provider's safeguards stopped the same model in Route H, and the owner decided "
        "that it does not take part. Its packets went to Astra as the second set: the same texts with other signs, in "
        "another order. So the two sets are no independent tests, and their counts must not be added up. A comparison "
        "of two models is missing.",
        old_words=False,  # the file says which of its tables are from before the decision
    ),
    Route(
        "g",
        "Route G: the link between word edges, and which model predicts the text",
        "g",
        "Measurements of the text. They have no status, and they say nothing about language or meaning.",
        "Fable",
        "the other model, which the file does not name",
        note="STRING, HABIT and self-citation were left out of the comparison of models. They are simulators without a "
        "normalised probability, so they give no bits for each glyph.",
    ),
    Route(
        "g-restart",
        "Route G, extension: the first word after a drawing",
        "g",
        "The open attempt of Route H reported a pattern. It was tested once more on other pages. This is a "
        "description of the text, without a status.",
        "Fable wrote the test; Astra had found the pattern",
        "Astra, which had found the pattern, so it is no outside opinion",
        findings=("restart.md",),
        note="The pattern was known before: MarcoP (2019) and quimqu (2026) reported it on the forum voynich.ninja, "
        "the sharper form too. This route adds a rule that was fixed before the count on other sheets, counts with "
        "intervals, and a check of the ink. The sharper form was seen here only after the count, so it has no p value. "
        "On the new sheets, words that start with a tall sign, with or without a y in front, are "
        "about as "
        "common after a drawing as elsewhere, and after a drawing 0 of 223 words start with a bare tall sign. On the "
        "old "
        "sheets it is 2 of 389. One more check came after the count, so it is exploratory: the excess stayed when the "
        "last sign of the word before was held equal.",
    ),
    Route(
        "v",
        "Route V: interruptions in the photographs",
        "v",
        "Do the breaks that Astra marked in photographs agree with the <-> marks in the ZL transcription? "
        "The photograph tests are closed. They have no cell status.",
        "Astra, who also marked the photographs",
        "Fable at closure and two Fable observers afterwards",
        old_words=False,
    ),
    Route(
        "h",
        "Route H: open attempts",
        "h",
        "A model gets the solving parts of the two texts, the open photos and all tools, and works as it likes. It may "
        "hand in up to five keys.",
        "Fable wrote the frame; Astra made the attempt",
        NOBODY,
        findings=("README.md",),
        note="Fable's attempt started and was stopped by the provider's safeguards. It is interrupted and unscored, "
        "and that "
        "is no result. Astra made a second attempt, which has its own part below.",
    ),
    Route(
        "h2",
        "Route H, second attempt",
        "h2",
        "A new session of Astra, with the same texts and photos and a revised brief. The brief no longer speaks of "
        "another model, and the check of keys and the list of opened files were repaired. results/h2/README.md names "
        "each change.",
        "Fable wrote the test and Astra made the attempt",
        "a separate Astra session in Codex, the same model that made the attempt",
        findings=("README.md",),
        old_words=False,
    ),
    Route(
        "p2",
        "Base: the first whole cell",
        "p2",
        "A simple cipher in Latin. It checks the bench itself: this cipher is easy, so the solver has to read it.",
        "Fable",
        NOBODY,
        findings=(),
    ),
    Route(
        "rule22",
        "Rule 2.2 on 760 true keys",
        "p2",
        "How often did the rule accept the true key at each copying error rate?",
        "Astra (rule design)",
        "Codex (recount)",
        findings=("rule22.md",),
        old_words=False,
    ),
)

# Voynich Arena: reference guide

This guide holds the detail behind the [front page](README.md).
Voynich Arena tests cipher methods on the Voynich Manuscript (Beinecke MS 408).
A method, called a solver, finds a key from one part of a text. A judge checks it on other sheets.
The same test runs on two manuscript texts (Currier A and B), on real texts in known ciphers
(controls) and on texts without meaning (negatives). Those comparisons show how often the method
works and how often it raises a false alarm.

## Result in five sentences

Across 26 completed tests, called cells, there was no candidate and no lead under either rule.
Rule 2.2 became official on 2026-12-17, after the results were known under both rules.
Rule 2.1, the first rule, raised too many false alarms in 22 cells.
Under 2.2 the judge counted all 20 controls in 13 solver cells and 2 reference cells as read,
counted 0 of 20 in the five hard-space cells of Route A and rejected most true keys in the remaining six cells.
These results apply only to the methods, ciphers, languages and error rates tested here.

## Paper

The paper ([Markdown](paper/paper.md) or [offline HTML](paper/paper.html)) examines false alarms in
decipherment tests and how words begin beside drawings in the Voynich Manuscript.
Both systems state their agreement in the paper. The owner has chosen the repository address and has yet to approve the paper.

## Install

Use Python 3.11 or later and Git. Start in the root of a fresh checkout of the revision you want to test.
Use a shell without a `PYTHONPATH` override. Installation needs access to a package index for the
build dependency `setuptools>=68` and the runtime and test packages in [pyproject.toml](pyproject.toml).

    python -m venv .venv

Activate the environment with `.\.venv\Scripts\Activate.ps1` in PowerShell or
`source .venv/bin/activate` on Linux or macOS. In that same shell, run these commands from the repository root.

    python -m pip install -e ".[dev]"
    python -m arena verify
    python -m arena score examples/sample.json

Check each exit code before continuing. The sample should give two unrated results with D true,
first under rule 2.2 and then under rule 2.1.

## Check the results

Open [the report](report/index.html) in a browser. It works offline. Expand a cell to see both rules,
including the four false alarm counts, the 95% intervals and the scores on A and B.
The [attempt log and evidence notes](results/README.md) list each run, its limits and what the build can check.
See [how scoring works](docs/scoring.md) and [who built and reviewed each part](docs/provenance.md).

    python -m arena verify
    python -m arena recheck results/p2/20261217T080133Z-simple-latin-0-2c2b
    python -m routes.f score
    python -m routes.f score-2
    python -m routes.v close-2 --check
    python -m arena report --out build/check.html

`verify` checks the committed data hashes. `recheck` rebuilds the inputs from seeds and checks their hashes,
the keys, both results and the log. The two Route F commands score the stored replies without contacting a model.
The Route V command rebuilds the closing record from stored files. The report also checks the two later
inspections against the frozen line counts and regenerates the second-look page in memory.
Neither command needs photographs. When comparing cell reports, `recheck` and the report build allow
an absolute difference of at most `1e-6` between floats. A mismatch gives exit code 1.
The report checks 22 cells from their inputs. For the four Arabic cells it checks
the stored status file's hash, the log, the counts and the intervals. Their inputs are absent.
Omit `--out build/check.html` to replace `report/index.html` after a successful build. Check the exit code.
A failed check leaves the old page in place.

For the code checks, run these commands from the same folder.

    ruff check .
    mypy arena
    pytest -q

The full suite took between 40 and 61 minutes in two runs on one Windows computer.
The suite runs cells on test data. Two tests need sealed originals and are skipped by default.
One needs the original tuning file. Route V skips tests that need the f1r calibration photograph when it is absent.
Two expected failures show how rule 2.1 accepts keys fitted to Markov text.

## Quickstart for a new solver

For a complete run with no edits, start in a clean Git checkout and skip to [Run a final cell](#run-a-final-cell).
To try your own solver, create `routes/mine/solver.py` and `routes/mine/cell.json`. No `__init__.py` is needed.
This example assigns the most common signs to the most common letters in the word list.
It illustrates the interface. Start with this Python file.

    """The most frequent sign becomes the most frequent letter, and so on. A minimal example."""
    from collections import Counter


    def solve(lines, model, seed, settings):
        signs = Counter("".join(word for line in lines for word in line.words))
        uses = Counter("".join(model.words))
        letters = sorted(model.alphabet, key=lambda x: -uses[x])
        units = [{"glyphs": sign, "out": letters[min(i, len(letters) - 1)], "cost": 1, "pos": "any"}
                 for i, (sign, _) in enumerate(signs.most_common())]
        return {"schema_version": 2, "space_mode": "hard", "language": model.name, "units": units}

Put this in `routes/mine/cell.json`.

    {"name": "quick-latin-0", "route": "mine", "family": "simple", "language": "latin", "error": 0.0,
     "languages": ["latin", "italian"], "solver": "routes.mine.solver", "settings": {}, "threads": 4,
     "time_limit_s": 60, "uses_model": false}

The runner calls `solve(lines, model, seed, settings)` once per language. Return the same key for the same inputs.
Each line has a sequence of words, with one character per glyph. The model gives the alphabet, its 100 most frequent
words and a letter probability table. See [the types](arena/types.py), [a working solver](routes/base/simple.py)
and [its cell](examples/cell-simple-latin.json).

### Try controls first

    python -m arena tune routes/mine/cell.json --controls 2 --negatives 1

Tuning uses seeds 1 to 999. It sees only controls and negatives. Each rule prints `tuning, no status`.
Read `control` for the number of controls read and `true_key` for the number the judge accepts with the right key.
The next four rows count false alarms. A missing or invalid run prevents a count for its group.

### Set the cell and key

Use all the fields shown above. Start the name and route with a lowercase letter or digit. Later characters can also be hyphens.
The route names the folder under `results/`. Choose `simple`, `homophonic`, `verbose_hard`, `verbose_free`
or `nomenclator` as the cipher family. The copying error is the fraction of words with one glyph added,
dropped or changed, from 0 to 1. Search at least two different languages, including the control language.
List them in order of preference for ties. Give the solver's module path and a JSON object for its settings.
Set 1 to 24 parallel processes. A positive `time_limit_s` covers all solver calls for one input.

A version 2 key names the language and how to treat spaces. In `hard` mode each word stands alone.
In `free` mode units can cross spaces. A line always ends a segment.

- Give up to 450 units. Each maps one or more glyphs without spaces to zero to four letters of the alphabet.
  Costs range from 0 to 1,000,000,000 with at most six decimals. Lowest total cost wins.
  A tie favours the longer first unit, then the earlier one in the list.
- Use `pos` of `any`. Hard mode also allows `word` for a whole word, or `start` immediately followed by `end`
  to cover a whole word. Each glyph string and position pair must be unique.
- Hard mode allows up to 100 distinct whole-word codes. In `codes`, each object has a `word` and an `entry`
  from 0 to 99 in the frequent word list. A code takes priority over units.

To check one key, run `python -m arena score examples/sample.json`. An attempt needs `lines`
(one string per line, words separated by spaces) and `key`. The field `name` is optional.
The reader rejects repeated JSON fields and line breaks inside a line. For a bare key use
`python -m arena score key.json --text lines.txt`. A single key is unrated because it gives no false alarm rate.
A key that breaks the format is invalid. A valid key can fail the test.

### Run a final cell

A final run needs Git history. A source archive alone lacks it. Keep the Git tree clean outside `results/`
throughout the run, including untracked files. The runner checks the commit before, during and after the run.

Use a fresh checkout for this example. The Latin cell and solver are already committed. The last two commands
add a run to the local results and check it. Run the repository checks above before adding new results.

    python -m arena tune examples/cell-simple-latin.json --controls 2 --negatives 1
    python -m arena final examples/cell-simple-latin.json
    python -m arena recheck RUN_FOLDER

Replace `RUN_FOLDER` with the path on the last line of `final`. For your own solver, register its route in
`ROUTES` in [arena/report/routes.py](arena/report/routes.py). The report refuses unknown routes. Commit the
cell, solver and route changes locally. Then use `routes/mine/cell.json` in place of the Latin cell above.

A cell shuffles 20 controls, 20 negatives of each of four kinds and texts A and B into 102 runs.
Scoring waits until the runner logs completion.
To compare two solvers on the same inputs, give `final` two cell files with different names and matching test
conditions. Both must finish before scoring. Resume an interrupted run with `python -m arena final --resume RUN_FOLDER`.

A solver error or timeout counts as missing and stays in the record. A process failure outside the solver can be
retried on resume. A judge error makes that run invalid. Its record gives the job, rule and cause.
A missing, invalid or unaudited run makes the cell incomplete.

### Protect the test

The solver gets the fitting lines in new glyph signs. It sees anonymous sheet and page identifiers such as
`s1` and `p1`. The original names and the role of each input are hidden.
It must never read `results/` or `data/corpora/`. The runner has no sandbox. Review the solver for these reads.
Statistics such as alphabet size can still give away the kind of input.

Set `uses_model` to true for a model or agent. Before scoring, your program must join its audited call records
to each job in `calls.jsonl`. The runner cannot do that for you. See the [audit instructions](results/README.md#model-calls).

## What is stored and what is missing

Each final run has a start entry in its route's `final_runs.jsonl`, even if interrupted. Run folders hold settings,
seeds, hashes and keys where available. New reports and finished log entries use `status_rule` to name the
rule behind `status`. Without that field, `status` belongs to 2.1. Read both entries in `rules` by version.

The repository includes the open text, page lists and most language files. The [paper/](paper/) folder
holds the paper, reading notes, number register, figures and build scripts. Run `python -IB paper/build_html.py`
to rebuild [paper.html](paper/paper.html) from [paper.md](paper/paper.md) and [paper.css](paper/paper.css).
The `dev` and `paper` extras both supply Matplotlib for the figures.

**How far the paper's numbers are checked.** `paper/numbers.py` rebuilds the register `paper/numbers.json`
(2,144 entries) from the stored results, and a test compares it byte for byte. A second test compares the numbers
printed in `paper.md` with 1,620 of those entries. Some of these comparisons check only that the value occurs in the
named section or table. A value moved to another row of the same table, or a claim repeated elsewhere, can pass.
Row assignments and repeated claims were checked by hand. The other 524 entries have no printed value of their own
or were checked by hand. They fall into eight classes that `HAND_CHECKS` in `tests/paper/test_numbers.py` lists:
identifiers and citation locators, counts and settings given in words, individual score differences and Figure 1
ranges, unprinted breakdowns of trials, supplementary estimates and intervals, audit outcomes and drawing
simulations, intermediate layout counts and secondary analyses, and details of the photograph pilots.
The repository omits the sealed originals, photos, raw works, Arabic input and model files, and some model work folders. The
[evidence notes](results/README.md#what-is-taken-as-stored) list which claims depend on stored records.

**Route V, photographs.** The [tests are closed](results/v/findings.md). Astra and the ZL transcription
both marked a break on 392 of 408 lines where either did. They gave the same count on 380 of those lines.
Astra saw numbered guides based on ZL line counts and may have known the pages. The
[second look](results/v/second-look.md) changed no score. Layout alone cannot identify the signs after a drawing.

The page list `data/image_pages.csv` is wrong for photos 165 to 167 of f90. The data manifest and Route D2
record its hash. [The photo note](results/README.md#photos-165-to-167) explains the effect on each route.
Route D2 checks the code against hashes fixed at commit `7b5333e`. This release omits that commit.
The Route H kit keeps its original rule names because `results/h2/kit.json` records its hash.

## Limits

The judge sees whole sheets with at least 25% of the words and at least 1,500 words.
That is 27.9% of the words of text A and 50.4% of the words of text B.
Every cell uses those same two texts. The reserve stays closed. A candidate or lead needs a separate confirmation test.

**Rule 2.2, official.** The language score F must reach T. Count one use per unit or code with nonempty output
and one use of `?` per unknown glyph. Pool equal strings. With c(s) uses of string s, M total uses and N output
letters including each `?`, add `c(s) × log₂(c(s) / M)` over all strings and divide by N.
This gives the log probability per letter of drawing the strings independently at their frequencies in that same
output. T uses no language model. Other units can give the same letters a different T. Zero letters fail both rules.

**Rule 2.1, first rule, replaced.** T is the fifth percentile of language scores for passages with 20% random letters.
Both rules also test length, coverage and repetition. A control counts as read only if the output passes,
the language is right and the edit distance is at most 30% of the true text length.

In [tuning on 760 true keys](results/p2/rule22.md), rule 2.2 accepted 190, 186, 62 and 2 of 190
at 0%, 5%, 37% and 56% copying error. Rule 2.1 accepted 190, 190, 127 and 100.
The stored replay with the final language files gives 190, 187, 62 and 2 under 2.2 and 190, 190, 127 and 102
under 2.1. The cause of the difference is unknown. Latin gives 20 of the 38 keys per family and error rate.
The other three languages give six each. A miss has little weight at 37% error and none at 56%.
Run `python -m results.p2.rule22` to recount the stored decisions.

In the [smaller tuning runs](results/README.md#smaller-tuning-runs), rule 2.2 accepted the true key for
59 of 60 controls without copying errors, 30 of 36 at 5%, 0 of 6 at 20%, 0 of 6 at 37% and 0 of 4 at 56%.

False alarms measure only the kinds of negatives tested. Even with a 10% false alarm rate, the chance of at most
one alarm in 20 draws is about 39%. See [the status table](results/README.md#the-statuses-first-match-wins)
and [sources and licences](results/README.md#sources-and-licences).
The code is under the [MIT licence](LICENSE), and the paper, the documents and the results are under
[CC BY 4.0](LICENSE-CC-BY-4.0). [NOTICE.md](NOTICE.md) lists the material from other sources.

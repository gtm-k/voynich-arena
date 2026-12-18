# How to read the stored results

Start with [the report](../report/index.html) or [the solver guide](../GUIDE.md).
All paths and commands below start at the repository root.

## Attempt log

One line for each final run, in the order of the report. All 26 are complete, and none was stopped.
Rule 2.2 became official after the results were known under both rules. Under rule 2.1,
the cells of Routes A, C and p2 are "unspecific". Too many negatives pass for the manuscript result to carry weight.

| Route | Cell | Rule 2.2, official; controls read | Rule 2.1, first rule, replaced | Recomputed in the report |
|---|---|---|---|---|
| a | latin-0-free | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | yes |
| a | latin-0-hard | solver blind; 0 of 20, 95% interval 0.00 to 0.17 | unspecific | yes |
| a | italian-0-free | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | yes |
| a | italian-0-hard | solver blind; 0 of 20, 95% interval 0.00 to 0.17 | unspecific | yes |
| a | latin-5-free | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | yes |
| a | latin-5-hard | solver blind; 0 of 20, 95% interval 0.00 to 0.17 | unspecific | yes |
| a | latin-abbr-0-free | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | yes |
| a | latin-abbr-0-hard | solver blind; 0 of 20, 95% interval 0.00 to 0.17 | unspecific | yes |
| a | italian-5-free | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | yes |
| a | italian-5-hard | solver blind; 0 of 20, 95% interval 0.00 to 0.17 | unspecific | yes |
| b | known-latin | not detected; 20 of 20, 95% interval 0.83 to 1.00 | not detected | yes |
| b | known-italian | not detected; 20 of 20, 95% interval 0.83 to 1.00 | not detected | yes |
| b | random-latin | not detected; 20 of 20, 95% interval 0.83 to 1.00 | not detected | yes |
| b | random-italian | not detected; 20 of 20, 95% interval 0.83 to 1.00 | not detected | yes |
| c | simple-hebrew-5 | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | yes |
| c | simple-arabic-5 | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | no (licence) |
| c | nomenclator-hebrew-5 | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | yes |
| c | nomenclator-arabic-5 | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | no (licence) |
| c | nomenclator-hebrew-37 | rule blind; 3 of 20, 95% interval 0.03 to 0.38 | unspecific | yes |
| c | nomenclator-arabic-37 | rule blind; 0 of 20, 95% interval 0.00 to 0.17 | unspecific | no (licence) |
| c | nomenclator-latin-5 | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | yes |
| c | nomenclator-latin-37 | rule blind; 1 of 20, 95% interval 0.00 to 0.25 | unspecific | yes |
| c | nomenclator-hebrew-56 | rule blind; 0 of 20, 95% interval 0.00 to 0.17 | unspecific | yes |
| c | nomenclator-arabic-56 | rule blind; 0 of 20, 95% interval 0.00 to 0.17 | unspecific | no (licence) |
| c | nomenclator-latin-56 | rule blind; 0 of 20, 95% interval 0.00 to 0.17 | unspecific | yes |
| p2 | simple-latin-0 | not detected; 20 of 20, 95% interval 0.83 to 1.00 | unspecific | yes |

"rule blind": D accepted fewer than 10 of 20 true-key decodes. This result does not establish the cause or the
solver's capability. The number of true keys that D accepted in these cells, in the order of the table, is 4, 0, 0, 0,
0 and 0 of 20.
A solver key can pass D when the true key does not, as in the Latin nomenclator cell at 37% copying error.

Route p2 is the first cell, which checks the bench. The number in a name is the copying error in percent. Route B is
the cipher of Greshko with his list of strings given. That list leaves more than a quarter of the judged glyphs of the
manuscript unused, so "not detected" follows there from the list alone, whatever the letters are. The other routes
have no cell:

- **Route D1**, inventory of the pictures: 163 cut-outs were looked at one by one, 47 were left out, and 116 can be
  used for matching (23 parts of plants, 66 figures, 27 plants).
- **Route D2**, matching of the pictures: done by Astra, with the result "too few pairs" (results/d2/findings.md). Two
  sessions named 25 pairs in common, and none could enter the test of the labels, because the page or the label of a
  drawing is not clear in each of them. That is no answer to the question of the route.
- **Route V**, [photographs](v/findings.md). The tests are closed. Astra saw 125 anonymous pages with guides
  based on ZL line counts. Astra and ZL both marked a break on 392 of 408 lines where either did.
  Counts matched on 380 of those lines and 2,568 of 2,596 lines overall. Astra got 168 of 168 control items right. Counts matched
  on 249 of 249 comparable repeat lines. After scoring, [Astra inspected the differences](v/differences.md)
  and [two observers checked the lines](v/second-look.md). Neither inspection changed a score.
  The tests of signs and gap widths stopped before the main comparisons.
- **Route I** measures how well the signs beside a gap predict a space. See [the tables](i/findings.md).
- **Route F**, free proposals: Astra got 12 texts in unknown signs. It read 4 of 4 controls and gave no key for the 4
  negatives and the 4 manuscript extracts. It recognised the manuscript in all 4 extracts, so it was not blind, and
  its silence on them carries little weight. Fable was not asked, because the provider's safeguards stopped the same
  model in Route H. Its packets went to Astra as a second set, the same texts in other signs: 4 of 4 controls read, no
  key for the 5 other texts with a usable reply, and 3 calls lost to a failed audit. The sets must not be added up.
- **Route G**, measurements of the text, with an extension on words after a drawing. Others reported that pattern
  before; results/g/restart.md names them. Descriptive, no status.
- **Route H**, open attempts: Astra handed in no key. Fable's attempt started and was stopped by the provider's
  safeguards; it is interrupted and unscored. A second attempt of Astra handed in no key either, and its audit gave no
  verdict, which is no pass.
  `results/h/astra/submission/solver.py` ran with its own copy of `arena` and fails with the current code
  because it uses `rule.PROPOSED`, now called `rule.OFFICIAL`.

The [project record](../docs/provenance.md) lists the builders, reviewers and observers.
The builder of a route and its Codex reviewer can be the same model. When two sessions of one model agree, that is no
independent confirmation. The report says for each route who built it and who gave the opinion. Each opinion was given
at the commit that it names, where it names one, and it does not cover later changes.

## Photos 165 to 167

The candidate lists in `data/image_pages.csv` cannot identify the panels of f90.
Photos 165 and 166 show three plants between them, yet both lists give only f90r1 and f90r2 for f90.
Photo 167 brings the total to four. The exact assignment to the four panels is uncertain.
Both `data/manifest.json` and `results/d2/map.json` store the CSV hash. The table stays as recorded.

- `tools/prepare.py` makes the table from labels. The open view and Route H use all possible pages to select photos.
  The four f90 panels are on the same open sheet, O1. Photo 165 also lists two panels of f89 on O2.
- Route D1 allows all four f90 panels when it maps the plants. Route D2 marks these photos unclear.
  See `routes/d/inventory/counts.py` and `routes/d/match/mapping.py`.
- Route G and the report use the column for known pages to look up image sizes. The three rows have only
  candidates, so that lookup gives them no certain page.

- Route V left all three photographs out of the test. See [the panel note](v/f90.md).

## Model calls

A cell with "uses_model" needs more than this bench does by itself. Each run needs at least one record in
calls.jsonl in its run folder, with the run id RUN_FOLDER.JOB: the name of the run folder, a point, and the name of
the file of that run in runs/ without ".json". For each role of a run, the last record needs a passed audit.
codex_call and finish in arena/models.py write such records to the folder that the solver gives them. The solver
does not know its run folder or the job, so your own program has to join the records under these ids before the
cell is scored. "final" judges right after the last run, so the join has to come before that. Without them the runs
count as "unaudited", and the cell is "incomplete". No stored cell uses a model, and no command here joins the
records. "uses_model" is a declaration: nothing tests it, and a review of the solver must confirm it.

- The pilot of Route F: `python -m routes.f pilot FOLDER ROUND` sends two tuning packets, one control and one
  negative, with the Codex command line (bin/codex.cmd in the home folder, CODEX in routes/f/run.py). It is not the
  experiment with 12 packets. FOLDER gets the inputs only; the replies go to results/f/pilot/ROUND-01 and ROUND-02.
  ROUND is 1, 2 or 3, and the stored pilots hold all three, so a new pilot needs a new entry in PILOTS. The role
  "astra", its prompt and its effort are fixed in the code. The model is not: the call gives no model name, so Codex
  takes the one of its own configuration (config.toml), and the record of the call stores that name. Check it before
  you call the replies those of Astra. No command here runs the 12 packets with another model.

## Smaller tuning runs

In the route tuning folders (`results/*/tune-*`), rule 2.2 accepted the true key for 59 of 60 controls without
copying errors, 30 of 36 at 5%, 0 of 6 at 20%, 0 of 6 at 37% and 0 of 4 at 56%.
These samples differ from the [760 keys used to tune the rule](p2/rule22.md).

## The statuses, first match wins

| Status | Meaning |
|---|---|
| incomplete | a run is missing, invalid or unaudited (no passed audit, or stored files that do not match their hashes) |
| unspecific | a negative family has 2 or more false alarms in 20 |
| candidate | D is true on a manuscript text, and both control counts are at least 10 of 20 |
| lead | D is true on a manuscript text, but a control count is below 10 |
| rule blind | D accepts fewer than 10 of 20 texts that were read with the true key |
| solver blind | the solver reads fewer than 10 of 20 controls |
| not detected | none of these |

The reason for an invalid run can include text from the machine and can differ between computers.

## Build the report

    python -m arena report

This writes over the committed report/index.html (`--out FILE` writes elsewhere). A failed build leaves the old page in place, so look at the exit code. A test
compares the committed page with the one that the stored statuses give (tests/report/test_report.py).

On Windows, write the report on the same drive as the observer records. Keep reports you plan to share
inside the checkout. Elsewhere, the links to those records can reveal your user name and the path to the checkout.

It shows rule 2.2 first. For each final cell with inputs, it repeats the judgment under both rules and
compares the result with the stored status. Two floating-point values may differ by at most `1e-6` in
absolute value. A mismatch stops the build with exit code 1 and names the cell. Hashes must match exactly.
The page is one file and asks for nothing from the network.

Four cells of Route C use Arabic texts under CC BY-NC-SA. Their inputs are not in git, so the report shows their
stored status and says so. For these it checks the SHA-256 of status.json, the log of final runs, and that the status
follows from the stored counts. The build also derives these again: both sets of replies of Route F, the credited
cut-outs of Route D1, the picture test of Route G, and the end of both open attempts of Route H. The measurements of
Route G and the results of Route D2 come from stored files. The page uses the current rule names when it quotes earlier accounts. The source files retain their original conclusions.

For Route D1 it calls the functions that made the stored files: the boxes from the replies, the places of the cut-outs,
the boxes that were painted again (from every call about the same photo), both rounds of the mask check, the rules for
usable cut-outs, and the review. A cut-out counts only when it comes out with the same kind, file and hash. The section
"What is taken as stored" lists what the build cannot check.

These stop the build:

- a started run whose folder or run.json is gone, a run folder that no log names, and a run without its one "started"
  line. A run with a status needs its "finished" line too.
- a cell in the folder of another route, and a limit note that is gone, damaged or written for another cell.
- a credited reply of Route F, or a call behind a credited cut-out of Route D1, without a passed audit. A cut-out also
  rests on the calls about other cut-outs whose paint lies in it.
- a stored result that does not follow from the replies. The replay rejects a reply to another question, from the
  wrong model or from another call. This stops the build when a credited result needs that reply. In Route F and in
  the mask check of Route D1, the hashes of the input files have to fit too.
- a record of opened pictures (fable-reads.json) that belongs to another call.
- a missing part, a file in place of a folder or a folder in place of a file when the rest of the route is present.
  This covers the second set and pilots of Route F, the picture test of Route G, either open attempt of Route H,
  the Route V records and both later inspections, the findings and summary of Route I, the tables of Route C
  and the rule comparison, and the records of Route D1 and calls.jsonl of Route D2 alongside Route D2.
  The full list is PARTS in arena/report/routes.py.
- a missing or wrong closing record. Route H needs scores.json in results/h and closing.json in results/h2. Each
  folder must have only its own record. A change after the freeze or closure also stops the build, as does a flagged
  place without both answers or a key in an attempt whose audit gave no verdict.
- a difference in the Route V closing replay or a disputed line that differs from the frozen counts.
  Use `python -m routes.v close-2 --check` for the closing record alone.
- a missing or changed file in the four [observer records](v/second-look/README.md). The report checks
  their SHA-256 hashes with LF line endings. It compares the task order and page map with the replies.
  These checks are separate from the closing record.
- a missing or invalid observer reply, a repeated task, a repeated field in any object in
  [second-look.json](v/second-look.json), a wrong total in that file or any
  difference between [the second look](v/second-look.md) and the page generated from the replies,
  frozen counts and informed judgments. The check covers all 60 lines, both counts and both certainty flags.
  A changed reply fails even when it leaves the totals unchanged. To regenerate the page after checking
  the source records, run `python -m arena.report.observers`.
- two different records of one model call.

These do not stop it:

- A failed call or rejected reply that no credited result uses. The page names it. In Route D1 the build skips the
  stored reasons for cut-outs that need the call and for others of the same drawings. It still compares all counts.
- A run that was started and never finished. The page names it.
- A missing text of a route (findings.md, README.md or restart.md), except the findings of Routes I and V. The page names it.
- A missing folder of a whole route. The page then says that nothing is stored for it.
- What it cannot see: a run whose log lines and folder are both gone, a lost "complete" line, and a lost record of a
  call that nothing credited needs.

### What is taken as stored

The photos, the cut-outs, the working folders of the models and the transcripts of Fable in Route D1 are not in git.
So the build cannot check the points of this list. A wrong value in one of them can change the page, and the build
does not see it.

- **The audit of each call** comes from the call record. The build does not audit the transcript again.
  A rejected reply stops the build if a credited result needs it. In Route D1 the page names unused replies that the
  replay rejected despite a recorded pass. The audit total keeps the recorded outcome.
- **The pictures that Astra got** (Routes D1 and G): the names, the order and the hashes of the attached files, and
  which photo or cut-out each of them shows.
- **Route D1**: the pictures behind the hashes of the photos and cut-outs; which pictures the checker opened
  (fable-reads.json) and the question that it got (fable-tasks.json); the ink and the source of the planted glyphs
  (mask-1-plan.json, mask-2-plan.json); how alike two drawings are (twice.json); what the review by eye saw
  (visual_exclusions.json); the cards and the result of the calibration; usable_map.json and counts.json.
- **The quoted text of every route** (findings.md, README.md, restart.md): its numbers are not compared with the counts
  of this build.
- **Fixed summaries in arena/report/routes.py** appear only with their source text. Route D2 reports 37 and 71 pairs
  and 25 pairs in common (results/d2/findings.md). Its counts in results/d2/test.json give 83 of 116 cut-outs
  with an unclear page or label. In Route G,
  0 of 223 words on the new sheets and 2 of 389 on the old sheets start with a bare tall sign after a drawing
  (results/g/restart.md).
- **The cells**: the notes of Routes B and C (limits.json), of which the build checks only that each one is for its
  cell; the shares of the words that D sees (results/p2/units.json); the counts in the status of the four Arabic
  cells.
- **Route D2**: all files, its 8 calls too. Its programs compare the code with the hashes in pre_join.json. Later
  changes of arena/ and routes/d/inventory/ do not fit these, so they run only with the code of commit 7b5333e.
- **Route F**: the hashes of the input files of each packet (packets.json).
- **Route G, picture test**: the sample (sample.json); the question of the four calls that marked the places, which is
  only compared with its own stored request; the one wrong place that the author named (places.json); the grades of
  Fable (answers-fable.json), which have no record of a call.
- **Route G, measurements**: every number in findings.md, restart.md and the JSON files beside them.
- **Route H**: frozen.json and closing.json with their counts and hashes, such as the scripts that could not be traced;
  the hashes of Fable's folder; the places that the audit flagged, and what the two readers said of them
  (flagged-astra.json). The build checks that the other files still fit these.
- **Route V**. The build repeats the [closing calculation](v/closing.json) from the frozen answers and
  open text. It checks [the differing lines](v/differences.md) by page, line and both counts. It counts the
  informed judgments and recomputes [the observer totals](v/second-look.json), including the other lines.
  The images, guide placement, judgments, observer replies and recorded review figures remain as supplied.
  [findings.md](v/findings.md) is the record at closure. [second-look.md](v/second-look.md) came later.
  The two observers received the [brief](v/second-look/brief.txt), a shuffled task list and guided photographs.
  Their calls are outside the Route V log and access audit. The orchestrator copied counts and certainty
  flags by hand. The build cannot verify what they saw or compare the copy with the original replies.
  See the [limits of the record](v/second-look/README.md).
- **Route I**. The page reads the scores and ranks from `results/i/summary.json`. It uses one sign on each
  side of a gap in raw EVA. The fit, validation and comparison draws stay as stored.
  The review account in `results/i/README.md` concerns the first run.
- **Route C and the rule comparison**. The page reads `results/c/coded_words.json` and `results/c/checks.json`
  and counts the decisions in `results/p2/rule22.json`. It does not repeat the experiments.
  Run `python -m routes.c.coded_words --check` and `python -m routes.c.checks --check` for the available inputs.
  The Arabic rows and the calibration check that needs raw works stay as stored.

## Before public release

### Stored accounts and data

- The accounts for Routes A, C, D1, D2, F, G, H, H2, I and V and the rule records under `p2` refer to the
  private plan, its specification or numbered phases. For example, [Route A](a/findings.md) explains a
  change in run order. The [corpus notes](../data/corpora/SOURCES.md) cite the specification too.
- Local paths changed in 243 files across D1 (1 call log), D2 (1 log), F (57 files), H (98 files),
  H2 (85 files) and I (1 log). The copies use `HOME` for the home folder. H2 already hid the user name.
  The D2 and I logs use `PROJECT` for the Git worktree folder. The V brief uses `<folder>` in place of the local path.
- The open searches refer to reports and work files from the attempt folders. The release omits those files.
  The V closing record cites a review that is unavailable. Its recorded hash and finding remain.

### Source code and tests

- Route B cites the plan, specification and numbered phases in `routes/b/cipher.py`, `routes/b/key.py`
  and `routes/b/limits.py`. Similar references occur in D1 (`routes/d/inventory`), F (`routes/f`),
  H (`routes/h`), V (`routes/v`) and `results/p2/rule22.py`.
- D2 (`routes/d/match/__main__.py`) and G (`routes/g/restart_left.py`) refer to plans kept in this
  repository. The G model tests also refer to a plan.
- Check `arena/controls`, `arena/core`, `arena/lang`, `arena/types.py`, `arena/report`, `tests/controls`,
  `tests/lang`, `tests/report` and `tests/integration` for specification or phase references.
- `arena/audit.py`, `arena/core/seal.py`, `arena/models.py`, `routes/h/check.py` and `routes/h/close.py`
  use local folder names or patterns. The launchers in `routes/d/inventory/calls.py`, `routes/f/run.py`
  and `routes/g/picture.py` look for a program under the home folder.
- `routes/d/inventory/reads.py` and tests under `tests/audit`, `tests/core`, `tests/report` and Routes C,
  D1, F and H use example paths or check for local paths.
- Before sharing a report built with `--out`, check the links to the observer records for local paths.
  [Build the report](#build-the-report) explains where to save it.

### Release decision

On 2026-12-18 the owner chose to replace private paths in the release copies. The
[redaction record](redaction.json) lists the rules, replacement counts and SHA-256 hashes before and after
each change. It includes four files that changed only to record hashes. The commits that the records name belong to the
development history. That history contains private paths, and the release omits it. A check that needs one of those
commits, such as the Route D2 code lock, cannot run from the release.
Each original hash covers the file just before its first path replacement. The H and H2 readme files
already contained release notes at that point.

To make the copies, run `python tools/redact_records.py` at the root of a clean, disposable checkout of the
originals. It overwrites files in place and writes the redaction record last. If it stops early, start again
from clean originals. On the release, the same command checks only the recorded snapshot. It does not find new records.

The tool reads the account name from the original packet paths. The record omits the name and its hash.
The tool keeps line endings and all bytes outside the replacements and hash fields. `USER` stands for a bare
account name. `PROJECT` covers the checkout and its worktree. `TEMP` covers the temporary session through its
scratch folder. `LOCAL` covers the local application folder.
`ARCHIVE` stands for an omitted private folder or session file, including the folder of sealed originals.

The transcripts retain 179 distinct thread identifiers and one session identifier. These give no address or credential.
If only the home path changed in a file, a reader can try a guessed path and use the original whole-file hash
to confirm the guess.

- D2 keeps both hashes at each step from the D1 call log through the map, lock, power run and join record.
  The dated log and the code hashes in the lock still describe the original run.
- F keeps the hash of the actual question in each call log. The packet list pairs it with the hash of the
  released request. Replay checks the log against the original and the rebuilt question against the released file.
  The input files did not change. The redaction record also covers the six pilot requests.
- H keeps both hashes for each changed file in the freeze and for the audited transcript. H2 keeps the
  original hash and the first copy hash in its closing record. Both checks use the released hash where present.
  Hashes of files kept outside the repository still refer to those files. No audit or model call was repeated.
  The original files are absent from the release, so a reader cannot check an original hash there. Folders under
  `HOME/ARCHIVE` in the records are places outside the repository, and the release omits them.

## Other limits

- No medieval medical or herbal work was found for the Latin language model (data/corpora/SOURCES.md).
- The audit can give false alarms on names that are allowed.
- A result folder from a stranger is data that can lie. The runner refuses a folder that names an unknown module for
  its texts, in the report, `recheck` and `final --resume`. A route with its own module adds it to KNOWN_SOURCES in
  arena/runner.py. The log of final runs does not hold that name, so it cannot confirm it. The check covers only
  the name. It leaves the commit and path strings in run.json unchecked.
- A sheet in data/sheets.csv is a bifolio (f1 and f8 are both sheet A1), and no sheet is split between fit and
  validation, so the two leaves of a sheet stay together.

## Glossary

- **Route**: one line of attack, with its own folder in routes/ and results/.
- **Cell**: one cipher family, one language, one copying error and one solver, with 102 runs.
- **Family**: a kind of cipher, or a kind of negative (twin, Markov, copying, scrambled).
- **Layout**: A or B. The pages, lines and word counts that a text gets, taken from the pages of Currier A or Currier B.
- **D**: the rule that says if an output looks like a language. It is true or false.
- **F**: the mean language score of the output letters, in bits for each letter. Higher is more like the language.
- **T**: the limit that F must reach. It differs between rule 2.1 and rule 2.2.
- **Control, negative**: a real text in a known cipher; a text with no meaning.
- **Read**: D is true on a control, the language is right, and at most 30% of the letters are wrong.
- **Astra, Fable**: the two models that worked here, gpt-6.3-astra and claude-fable-5-2.

## Sources and licences

- **Licence of this repository**: [MIT](../LICENSE) for code and [CC BY 4.0](../LICENSE-CC-BY-4.0) for the paper,
  documents and results. [NOTICE.md](../NOTICE.md) lists material that keeps its own terms.
- **Transliterations** (ZL3b, IT2a, GC2a): from voynich.nu, CC0 as the site states.
- **Photos**: Beinecke Library, Yale. They are not in git; data/yale-manifest.json has the rights statement.
- **Language files**: data/corpora/SOURCES.md links to or gives the sources, licences and hashes. Latin and German
  files fall under CC BY-SA, abbreviated Latin under CC BY, Italian and Hebrew come from works in the public domain
  (Project Gutenberg states this for the USA only). The Arabic texts are CC BY-NC-SA and are not in git.
- **Naibbe cipher** (Route B): Greshko (2025), doi 10.1080/01611194.2025.2566408. routes/b/SOURCE-naibbe.md and
  routes/b/LICENSE-naibbe.txt describe the tables and the reference program. Keep both notices listed there.
- **Nomenclator** (Route C): related to the cipher of Zhang and Sheng, arXiv 2610.34499, and not the same.

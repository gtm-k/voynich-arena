# Route I · predicting a space between glyphs

These choices and seeds were fixed before any manuscript score. The method is section 3 of amendment 1.
[Earlier work](../../research/spaces.md) gives the published figures known at design time.

## Lines and gaps

- Use only open ZL3b paragraph lines from `routes.g.text.load`. Keep A and B by the page language.
  Omit lines without either language. Use the sheet split. Within each stratum take fit lines in file order,
  then validation lines in file order. Use the raw glyph count of each line as its target. Include every
  glyph in that length, even a question mark. Ignore separators in the length.
- Keep the Route G separator types. An adjacency has a label even if it is ineligible.
  Each reason for exclusion has its own count. The excluded total counts the union once.
  A question mark on both sides counts once for that reason. A question mark one place farther out
  stays in the four-glyph context. The same reserved NUL symbol marks either line edge.
- For composite EVA, apply the listed replacements in order across the entire line, left to right
  without overlap. Remove only the internal marks. Count those gaps separately before counting exclusions
  on surviving marks. No composite includes a question mark.
- In each fit, use integer counts for the numerators and denominators of both smoothed predictions.
  Divide once per probability so equal fractions tie. Pool all eligible validation gaps.
  For AUC give half credit for a tie. For loss use base 2 and the fit rate on those same validation gaps.
  JSON uses null and a reason for a score that is not available.

## Draws

Use one process, Python 3.11.5, NumPy 2.4.6 and its default PCG64 generator.
Each range includes both ends. Draw numbers run from 1 to 20 in order.

| Generator | A seeds | B seeds | Scored forms |
|---|---|---|---|
| Latin | 10001–10020 | 20001–20020 | native |
| Italian | 10101–10120 | 20101–20120 | native |
| Homophonic | 10201–10220 | 20201–20220 | native |
| Random Naibbe tables | 10301–10320 | 20301–20320 | native |
| Free-space | 10401–10420 | 20401–20420 | native |
| Shuffled lengths in raw EVA | 10501–10520 | 20501–20520 | raw |
| Shuffled lengths in composite EVA | 11501–11520 | 21501–21520 | composite |
| Markov | 10601–10620 | 20601–20620 | raw and composite |
| Copying | 10701–10720 | 20701–20720 | raw and composite |
| Scrambled | 10801–10820 | 20801–20820 | raw and composite |

- For each source text draw a uniform zero-based starting word from the full control corpus before
  drawing a key. Visit words forward with at most one pass, wrapping at the end. A new draw can overlap
  an old one. Use Latin for the three ciphers. Use one key across both parts and no copying error.
  Take each complete written word in turn. Keep the nearest nonempty prefix to the target.
  Take the shorter prefix on a tie. A rejected word starts the next line unchanged, even at the split.
- For Naibbe, use Route B's random tables, native glyphs, card weights, deal rules and fallback.
  Supply a fresh deck for new deals on each line. Carry an unused complete encoder word across the line
  before dealing more. For the free-space cipher, sample lengths afresh per line with replacement.
  Drop an unused length. Consume source letters continuously. Finish the unit that fills the chosen sum.
  Give each excess glyph to a uniformly drawn word, with replacement. Cut without regard to unit boundaries.
- Use complete, clean raw fit lines only for learned parameters and the word-length pool.
  Keep the project's order-three Markov counts and copying rules. Use the same nearest-prefix rule for both.
  Reset the chain at a line start and include any carried word in the new context.
  Copy only from earlier generated lines. Generate once, then form composites from that same draw.
- For scrambling, use the project's `stream("route-i", seed, word)` to permute each raw word type,
  including unseen types. There is no learned validation vocabulary. Keep separator marks fixed.
  A question mark moves with the glyphs of its word. Exclude gaps beside it in the resulting text.
- For length shuffles, form the scored glyph sequence before shuffling. Line ends and every surviving
  excluded gap bound the stretches. Treat a word fragment at such a boundary as a length in that stretch.
  Shuffle the lengths separately within each stretch, in line order. Skip stretches with equal lengths.
  If no stretch can change, mark that stratum and form uninformative. Fit every draw anew.
- Use the same 2,000 validation-sheet samples for both predictors and forms within a stratum.
  Use seed 30001 for A and 30002 for B. Index sheets by order of appearance in the validation part.
  Sample as many indices as there are sheets, uniformly with replacement. Keep fit values fixed.
  Count each sheet's losses with its multiplicity. Count each ordered pair of sheets' AUC wins with
  the product of their multiplicities. Use linear interpolation at 2.5% and 97.5% only if all draws
  are defined for that score.
- Compare full precision values. The median averages the middle two. Show reductions as percentages
  with three decimal places and AUC with five. Check numerical agreement of p1 with the paper at its
  displayed precision only. Neither a numerical match nor a difference has a test attached.

## Reproduction and records

Run from the repository root. Keep the existing output. For a repeat use a separate clean copy with the
code and this file, without the generated outputs. Set OpenBLAS, MKL and OpenMP to one thread each.

    python -m pytest -q routes/i
    python -m routes.i checks
    python -m routes.i run

Check 3 takes the opening 1,500 Latin control words in lines of ten. Use 100 lines to fit and 50 to validate.
Reverse the alphabet for the one-to-one renaming. The other checks use the exact strings in section 3.
All four use the production scorer. The run compares the entire saved record with fresh checks before loading
the manuscript. The code digest covers the Route I modules and the imported processing and generator sources
listed in `routes/i/checks.py`. Hash each file's bytes with SHA-256. Hash the sorted sequence of relative
paths in UTF-8 with forward slashes, each followed by a zero byte and that file's binary digest.

- `checks.json` holds the four results and the code digest.
- `draws.jsonl` holds one record per draw and scored form. It gives the seed, source start (null if none),
  actual line lengths by part, gap counts, fit rate and scores. Native scores are reused beside both EVA forms.
- `summary.json` gives input and output hashes, pages, sheets, manuscript counts, lengths, scores, intervals
  and comparison statistics. `findings.md` gives the tables and their limits.
- This worktree cannot create the Git index lock. `log.txt` records the four steps, UTC times and file hashes.

## Changes after the review (2026-12-17)

The text above is as it was before the scoring. The review changed the report and not the measurement:

- The line "Check numerical agreement of p1 with the paper" no longer holds. The contract says that no difference
  to the published figures is read, so the two counts of agreement are gone.
- `findings.md` names the random Naibbe tables and the carried Markov word.
- The hand-made page findings.html is removed. No program built it.
- The code digest covers `arena/lang/model.py` too. So `checks.json` and `summary.json` were made again in a clean
  copy. `draws.jsonl` came out with the same bytes as the first run. The files of the first run are in commit 7f75efb,
  and `log.txt` describes that run.
- The digest covers no tests and no data. `summary.json` has the hashes of the data.
- Seeds allow at most 100 draws for each family. More draws need new ranges.

## Correction by hand (2026-12-17)

`findings.md` said that Rozanova and Temerev counted 162,330 gaps. These are adjacent sign positions, and 28,797 of them
hold a written separator. The sentence was corrected by hand in `findings.md`. `routes/i/report.py` still writes the
old sentence, because the stored code digest covers that file. No number changed.

In the table, the row "Published" now says "162,330 positions in the paper". It said "162,330 in the paper".

So a run in a clean copy still gives the stored bytes of `draws.jsonl`, `summary.json` and `checks.json`. It no longer
gives those of `findings.md`. Two places differ:

- Line 11 of the generated file ("They fitted on 15 quires ...") is lines 11 to 13 of the corrected file.
- Line 32 of the generated file (the row "Published") is line 34 of the corrected file.

| `findings.md` | SHA-256 |
|---|---|
| As generated | 17faa358a3ef9304a9daf83d844b07b0b875ae0ee572fbe5901bc3482fe6c171 |
| Corrected by hand | 41840554ebdcf2447321c41bad32839a99d6384465a5a4cae92eb6ac3b16a54d |

## Review (2026-12-17)

- Astra built the route. A second, fresh Codex session of the same model reviewed commit 7f75efb. Its report says that
  it computed all 520 records, the 16 scores of the manuscript, the 16 intervals and the 144 ranks again. All agreed at
  the displayed precision; the largest difference was 6.67e-16. The same model twice is no independent confirmation.
- The plan asked for a commit of the checks before the scoring. The builder's sandbox could not commit, so the files were
  committed after the run. `log.txt` gives the order with times and hashes, as the builder wrote it. That is no proof.
- All this is about the first run. It does not cover a later run on changed data or code.
- Four Claude reviewers read the code and the text of that commit. They named no wrong number. They did not run the code.
- The orchestrating session ran the two commands again in a clean copy and got the same bytes.
- The review reports are kept with the project's plan, which is not part of this repository.
- The hashes in `log.txt` for `checks.json`, `summary.json`, `findings.md`, `findings.html`, `report.py`, `checks.py`,
  `pyproject.toml` and two test files are those of the first run.

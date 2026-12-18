# How the arena scores a solver

Rule 2.2 is official. The owner chose it on 17 December 2026, after seeing the results under both rules.
The judge also reports rule 2.1, the first rule. Only the threshold changes.
The judge measures detection alongside success on known ciphers and false alarms on texts without meaning.
No cell status establishes a decipherment or eliminates a cipher.

## 1. Data and the closed reserve

A sheet is a bifolio. Join the quire `$Q` and bifolio `$B` from the ZL3b page header to get its identifier.
[The sheet list](../data/sheets.csv) records each page, sheet, section (`$I`), language (`$L`),
names in IT2a and GC2a, photograph references, use and split. It contains no transcription.
An unmatched name stops the build. The recorded exceptions are f116v in both other transcriptions and
fRos in IT2a. A dash marks missing values.

Count words at all locations on each page. Join words across uncertain spaces.
The section and language pair with the most words on the sheet gives its group, called a stratum.
Break ties in alphabetical order. Only the counts needed for this selection may precede the fixed sheet list.

Within each stratum of at least two sheets, sort by SHA-256 of `voynich-arena-v1:` followed by the sheet identifier.
Take a sheet into the reserve if the total reserved would stay at or below 25% of the stratum's words.
Always leave sheets containing f7v, f55v, f39r, f79r or f112v open. Count their words in the total.
Report the shares reached, including strata with no reserve.

The open view contains [open text](../data/open/text) and, locally, open images.
Leave out a whole image if it shows any reserve page. The reserve stays closed to analysis.
The transcriptions are public and a model may know them. A candidate or lead requires a separate
confirmation procedure. Write it, rehearse it on a mock reserve from open sheets and have it reviewed
before any access to the reserve.

## 2. Keys and how they work

A single [attempt](../arena/judge/attempt.py) is a UTF-8 JSON object with `key` and `lines`.
The field `name` is optional. Give `lines` as a list of strings, one per written line.
The reader splits words at whitespace. It rejects a line break inside a line and repeated JSON fields
at any depth. For a bare key, supply a separate UTF-8 file with `--text FILE`.
If the object contains `key`, the reader uses its own `lines` even when a text file is supplied.

A solver must give the same key bytes for the same input, language model, seed and settings.
The [key checker](../arena/judge/keys.py) accepts a JSON object with exactly these fields.
A broken key makes the result invalid. A valid key can fail detection.

- `schema_version` is the integer 2. `language` must match the model and its word list.
- `space_mode` is `free` or `hard`. Free mode removes spaces before finding units. Hard mode treats
  each word separately. A unit cannot cross a line end.
- `units` is a list of at most 450 objects. Each has exactly `glyphs`, `out`, `cost` and `pos`.
  Give at least one glyph, with no whitespace. Each glyph string and position pair must be unique.
  Output is a string of zero to four letters from the frozen alphabet. Cost is a finite number from
  0 to 1,000,000,000, with at most six decimal places after trailing zeros are dropped.
- `pos` can be `any`. Hard mode also allows one `word` unit for a whole word, or one `start` followed
  by one `end` that together cover the whole word. This permits the 414 rows of the Naibbe tables.
  A start or end cannot stand alone or mix with `any` in the same word.
- `codes` is optional. A nonempty list needs hard mode. Give at most 100 objects with exactly
  `word` and `entry`. Each word is nonempty, contains no whitespace and occurs only once.
  The entry is an integer from 0 to 99 that indexes an existing word in the frozen list of the
  100 most frequent words. Ties in that list go in alphabetical order. A code takes priority over all units.

Booleans cannot stand for numbers. The [decoder](../arena/judge/decode.py) compares costs as integer
millionths. Choose the path with the lowest total cost. Break ties by the longest first unit, then its
earliest place in the list. Repeat at the next unit. A fallback step in a sequence of `any` units
consumes one unknown glyph, costs 1,000 and emits `?`. It comes last in a tie.

For example, give `a → x`, `b → z` and `ab → y` cost 1 each. Then `ab` gives `y`.
Raising the cost of `ab` to 2 makes a tie. The longer first unit still wins.
With the first costs, `a b` gives `y` in free mode and `xz` in hard mode.

## 3. Detection rule D

### What the solver and judge see

Use the [same layouts](../arena/core/units.py) for controls, negatives and manuscript texts.
For A and B separately, take open pages with that Currier language. Sort sheets by SHA-256 of
`voynich-text-v1:` followed by the sheet identifier. Keep file order within a sheet.
Include whole pages until the next would put the total above 8,000 written words.
Use every location with words, including labels and circular text.

Remove comments and formatting marks. Treat `<->`, `<~>`, dots and whitespace as word boundaries.
Join across commas. Keep the first alternative in brackets, the contents of braces and each `?`.
Remove apostrophes. Map a rare sign `@NNN;` to the character at U+E000 plus its number.
Lowercase the text and replace `cth ckh cph cfh ch sh` in order with `T K P F C S`.
Each resulting character stands for one glyph.

The judge takes the shortest suffix of whole sheets with at least 25% of the words and at least 1,500 words.
The solver gets only the remaining sheets. The [runner](../arena/judge/disguise.py) changes the glyphs
and hides the input role and original names. It keeps anonymous sheet identifiers (`s1`, `s2`, …)
and page identifiers (`p1`, `p2`, …) in order of first appearance. Lines from the same sheet and page
keep the same identifiers. The same page name on another sheet gets a new identifier.
If no such cut leaves a solving part, the text is too short. The judge applies the key only to its own part.

### Language score F

Freeze a separate alphabet, word list and probability table for each language.
[Language settings](../data/corpora) give the spelling changes. Lowercase, process abbreviation marks
and remove accents. Latin maps j to i, v to u, w to uu, and ae, oe, æ and œ to e.
Hebrew and Arabic use their consonant alphabets without vowel marks.
Drop a word containing letters outside the alphabet. Keep model, calibration and control works separate
by work, file and content hash.

Join the decoded letters without spaces. Let N be their count, including each `?`.
The [letter model](../arena/lang/model.py) uses the preceding four letters at most.
Witten–Bell smoothing combines the observed counts with shorter contexts.
For context h, let k be the number of distinct letters seen after h.
Use `P(x|h) = (count(hx) + k × P(x|shorter h)) / (count(h) + k)`.
For an unseen context use the shorter one. Below the empty context use equal probabilities.
Each `?` contributes log₂(1/10,000) and restarts the context.

**F(L) = Σ log₂ P(letter | preceding context in language L) / N.**
An empty output has no F and fails D. Both rules require at least 1,000 letters for a threshold.

### Rule 2.2, official

Count one use for each unit or code that emits a nonempty string. Omit empty outputs.
Each unknown glyph gives one use of `?`. Pool identical strings across units and codes.
Let c(s) count uses of string s and M be the sum of those counts.

**T = Σ over strings s of c(s) × log₂(c(s) / M) / N.**

This is the log probability per letter of drawing the strings independently at their frequencies
in this output. It uses no language model. Other units can give the same letters a different T.

### Rule 2.1, first rule, replaced

For each language, [calibrate](../arena/lang/build.py) at 1,000, 2,000, 4,000 and 8,000 letters.
At each length draw 200 passages. Choose uniformly among calibration works long enough, then uniformly
among possible starts. Passages may overlap. Choose 20% of positions without replacement.
Replace each letter by a draw from the model works' letter frequencies. It may stay the same.

**T(L,N) = fifth percentile of the 200 values of F(L) at the largest calibration length ≤ N.**
With scores sorted from smallest to largest, use 0.05 × score 10 + 0.95 × score 11.
Round to six decimal places. Use the 8,000-letter value for longer outputs.

### Worked example with both thresholds

Run `python -m arena score examples/sample.json` on [the Latin example](../examples/sample.json).
It gives 1,048 letters from 1,048 single-letter uses. The output has 123 uses of e, 112 of i and
94 of n. For rule 2.2 start the sum with `123 × log₂(123 / 1048) + 112 × log₂(112 / 1048)`.
Including all 21 strings and dividing by 1,048 gives **T = −3.971731**.
Rule 2.1 uses the [1,000-letter Latin value](../data/corpora/latin/frozen.json), **T = −5.609415**.
F is −2.760090. F − T is +1.212 under 2.2 and +2.849 under 2.1, to three decimals.
The other conditions also pass. The single key remains unrated.

### Choosing a language and deciding D

Fix the same ordered list of at least two distinct languages for every input of a cell.
Return one valid key per language. A missing or invalid key for any language invalidates the run.
Drop outputs shorter than 1,000 letters from ranking. For each rule choose the remaining language
with the largest F − T. Call it L*. A tie goes to the first in the list.
The margin is the difference from the second largest F − T. With fewer than two ranked languages
there is no margin. With none, D is false and L*, F − T and the margin are all `none`.

Test only the winner. [D](../arena/judge/rule.py) is true when all four conditions hold.

1. F reaches or exceeds T.
2. Units or codes cover at least 95% of the input glyphs. At most 10% of all glyphs give empty output.
3. Output has 0.2 to 1.5 letters per glyph. With at least one code in the key the upper limit is 3.
4. No unit or code supplies more than 25% of the letters. No string of eight letters fills more
   than 2% of the overlapping eight-letter windows.

Use exact integer comparisons for the shares. Count `?` as one letter throughout. Unknown glyphs
do not count towards coverage. Count individual units and codes separately in condition 4.
For a true key, a lone key or a Route F proposal, use the same tests for its one language.
There is no ranking or margin. Output below 1,000 letters still fails.

A control counts as **read** if D is true, L* is the true language and the Levenshtein edit distance
to the nonempty plaintext is at most 30% of the true plaintext length. Count each insertion, deletion
or substitution as one edit. List any other control with D true as a miss.
On a negative, D true is a false alarm for any language.

### Why the threshold changed

Rule 2.1 accepted keys fitted to text without meaning. The report shows false alarms under both rules.
In [tuning](../results/p2/rule22.md), 2.2 accepted 190, 186, 62 and 2 of 190 true keys at 0%, 5%, 37%
and 56% copying error. The stored replay with the final language files gives 190, 187, 62 and 2.
The cause of the difference is unknown. The [smaller runs](../results/README.md#smaller-tuning-runs)
used another sample. A miss carries little weight at 37% error and none at 56%.
Each cell keeps the status that follows from its own counts.

## 4. Cells and statuses

A [cell](../arena/judge/cell.py) fixes one cipher family, control language, copying-error rate, solver
and settings. Use exactly the fields in the [example](../examples/cell-simple-latin.json).
Start `name` and `route` with a lowercase ASCII letter or digit. Later characters may also be hyphens.
Set `solver` to the module name, `settings` to an object and `uses_model` to a boolean.
Include the control language in `languages`. Use 1 to 24 processes and a positive `time_limit_s`
below one billion seconds for all solver calls on one input. Choose a finite error rate from 0 to 1.
Multiply by the written word count and round to the nearest integer, ties to even.
Select that many words without replacement and insert, delete or change one glyph in each.

A final cell has 20 control texts and 20 negatives of each of four kinds.
Each group has ten of each layout. Add A and B for 102 runs. Also judge each control with its true key.
Draw a plaintext start and errors for each control. The starts can overlap on short works.
All intervals are conditional on the corpus. Normally each control gets a new key.

The two [Route B reference cells](../routes/b/cipher.py) use the published table (`naibbe-known`).
There is one fixed key for all 20 texts in each reference cell, one cell for Latin and one for Italian.
The decoder holds the published letters fixed and searches only the signs. The 20 texts test one cipher.
The two `naibbe-random` cells draw a new table for each control.

Use seeds 1 to 999 for tuning on controls and negatives only. Tuning has no status.
A final run needs committed files and a clean tree outside `results/`. A fresh salt fixes the shuffled
order and the input and solver seeds from 1,000 through 2³² − 1. A pair shares inputs and needs distinct
names. Only the names, solver, settings and model-use declaration may differ.
Wait for completion of both before judging. In a final run, A and B count as missing until the runner
logs `complete` for that run, even if both output files exist. Never give the solver the answers or the result files.

Record input, solving-text and key hashes. Missing files or an unfinished job can leave a run missing.
A timeout or solver error stays missing. Resume can retry a failure outside the solver.
A judging error makes the run invalid. A damaged record or mismatched hash can make it unaudited.
For a model or agent, record at least one call per job. The last attempt of every role must be usable
and pass the [audit](../results/README.md#model-calls). The runner relies on the solver's declaration.

Report valid, invalid, missing and unaudited counts per group. A final control, true-key or negative group
needs 20 valid results. With fewer, withhold its hit count, rate and interval. Otherwise show the count out of 20
with a two-sided 95% Clopper–Pearson interval. Show controls read, true-key decodes accepted and false alarms
separately for each family. For A and B give D, F − T, L* and the margin, or the reason for a missing result.

A complete tuning group can report hits with fewer than 20 results. It needs at least one requested run
and a valid result for every requested run in that group. An empty or incomplete group has no hit count.
Tuning gives no interval.

Apply the [status rules](../arena/judge/status.py) from top to bottom. Stop at the first match.
The limit is at most 1 false alarm in 20 for each negative family.

| Order | Status | When it applies |
|---|---|---|
| 1 | incomplete | A required result is missing, invalid, unaudited or stopped by a limit. |
| 2 | unspecific | A negative family exceeds the false alarm limit. |
| 3 | candidate | D is true on A or B, the solver reads at least 10 of 20 controls and D accepts at least 10 of 20 true-key decodes. |
| 4 | lead | D is true on A or B and one or both control counts fall below the minimum. |
| 5 | rule blind | D accepts fewer than 10 true-key decodes. |
| 6 | solver blind | The solver reads fewer than 10 controls. |
| 7 | not detected | No earlier row applies. Report how many of 20 such ciphers the solver reads. |

For the first two rows the manuscript result carries no weight. An invalid key never counts as a quiet negative.
A lead opens the report with both counts and the shortfall. A lead or candidate needs separate confirmation.
For either blind status, the absence of detection carries no weight. Show both counts.
For rule blind, D accepted fewer than 10 of 20 true-key decodes. This result does not establish the cause
or the solver's capability. A lone key gives D and its parts with the label `unrated` and no cell status.

Report how many cells ran. Even at a true false alarm rate of 10%, the chance of passing one family
is `0.9²⁰ + 20 × 0.1 × 0.9¹⁹`, about 0.39. All cells share the same manuscript texts.
New records use `status_rule` to identify the top-level status. Without it, use 2.1 for that field.
Compare the two results by version. A missing or repeated version fails the check.
When [replaying a report](../arena/judge/records.py), two floating-point values may differ by an
absolute difference of at most `1e-6`. Larger differences fail. Other scalar values must match in value
and type. This tolerance does not apply to file hashes.

## 5. Negative families

- **Twin** shuffles the plaintext letters, keeps word lengths and applies the cell's cipher and error rate.
- **Markov** learns a chain of order three from solving lines. A space is a glyph. Restart at each line.
- **Copying** learns from solving lines. It copies a word from the preceding 20 lines, unchanged or with
  a small edit. It also draws new words from the chain at the estimated rate of words without a nearby source.
- **Scrambled** uses one fixed random reordering of each word type's own glyphs throughout that layout.

[The comparison](../results/p2/negatives.md) puts the last three beside the manuscript on second-order
entropy, word length, links across word edges, the share of word types used once and adjacent repeats.
It has no effect on status. False alarms say nothing about text that none of these families imitates.

## 6. Results outside the cell statuses

### Route G and links across word edges

Measure the link between word edges for each kind of junction. For comparisons of probability models,
sort the open sheets of each stratum by SHA-256 of `voynich-split-v1:` followed by the sheet identifier.
Take the first 30% for validation, rounded to the nearest sheet with halves rounded up.
Fit on the remaining sheets. Sum over hidden segmentations.
Compare normalised models in bits per glyph only on the same stream with the same denominator.
Keep separate tables for uncertain spaces kept and removed.
Use paired 95% bootstrap intervals over sheets for differences. See [the measurements](../results/g/findings.md)
and [the follow-up on word beginnings](../results/g/restart.md).

### Route D and the exploratory label test

[The inventory](../results/d1/findings.md) supplies the cut-outs. Before matching, fix a map from each
cut-out to an object, open page and ZL3b label location. The states are labelled (one certain location),
no label (none beside the object) and unclear. Match unclear objects but leave them out of the test.
Use the hand from the page header's `$H`. Join uncertain spaces with `Line.words(comma="join")`
and concatenate the words of one label. Omit empty labels and labels or page words containing `?`.
Fix and count all omissions before the draws.

Fix the offered pairs before matching. Both sessions must name a match. A non-match is an offered pair
that neither names. Leave pairs named by only one session out of both groups.
Before joining labels, [the record](../results/d2/pre_join.json) fixes the map, offers, both lists,
code, seed and planting method by hash.

- **M1, zodiac figures.** Both need labels. Use 1 minus the edit distance between labels divided by
  the length of the longer label.
- **M2, plant part and whole plant.** Keep part labels with at least four glyphs. Score 1 if a whole
  paragraph word on the plant page matches the label exactly or with one edit. Otherwise score 0.
  Use P locations only. Leave out pages without an eligible word. Ignore the plant's own label.

For each measure subtract the non-match mean from the match mean. For the null comparison, shuffle
labels among tested objects on the same page. Pool single-object pages by section and hand.
Each object moves as one even if it occurs in several pairs. Pages and pairs stay fixed.
Use the stored seed for 9,999 draws. Omit a measure if either group is empty, fewer than 100 distinct
label assignments exist or its draws have no variation. Give the reason and no p-value for a measure
marked **not testable**. If none remain, report **too few pairs**.

Standardise each measure using the mean and standard deviation of its draws.
For each draw take the largest standardised value across the retained measures.
The one-sided corrected p-value for a measure is
`(1 + number of these maxima at least as large as its observed standardised value) / 10,000`.
Report matches, blocks, assignment counts and the null mean. At p ≤ 0.05 the finding needs a repeat
and its size may be inflated. Otherwise report **not found** with the power estimate. The question stays open.

Check power on the fixed pairs with labels from other open sheets, one per object, and paragraph words
from other open pages, one set per target page. This keeps real links out of the simulation.
For M1 choose pairs without shared objects and copy one label to the other.
For M2 insert a copy of the label as a page word and leave the label unchanged.
With probability one half, substitute one random glyph in the copy.
Run 200 simulations at each target share of matches with planted links, 0%, 10%, 25% and 50%.
Give the actual share or **not possible**, the count with corrected p ≤ 0.05 and the count that
could not be tested. The 0% row measures false alarms. Report every row even if power never reaches 80%.
See [the recorded test](../results/d2/findings.md).

### Routes F and H

Count [open proposals](../results/f/findings.md) and [open attempts](../results/h/README.md) separately.
A key that passes D on an extract is **proposal only**. A cell status requires a repeatable procedure
from ciphertext to key and a run on all cell inputs. Never construct controls from a submitted key.

For each Route F set, the [scorer](../routes/f/score.py) checks whether the observer recognised the
manuscript. Calling at least 3 of the 4 extracts Voynich and at most 2 of the 8 other packets Voynich
means the attempt was **not blind** (`blind: false`). The other packets are four controls and four negatives.
If either threshold fails, the scorer records `blind: true` for a complete set of guesses.

If missing guesses could change the decision, the result is `undetermined`. Test both extremes.
First count all missing extracts as Voynich and all missing other packets as something else.
Then reverse those choices. If both cases give the same decision, keep it.

### Route I and written spaces

[Earlier work](../research/spaces.md) was known before this comparison. Feaster reported about 95%
correct decisions with seven rules in 2020. Rozanova and Temerev reported AUC 0.980 and a 71.9%
reduction in cross-entropy using one glyph on each side on held-out quires in 2026.
Their comparison with known texts concerned a different task. This route adds known texts for the
pair predictor. The samples, omissions and splits differ. Use the published figures for context only.

**Lines.** Use open ZL3b paragraph lines of kind P from `routes.g.text.load`.
Use `GLine.language` for A or B and `GLine.split` for fit or validation. The cell split differs.
For example, sheets A1, C2, O2 and E1 are validation sheets here. Check the open sheet names.
Stop unless A has 814 fit and 370 validation lines and B has 1,380 fit and 671 validation lines.
A gap is a position between neighbours in a line. Count and omit uncertain spaces, drawing gaps
and gaps next to `?`. Count the union of the omissions once.

**Predictions.** Fit each text, stratum and form separately. Let m be the share of eligible fit gaps
that are spaces. For a context c, let n(c) count fit gaps and s(c) count spaces there.
Use the pair immediately beside the gap for p₁ and two glyphs on each side for p₂.

- `p₁ = (s(pair) + 5m) / (n(pair) + 5)`. An unseen pair gets m.
- `p₂ = (s(four) + 5p₁) / (n(four) + 5)`. Both line edges use the same special symbol.
  A question mark in the outer context is a glyph of its own.

Use integer counts and divide once per probability. Pool eligible validation gaps for each predictor.
CE(q) is the mean negative base-2 log probability assigned to what occurred, q for a space and
1 − q otherwise. The reduction in log loss is `1 − CE(p) / CE(m)` on the same validation gaps.
Keep negative values. AUC is the chance that a space scores above a non-space, with half credit for ties.
With no fit gaps, no validation gaps or m outside the open interval (0, 1), report **not available**.
AUC also needs both classes.

**Comparison draws.** Use 20 draws per family and stratum. Record the seed, source start and
actual line lengths. Use [the fixed seeds and generator rules](../results/i/README.md).
Draw a uniform starting word from `arena.lang.control_words`. Continue cyclically without reusing
a position within a draw. Draws may overlap. Fill fit then validation in file order.
Target each line's raw glyph count. Take the nearest nonempty prefix of complete words,
preferring the shorter prefix on a tie. Carry unused words forward across the split.
For each cipher use Latin, one key across both parts and zero copying error.

- Known word ends come from Latin and Italian plaintext and a homophonic cipher with spaces kept.
- Random Naibbe tables supply encoder boundaries. Use the Route B deals, with a new deck per line.
- For the free-space cipher of Route A, draw lengths with replacement from clean raw fit words in the
  same stratum. Keep the nearest nonempty prefix of lengths, shorter on a tie. Encode until a complete
  unit reaches or passes the sum. Assign each excess glyph to a uniformly drawn word with replacement.
  Cut at those lengths. Spaces may fall inside units. Line ends must coincide with unit ends.
- For a second baseline, keep the manuscript glyphs and shuffle word lengths in the form being scored.
  Shuffle only within stretches bounded by line ends or surviving omitted gaps. Refit each draw.
  If no order can change anything, mark the stratum and form **uninformative**.
- Show Markov, copying and scrambled texts separately. They learn or retain manuscript spacing.
  Use only raw fit lines free of question marks, uncertain spaces and drawing gaps for learned parameters.
  Scramble each raw word type by a seeded permutation, including unseen types. Keep its separators.

**Forms.** Score the manuscript, its length shuffles, Markov, copying and scrambled texts in raw
and composite EVA. Keep raw gap labels and eligibility beside the glyphs. Apply `COMPOSITES` in order
across the full line, ignoring separators. Count and discard every gap inside a composite.
Keep each surviving gap's original label and eligibility. Use the resulting glyphs for both contexts.
Compare like forms. Score plaintext and ciphers once in their native signs beside both manuscript forms.
Name both forms in each comparison.

**Checks.** Before scoring, compare [the saved checks](../results/i/checks.json), including the
code hash, with fresh results from the production scorer. Missing, failed, incomplete or stale checks
stop the run. The original checks were committed after the run. See [the project record](provenance.md).

1. Use all 16 four-glyph strings over a and b, each 20 times in fit and once in validation.
   Put a space exactly where neighbours differ. Both contexts must remove at least 90% of log loss with AUC 1.
2. Add a copy of each line with the space labels reversed in both parts.
   Require zero reduction and AUC 0.5 within 0.001.
3. Rename letters one to one in Latin plaintext. Both scores must stay within 0.001.
4. Fit on `xa.by` and `zabw` where a dot means a space. Then m = 1/6. Between a and b, p₁ = 11/42
   in both lines and p₂ = 97/252 and 55/252 respectively. Validate on `xab.y`, `za.bw`, `ab` and `uv`.
   Of eight eligible gaps, two hold spaces. Require reduction 0.026790531 and AUC 13/24 for p₁,
   and reduction −0.073132414 and AUC 11/24 for p₂. The absolute tolerance is 0.000001.

**Reporting.** Give both manuscript scores for each stratum, form and context. For each family
give the median, minimum and maximum of its 20 draws. Count values strictly below the manuscript
before rounding. For each score separately, say which score exceeded how many of the 20 draws.
Do this only with all 20 values and the manuscript score defined. Otherwise name the missing
comparison and reason. If none with known word ends qualify, say so.

For each of 2,000 draws, sample as many validation sheets as the stratum contains, uniformly with
replacement. There are six sheets with paragraph text in A and five in B. Use seeds 30001 and 30002.
Pool gaps with multiplicity. Hold m and predictions fixed. Report the seed and number of valid draws.
Use linear interpolation at the 2.5th and 97.5th percentiles for a 95% interval.
If any draw is undefined, give the reason and no interval. The interval covers variation in validation
sheets only. It omits uncertainty in the fit and comparison draws.

The ranks are descriptive. They measure these predictors on different alphabets and sign systems.
They cannot establish the origin or information content of spaces, whether spaces mark words,
or whether the text has meaning.

### Route V and photographs

The [photograph tests](../results/v/findings.md) compare drawing interruptions with transcription marks.
Their [first](../results/v/contract.md) and [revised](../results/v/contract-2.md) procedures govern those
comparisons. They give no cell status. The [later inspections](../results/v/second-look.md) change no score.

## 7. Checks on the judge

The [judge tests](../tests/judge) cover the following cases.

- D fails on constant output, a stock phrase from one unit, 30% empty glyphs, 80% coverage,
  F just below T, empty output and all unknowns. A 450-unit key fitted to the solving part of
  Markov text tests false alarms. Two expected failures document where the first rule accepts such keys.
- Reject a wrong schema version, a negative, infinite or NaN cost, 451 units, duplicate glyph and
  position pairs, a start in free mode, a repeated code word, empty glyphs or whitespace in them.
  Reject five output letters or an output containing a capital, digit or `?` outside the alphabet.
- Check one short and one long language output, then all short. Test a passing true key at 5% copying error.
  Each control family needs at least 1,000 output letters with the true key on 1,500 judged words.
  If a family needs a longer text, report that change.
- Check each status and the priority of adjacent rows. Invalid keys for every negative give **incomplete**.
  With quiet negatives and D true on a manuscript text, 9 controls read gives **lead**.
  So do 15 controls read and only 9 true-key decodes accepted.
- A stored status that differs from the recomputed status must be reported. A failed report check
  leaves the previous page in place.

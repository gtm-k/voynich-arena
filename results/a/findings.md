# Route A: a verbose cipher whose units may run across written spaces

Since 2026-12-17 rule 2.2 is the official rule; this text was written before.

**Under the official rule 2.1 all ten cells are "unspecific", so their manuscript results carry no weight. Under the proposed rule 2.2, on which the owner has not decided, the five cells with free spaces are "not detected", and their five hard partners are "solver blind".** Under 2.2 the free solver read 20 of 20 controls in each free cell; under 2.1 it read 20 of 20 in four and 17 of 20 in abbreviated Latin. No cell is a candidate or a lead.

*The cipher family*: each letter has 1 to 3 units, and each use picks one of them at random with equal chance. A unit is a string of 1 to 3 glyphs, from 20 glyphs, and none is the start of another. Written spaces are put in at random; the word lengths come from the solving part of the manuscript. The solver cannot form a unit of more than 3 glyphs. **"Not detected" covers this family only.** Copying error is the share of written words that get one random glyph edit. Tuning and final controls draw from one plaintext corpus, so their passages can overlap.

*The solvers*: the free solver ignores written spaces. Its *hard partner* is the same search with the same budget, but no unit crosses a space. Both got the same inputs. ("Twin" below is the negative family.)

*Read* means: the rule accepts the text, the true language wins, and the edit distance to the plaintext is at most 30% of its length.

*The runs*: 102 for each cell, all valid; starts 1 to 10 in this route's log; `recheck` found 0 differences in all ten. Each pair ran on its own commit: latin-0 634c370, italian-0 06acbeb, latin-5 a51a3c0, latin-abbr-0 f822ae7, italian-5 9cd949d. The later ones add results only; routes/a and arena/ are identical in all five. Deviation from PLAN: Latin 5% ran before abbreviated Latin 0%, because the brief for this phase gave that order. All five pairs ended. The minutes beside each cell below are console observations, not stored values.

*Commands*: there is no `python -m routes.a`, because the shared runner does the work: `python -m arena final routes/a/cells/latin-0-free.json routes/a/cells/latin-0-hard.json` for a pair, `python -m arena recheck RUN_FOLDER` for a check.

## Status sentences of the runner, in the order of the runs

- **latin-0-free** (copying error 0%, 8.8 minutes, [cell table](20261217T083554Z-latin-0-free-5c8c/status.json))
  - 2.1, official: unspecific. False alarms: twin: 11 of 20; markov: 20 of 20; copying: 20 of 20; scrambled: 19 of 20. The manuscript result carries no weight.
  - 2.2, proposed: not detected; this solver reads 20 of 20 such ciphers. The language model is of unabbreviated Latin. Controls read: 20 of 20. True-key decodes accepted: 20 of 20. *Controls 20/20 (95% interval 0.83 to 1.00) at copying error 0%; each negative family 0/20 (0.00 to 0.17).*
- **italian-0-free** (copying error 0%, 8.7 minutes, [cell table](20261217T085456Z-italian-0-free-0b44/status.json))
  - 2.1, official: unspecific. False alarms: twin: 11 of 20; markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight.
  - 2.2, proposed: not detected; this solver reads 20 of 20 such ciphers. Controls read: 20 of 20. True-key decodes accepted: 20 of 20. *Controls 20/20 (95% interval 0.83 to 1.00) at copying error 0%; each negative family 0/20 (0.00 to 0.17).*
- **latin-5-free** (copying error 5%, 8.0 minutes, [cell table](20261217T091139Z-latin-5-free-426c/status.json))
  - 2.1, official: unspecific. False alarms: twin: 10 of 20; markov: 20 of 20; copying: 20 of 20; scrambled: 19 of 20. The manuscript result carries no weight.
  - 2.2, proposed: not detected; this solver reads 20 of 20 such ciphers. The language model is of unabbreviated Latin. Controls read: 20 of 20. True-key decodes accepted: 20 of 20. *Controls 20/20 (95% interval 0.83 to 1.00) at copying error 5%; each negative family 0/20 (0.00 to 0.17).*
- **latin-abbr-0-free** (copying error 0%, 9.8 minutes, [cell table](20261217T092724Z-latin-abbr-0-free-44db/status.json))
  - 2.1, official: unspecific. False alarms: twin: 20 of 20; markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight.
  - 2.2, proposed: not detected; this solver reads 20 of 20 such ciphers. Controls read: 20 of 20. True-key decodes accepted: 20 of 20. *Controls 20/20 (95% interval 0.83 to 1.00) at copying error 0%; each negative family 0/20 (0.00 to 0.17).*
- **italian-5-free** (copying error 5%, 8.8 minutes, [cell table](20261217T094807Z-italian-5-free-6ec3/status.json))
  - 2.1, official: unspecific. False alarms: twin: 11 of 20; markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight.
  - 2.2, proposed: not detected; this solver reads 20 of 20 such ciphers. Controls read: 20 of 20. True-key decodes accepted: 20 of 20. *Controls 20/20 (95% interval 0.83 to 1.00) at copying error 5%; each negative family 0/20 (0.00 to 0.17).*
- **The five hard partners** (latin-0-hard 9.0 minutes, [cell table](20261217T083554Z-latin-0-hard-5c8c/status.json); italian-0-hard 7.1 minutes, [cell table](20261217T085456Z-italian-0-hard-0b44/status.json); latin-5-hard 7.0 minutes, [cell table](20261217T091139Z-latin-5-hard-426c/status.json); latin-abbr-0-hard 9.9 minutes, [cell table](20261217T092724Z-latin-abbr-0-hard-44db/status.json); italian-5-hard 7.0 minutes, [cell table](20261217T094807Z-italian-5-hard-6ec3/status.json)) all have the same sentences:
  - 2.1, official: unspecific. False alarms: twin: 20 of 20; markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight.
  - 2.2, proposed: solver blind. Fewer than 10 of 20 controls were read. Controls read: 0 of 20. True-key decodes accepted: 20 of 20. The absence of a detection carries no weight.

The cell tables hold the intervals of every negative family under rule 2.1.

## Counts, out of 20

| Cell | Controls read, 2.1 / 2.2 | True key accepted, 2.1 / 2.2 | Edit distance of controls, median (highest) |
|---|---|---|---|
| latin-0-free | 20 / 20 | 20 / 20 | 0.001 (0.004) |
| latin-0-hard | 0 / 0 | 20 / 20 | 0.399 (0.858) |
| italian-0-free | 20 / 20 | 20 / 20 | 0.000 (0.000) |
| italian-0-hard | 0 / 0 | 20 / 20 | 0.394 (0.491) |
| latin-5-free | 20 / 20 | 20 / 20 | 0.046 (0.060) |
| latin-5-hard | 0 / 0 | 20 / 20 | 0.412 (0.499) |
| latin-abbr-0-free | 17 / 20 | 20 / 20 | 0.006 (0.031) |
| latin-abbr-0-hard | 0 / 0 | 20 / 20 | 0.630 (0.988) |
| italian-5-free | 20 / 20 | 20 / 20 | 0.044 (0.054) |
| italian-5-hard | 0 / 0 | 20 / 20 | 0.424 (0.479) |

95% intervals: 20 of 20 is 0.83 to 1.00; 17 of 20 is 0.62 to 0.97; 0 of 20 is 0.00 to 0.17. In abbreviated Latin, rule 2.1 gave three controls to plain Latin. Their texts in the true language were within the permitted edit distance, with 31 edits in 4,281 letters, 48 in 4,336 and 100 in 8,461. At 5% copying error no control came out without an edit.

## Score over the threshold (F - T), free cells

| Cell | Rule | Text A | Text B | Controls | Twin | Markov | Copying | Scrambled |
|---|---|---|---|---|---|---|---|---|
| latin-0-free | 2.1 | 0.73 | 0.65 | 2.66 to 2.92 | -0.23 to 0.42 | 0.57 to 1.04 | 0.04 to 0.64 | -0.01 to 0.32 |
| latin-0-free | 2.2 | -1.49 | -1.47 | 1.12 to 1.38 | -2.82 to -2.61 | -1.56 to -1.08 | -2.09 to -1.53 | -2.39 to -2.01 |
| italian-0-free | 2.1 | 0.60 | 0.68 | 2.94 to 3.13 | -0.27 to 0.41 | 0.60 to 1.05 | 0.25 to 0.60 | 0.00 to 0.42 |
| italian-0-free | 2.2 | -1.53 | -1.45 | 1.17 to 1.37 | -2.84 to -2.59 | -1.59 to -1.01 | -1.92 to -1.54 | -2.33 to -1.98 |
| latin-5-free | 2.1 | 0.65 | 0.64 | 2.30 to 2.57 | -0.29 to 0.34 | 0.62 to 1.09 | 0.04 to 0.61 | -0.01 to 0.36 |
| latin-5-free | 2.2 | -1.52 | -1.34 | 0.72 to 0.96 | -2.87 to -2.61 | -1.57 to -1.02 | -1.97 to -1.59 | -2.28 to -1.93 |
| latin-abbr-0-free | 2.1 | 0.73 | 0.67 | 1.00 to 2.30 | 0.17 to 0.35 | 0.72 to 1.10 | 0.46 to 0.85 | 0.27 to 0.53 |
| latin-abbr-0-free | 2.2 | -0.60 | -0.56 | 0.08 to 1.12 | -1.25 to -1.16 | -0.62 to -0.41 | -0.83 to -0.60 | -1.06 to -0.87 |
| italian-5-free | 2.1 | 0.63 | 0.54 | 2.54 to 2.84 | -0.18 to 0.16 | 0.58 to 0.99 | 0.11 to 0.61 | 0.00 to 0.37 |
| italian-5-free | 2.2 | -1.58 | -1.47 | 0.73 to 0.99 | -2.78 to -2.63 | -1.51 to -1.07 | -2.01 to -1.63 | -2.29 to -2.06 |

Under both rules both manuscript texts lie below all controls, and between the lowest and the highest value of the meaningless texts.

## What it means

- Ciphers of this family with free spaces can be read from the ciphertext alone, within the permitted edit distance, also with 5% copying error.
- For these controls it matters whether units may cross the spaces. The hard partner's 0 of 20 follows from how the controls are made: random spaces cut through units, so no key that keeps to the spaces can hold the true units. It does not show a weak search. On ten Latin controls with the same kind of key but true word spaces, the hard partner read 10 of 10 under both rules, with an edit distance of at most 0.002, rounded. This check ran after the final runs, on tuning seeds 301 to 310, without negatives ([folder](tune-20261217T102328Z-check-hard-spaces-4b8c/status.json)).
- So a search that trusts the written spaces says nothing about ciphers of this family with free spaces.
- Under 2.1, keys fitted to meaningless text pass in 10 to 20 of 20 texts of every negative family. "D true" on both manuscript texts under 2.1 is therefore no sign of language.

## What it does not mean

- It does not show that the manuscript has no meaning, or that it is not a verbose cipher. It also does not show what the spaces of the manuscript are. Not covered: units of more than 3 glyphs (a test in routes/a/tests shows one such cipher, with units of 4, that the solver does not read), units for more than one letter, nulls, units where one is the start of another, a key that changes, other languages, more than 5% error.
- The controls are simpler than the manuscript in a way that can be seen: their solving parts have 19 or 20 different glyphs, and the manuscript's have 55 (text A) and 38 (text B).
- The same two manuscript texts stand in all ten cells, so ten cells are not ten independent looks.
- The 2.2 result rests on a proposal. If the owner does not take 2.2, this route has no result on the manuscript.
- With 20 draws, a solver with a true false-alarm rate of 10% still passes one family with probability 0.39. Ten cells were run.

## The method, more exactly

The refinement step is a weighted, regularised approximation. It is not a normalised hidden Markov model, and its passes are not exact expectation-maximization: the weights of a letter's units do not always add up to 1 (a letter without units keeps only a small share), the noise branch adds to them, and each pass takes away a few uses. The docstrings of solver.py and hidden.py claim more than the code does. They are left as they were, so that the files stay those of the runs. The counts above do not depend on that name, because the judge scores the exported key.

Memory grows with the text length and with the square of the alphabet. At ten times this length, abbreviated Latin would need about 21 GiB for ten processes.

## Tuning

Controls and negatives on tuning seeds only, in three rounds: one first dictionary; the same with less refinement; three first dictionaries. These rounds were not stored, so no counts are given. The frozen setting was then run through the runner, and its folders are stored: the free solver read 10 of 10 for Latin at 0% (tune-20261217T081722Z-latin-0-free-e224) and at 5% (tune-20261217T082130Z-latin-5-free-4cab) under both rules, and 8 of 10 (2.1) and 9 of 10 (2.2) for abbreviated Latin (tune-20261217T082343Z-latin-abbr-0-free-ac53); the hard partner read 0 of 10 for Latin at 0% (tune-20261217T081938Z-latin-0-hard-46d7). Ranges and edit distances: ranges.py, ranges.json.

## Opinion of the other model (Astra), 2026-12-17

Given on commit 645a223, before these repairs.

| Conclusion | Opinion |
|---|---|
| All ten cells are "unspecific" under 2.1 | agree |
| The five free cells are "not detected" under 2.2, with 20 of 20 controls read | agree |
| The five hard partners are "solver blind" under 2.2 | agree |
| The manuscript scores lie below the controls and inside the range of the negatives | agree |
| No candidate and no lead | agree |
| Such ciphers can be read with up to 5% copying error | agree in part: shown for the tested generator, and no 5% control was exact |
| "Spaces decide it" | agree in part: it holds for these controls, says nothing about the spaces of the manuscript, and the check on true word spaces had no record. Reworded; the check is now stored |
| The three abbreviated Latin misses "had the right letters" | disagree: all three had edits. Corrected |

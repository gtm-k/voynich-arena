# Route B: random Naibbe-type tables

Since 2026-12-17 rule 2.2 is the official rule; this text was written before.

**Interim.** The opinion of the other model (Astra) stands at the end. It was given on commit 6989a26, before the last
corrections of this text.

The cipher of Greshko (2025, doi 10.1080/01611194.2025.2566408) writes one or two letters as one word that looks like
the manuscript's words. It has 414 strings in 18 groups of 23. We kept his strings and groups and drew the letters of
each group at random. The search then has to find the letters.

**Result.** With the string list given, the search reads 20 of 20 such ciphers in Latin and 20 of 20 in Italian.
Nothing was detected on the two manuscript texts, in any of four cells. That could not be otherwise. The stored keys use
at most 64% (text A) and 72% (text B) of the glyphs of the judged part, and the rule needs 95%. On the whole texts the
list fits at most 64% and 74% of the glyphs. limits.json holds these limits for each run, to stand beside each status.

## Cells

All four cells have the same sentence under rule 2.1 (official) and rule 2.2 (proposed, not decided by the owner). For
the two Latin cells the runner adds: "The language model is of unabbreviated Latin."

| Cell, in the order run | Status sentence of the runner | True key accepted | False alarms, each of 4 families | Edit distance on controls | Time |
|---|---|---|---|---|---|
| Published table, Latin (reference, no search for letters) | not detected; this solver reads 20 of 20 such ciphers | 20 of 20 | 0 of 20 | 0 to 0.1% | 3 min |
| Published table, Italian (reference, no search for letters) | not detected; this solver reads 20 of 20 such ciphers | 20 of 20 | 0 of 20 | 0 to 0.2% | 4 min |
| Random tables, Latin | not detected; this solver reads 20 of 20 such ciphers | 20 of 20 | 0 of 20 | 0 to 1.3% | 11 min |
| Random tables, Italian | not detected; this solver reads 20 of 20 such ciphers | 20 of 20 | 0 of 20 | 0.1 to 2.9% | 8 min |

In the two reference cells the decoder holds the published letters and searches only the signs. Their 20 controls share
one key: they are 20 texts, not 20 ciphers. The sentence "this solver reads" is the runner's and fits these cells badly.

The 95% interval is 0.83 to 1.00 for 20 of 20, and 0.00 to 0.17 for 0 of 20. All 408 runs are valid. Every cell
searched Latin and Italian, without copying errors. These are final runs 1 to 4 of this route, after one design round.
With 20 draws, a solver with a true false-alarm rate of 10% still passes one family with probability 0.39; 4 cells were
run. We expected "unspecific" under 2.1, and it did not occur.

D is false on both manuscript texts, in every cell and under both rules. In the table: best language, F - T, and the
margin over the other language. The two published-table cells give the same numbers, because decoder and texts are the
same.

| Cell | Rule | Text A | Text B |
|---|---|---|---|
| Published table, both cells (reference) | 2.1 | Italian, -5.181, +0.098 | Italian, -4.809, +0.103 |
| | 2.2 | Latin, -8.151, +0.152 | Latin, -7.631, +0.102 |
| Random tables, Latin | 2.1 | Italian, -4.497, +0.060 | Italian, -4.796, +0.042 |
| | 2.2 | Latin, -7.577, +0.184 | Latin, -7.506, +0.301 |
| Random tables, Italian | 2.1 | Italian, -4.373, +0.190 | Latin, -4.820, +0.028 |
| | 2.2 | Latin, -7.590, +0.070 | Latin, -7.482, +0.444 |

The best language here is only the less bad of two failures. It says nothing about the language of the manuscript.

## What the solver is given

- **Given, strings:** the published list of 414 rows, the group of each, and so the set of all legal words and the cut
  of each one.
- **Given, rules:** in each group no letter has two strings; the two whole-word rows "dar" share one letter;
  "dar" as a prefix and "dar" as a suffix are drawn apart from them and from each other; in Italian, with 21 letters for
  23 strings, each of the three can be without a letter; 17 of 36
  words have one letter; the card weights of the sub-tables.
- **Given, text:** all written spaces are kept, and there are no copying errors. The letter models of two languages are
  there, and one of them is the language of the controls.
- This is a large gift. It leaves 18 lists of 23 letters to sort.
- The generator of the controls and the solver use the same constants from the same file (tables.py). We did not compare
  the output of our generator with the output of the published program.
- **Not given:** the letters, the row order of the published file (it shows the letters), and which sign of the text is
  which glyph of the list. The arena hides the signs, so the solver finds them first from the shape of the words.
- So this is no test of a solver that has to find the strings too. We have none.

## Check of the prototype's claim

The other model reported 99.7% of the letters on five English texts. We made 40 new trials from seeds 501 to 510
(claim.json), with the signs hidden. Each trial has one passage and one set of tables, used in all three rows. The
solver's key goes through the arena's decoder. The number is the edit distance on the judged part; the limit for a read
control is 30%.

| 20 trials in each field | Latin: middle (range) | Italian: middle (range) |
|---|---|---|
| Real plaintext | 0.3% (0.1 to 0.7) | 0.7% (0 to 2.3) |
| The same letters in random order | 79% (76 to 81) | 100% (96 to 106) |
| Real plaintext, model of the other language | 8.0% (3.5 to 62) | 14% (6 to 32) |

This supports recovery under the 30% limit in Latin and Italian, with the string list given: all 40 real texts are under
the limit and no shuffled one is. It does not reproduce the reported English figure. Passage and tables are the same,
and a shuffled text holds the same letters (the counts are equal in all 40 trials, and the test allows 2%), so the result comes from the order of the letters. The step that finds the
signs got 2 rare signs wrong in 2 of the 40 real texts. With the wrong language model 37 of 40 texts are still under 30%; in all 80 controls of the four cells the right
language won. The 1,370 published trials without a recovery are cited from the other model's notes. We did not check
what those solvers were given, so the two numbers may not describe the same task.

An earlier version of this table (commit d47f34b) did not use the arena's decoder and had other passages in each row. Its
numbers were too low, most of all for the wrong language (2.3% where this table has 8.0%).

## How much of the manuscript the list covers

No letter or language model takes part in this count (coverage.json). It was made after the final runs, with the true
glyph names.

| Text | Words that fit the list | Glyphs in those words | Glyphs in words that the encoder may write |
|---|---|---|---|
| Manuscript A, judged part | 71.0% | **63.4%** | 60.3% |
| Manuscript B, judged part | 77.8% | **71.8%** | 70.1% |
| Manuscript A, whole text | 71.1% | 63.7% | 61.1% |
| Glyph chain fitted on A, whole (3 texts) | 71 to 73% | 63 to 65% | 60 to 62% |
| Manuscript B, whole text | 79.1% | 74.1% | 72.6% |
| Glyph chain fitted on B, whole (3 texts) | 81% | 75 to 76% | 74% |

Rule D looks at the judged part and asks for 95%. The third column counts all words that the judge can cut with the list.
The last one leaves out words that the encoder refuses, because a pair has a second reading.

The list was built to look like the manuscript's words, so a good fit is no evidence for the cipher. A meaningless
glyph chain fits it equally well. Another 18% (A) and 15% (B) of the words would fit if one space were missing, but
the chain gives 13 to 17% too.

## What this means, and what it does not

- On texts in this cipher, with this exact string list and no copying errors, the search read 20 of 20 in each language
  (95% interval 0.83 to 1.00 each).
- The result on the manuscript follows from the list alone: a key can use the 414 rows only (the stored
  manuscript keys have 413 units in Latin and 377 in Italian), and they leave more
  than a quarter of the judged glyphs unused, whatever the letters are. It does not speak about a cipher of this kind
  with other strings.
- Copying errors matter, and no final cell had any. Tuning runs made after the final cells, with 6 Latin controls each:
  2.1 accepted the true key on 6 of 6 texts at 5% error, and on 0 of 6 at 20% and at 37%. 2.2 accepted 0 of 6 at each
  of the three rates.
- The quiet negatives are weaker than they look. Chain, copying and scrambled texts fail because the list does not
  cover them. Only the shuffled-letter twins test the letter search.
- It does not show that the manuscript has no meaning, and nothing here is a statement about its language.

## Source, differences, and the code of the final runs

routes/b/SOURCE-naibbe.md and LICENSE-naibbe.txt describe the string file. The published program is kept beside it as a
text to read; it was never run. Our cipher is written new from its method.
Differences from it: spaces are never deleted; a pair without a clear word becomes two one-letter words; the two
whole-word rows "dar" have the same letter, or both have none; Latin k takes the row of v, because our Latin has k and no v.

The four final runs used commit 08c357c (08c357c374bfa19fcdda8ff7a5effe47f4ab8f43). Since then arena/, the solver, the sign
step, the letter search, the decoder, the key export, the sources and the four final cell files have not changed. Two
files that they use did: cipher.py in its docstring only, and tables.py in one check (23 strings in each group). The
grammar that tables.py gives is the same, and one control of each final cell, solved again, gives the stored output
hash. Changed beside them: check.py and coverage.py. New: limits.py, the source record and reference, tests, and the
cell files of the error-rate tuning.
`git diff --stat 08c357c -- . ":(exclude)results"` shows the files. `python -m arena recheck` on the four run folders, with
the present code, gives 0 differences from the stored status for each.

## Opinion of the other model (Astra), 2026-12-17

- **Agrees** with the four official results, with the coverage ceiling (the stored keys make a detection impossible) and
  with the text on copying errors. Agrees that neither the language of the manuscript nor the absence of meaning is
  shown.
- **Agrees in part** on the prototype: recovery is supported under the stated conditions, and the reported English
  figure is not reproduced.
- **Disagreed** with the description of "dar" as always having one letter in two groups. Corrected above.

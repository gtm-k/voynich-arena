# After a drawing inside a line, words often start with y and a tall sign

**The pattern came back on the new sheets.** On 14 of the new open sheets, those with such marks, 29 of 223 words after a drawing mark (13.0%) start with y and then k, t, p or f. At the other spaces of the same lines it is 48 of 1,190 (4.0%). The one-sided p value is 0.0000006 under free exchange of words inside lines, and 0.005 when whole sheets are flipped. The excess inside lines is 9.3 points [3.9, 15.4].

Phase 3 counted y after marks. This test also asks whether a tall sign follows the y. The count met the rule that was fixed before it. That is no status of SPEC, and it says nothing about a cause or about meaning.

The prediction (restart-prediction.md) and the code were committed first, in 12474cb. By the author's account the first count was made once, directly after that; git shows the order of the commits and not the number of runs. It was repeated for the repairs after review, with the same primary numbers. **The pattern itself was known before us** (see "Earlier work", corrected on 2026-12-17). Brackets: 95% bootstrap intervals over sheets. All numbers: restart.json. (Two limits in the first version were rounded twice and are corrected: 3.9, not 4.0, here, and the row of GC2a.)

## A sharper form, seen only after the count

**Words that start with a tall sign, with or without a y in front, are about as common after marks (13.0%) as at spaces (11.2%) on the new sheets.** The bare ones fall to 0 of 223. So after a drawing, y seems to stand in front where a bare tall sign would be. We made this observation after the result was known, so it has no p value. MarcoP and quimqu had reported it before us (see "Earlier work"). On the old sheets the two shares are less alike (13.1% and 8.5%).

| Start of the word | New: after marks | New: other spaces | Old: after marks | Old: other spaces |
|---|---|---|---|---|
| y and a tall sign | 29 of 223 (13.0%) | 48 of 1,190 (4.0%) | 49 of 389 (12.6%) | 34 of 1,738 (2.0%) |
| Bare tall sign | 0 of 223 (0.0%) | 85 of 1,190 (7.1%) | 2 of 389 (0.5%) | 113 of 1,739 (6.5%) |
| Both together | 29 of 223 (13.0%) | 133 of 1,190 (11.2%) | 51 of 389 (13.1%) | 147 of 1,738 (8.5%) |
| o and a tall sign | 41 of 223 (18.4%) | 132 of 1,190 (11.1%) | 61 of 389 (15.7%) | 194 of 1,738 (11.2%) |

Words with o and a tall sign are also more common after marks, so y does not simply replace every other start.

## How firm it is

- **Sheets.** Without the strongest sheet (F1, 10 of 31) the exchange p is 0.0002. Four of the 14 sheets have no hit (C1, D3, M5, N1).
- **Made texts on the same lines.** Markov and copying texts gave a false alarm in 8 and 4 of 200. Half of the first effect, planted, was found in 190 and 191 of 200. In the check before the prediction, Markov texts gave false alarms in 14 and 12 of 200 (7% and 6%) at the level of 5%, so the test may be slightly too easy on such texts. The stricter levels 0.01 and 0.02 are now stored too.
- **Place in the line.** Marks stand mostly in the middle: 175 of 223 have three to six words before them, against 544 of 1,191 ordinary spaces. (That is one more than the 1,190 above: after one space, on f75v line 16, the start of the word cannot be read: "qokain.?" in data/open/text/ZL3b-n.txt, row 2099. It has a place in the line, but it is not in the count of starts.) Compared only with spaces that have as many words before and after them, on all paragraph lines of the same sheet, the excess is 8.1 points [2.4, 14.4] (29 of 221 marks; six or more words before are one class, and so are five or more after). One space earlier the share is 6 of 199, and one later 6 of 178, both 3%. A habit of one part of the line therefore does not explain the excess well. A finer habit of place stays possible.
- **New pages, not a new kind of mark.** On the lines of the first attempt, 253 of its 257 places are also ZL marks, with all 36 hits. ZL has 10 more marks there. On 126 marks of the old sheets that the first attempt did not annotate, it is 11 (8.7%) against 9 of 583 (1.5%).

## Earlier work

**The pattern was known.** This section was corrected on 2026-12-17. The first version said that we did not find the pattern in the works that we checked. A wider search then found two earlier reports on the forum voynich.ninja.

- **MarcoP 2019** ([thread 2945, page 2](https://www.voynich.ninja/thread-2945-page-2.html), 28 September 2019) wrote that "yt- and yk- are very frequent after an image break". He also noted "the almost total absence of gallows immediately after" one. Gallows are the tall signs. His first post (25 September) says the same of bare gallows, and that y- and o- are more frequent there. The posts show graphs. We found no table of counts and no test in the parts that we could read.
- **quimqu 2026** ([thread 6265](https://www.voynich.ninja/thread-6265.html), 3 November 2026) wrote that after a drawing gap "a gallows word carries y or o almost always (95-100%)". The figure also covers labels and radial lines. On 4 November (page 3) it is 94-99% for y, o or qo. We found no counts or intervals beside these figures. quimqu also says that the tests of the rule for ordinary spaces were written down before they were run.

**What our work adds:**

- a rule for this pattern that was fixed before the count on other sheets;
- counts with intervals, after marks and at the other spaces of the same lines;
- the picture check of the y.

We did not find these three for this pattern in what we could read. The forum hides the posts of other members from guests, and we did not search the mailing list. The new sheets are new to our count only. They are pages of the same book that the earlier authors studied.

That drawings change the words beside them was also shown before us:

- **Steckley and Steckley 2024** ([arXiv 2404.13069](https://arxiv.org/abs/2404.13069), HistoCrypt 2024) used the drawing marks of ZL3a on herbal pages of Scribe 1. Some words prefer or avoid the place right before or right after a drawing. Words right before a drawing are shorter, and their test supports this.
- **Their result on length after a drawing** (corrected on 2026-12-17): their conclusion says that words right after a drawing "tend to be longer". Their own test does not support it. At their level of 0.01, the lengths there do not differ from mid-line (section 6, figure 5). In our count the words after a mark have 4.6 signs on average, against 4.3. We did not test this difference.
- The table of Steckley and Steckley of words that prefer the place after a drawing lists three: sol, dchol and oteey ([table SOM.4](https://github.com/quantumlynxresearch/Z01-SOM_Histocrypt_24/blob/HEAD/Catalog_of_Token_Propensities.md), read on 2026-12-17). None starts with y and a tall sign; oteey starts with o and a tall sign, which is also more common after marks here. So our pattern is not a short form of their table. But the table tests one whole word at a time, and only words that also occur in mid-line. A start that many rare words share could not show there.
- **Kummervold 2026** ([arXiv 2612.17262](https://arxiv.org/abs/2612.17262), preprint of 10 December 2026, version 1.2) reports two effects at drawing gaps. Words of up to three characters are about twice as common after a gap (35.9% against 17.3%), and the habit of qo- after a final y weakens there (9.6% against 32.7%). We found no count of y and a tall sign after gaps in its text. Its first effect and our slightly longer mean length are not the same measure, and we did not compare them.

Both works use transcribers' marks or outlines in the same book. They support an effect of the place. They do not count y and a tall sign.

## Where it holds (secondary: no verdict, p values not corrected)

| New sheets | After marks | Other spaces | Excess, points |
|---|---|---|---|
| Currier A | 7 of 91 (7.7%) | 16 of 404 (4.0%) | 4.0 [-3.0, 11.1] |
| Currier B | 18 of 122 (14.8%) | 29 of 731 (4.0%) | 10.9 [4.5, 19.4] |
| No Currier language | 4 of 10 | 3 of 55 | too few |
| Herbal pages | 26 of 170 (15.3%) | 46 of 864 (5.3%) | 10.7 [3.5, 17.3] |
| Biological pages (2 sheets) | 2 of 45 (4.4%) | 0 of 281 | 4.7 |
| IT2a, its own marks | 32 of 229 (14.0%) | 51 of 1,266 (4.0%) | 9.8 [3.3, 16.4] |
| GC2a, read at the marks of ZL | 21 of 153 (13.7%) | 36 of 781 (4.6%) | 9.8 [2.6, 16.0] |
**Currier A alone is not settled on the new sheets**, although most hits of the first attempt came from A. The marks of IT2a nearly copy those of ZL, and GC2a has none, so these rows test the reading of the words and not the marks. GC2a could not be read at 70 of the 223 marks (9 of the 29 hits), because its line has another number of words. IT2a does not hold the new pages fRos and f116v, and GC2a does not hold f116v.

| Start of the word, new sheets | After marks | Other spaces | Excess, points |
|---|---|---|---|
| Bare k, t, p, f | 0 of 223 | 85 of 1,190 (7.1%) | -7.3 [-9.5, -5.3] |
| o and a tall sign | 41 of 223 (18.4%) | 132 of 1,190 (11.1%) | 8.3 [3.0, 14.8] |
| y and no tall sign | 8 of 223 (3.6%) | 10 of 1,190 (0.8%) | 2.9 [-0.1, 6.1] |
| d on both sides | 3 of 222 | 0 of 1,184 | 1.4 [0.0, 2.8] |

Bare tall signs are missing after marks, as predicted (exchange p 0.0000003 for "fewer"; the first version of this study gave the p value of the wrong direction). The d pairs lean the predicted way, but three cases are too few to say more. They get no p value, because a pair is no property of one word. Benched forms add one hit.

**Line starts are similar only in part.** Inside a paragraph, 126 of 1,643 lines (7.7%) start with y and a tall sign, against 3.0% at spaces. But there bare tall signs are more common too (9.1% against 4.6%), and o with a tall sign is rarer (6.3% against 15.8%). First lines of paragraphs start with a bare tall sign in 84% of cases. So a word after a drawing is not simply a word at a line start.

## Other reasons to consider

- **A word cut in two by the drawing: no support.** Both parts joined without the y make a known word in 1 of 29 cases. With the y it is 0 of 29.
- **The last sign of the word before:** in an exploratory check the excess stays when the last sign is held equal (next section).
- **The y belongs to the word before: not tested here.** The first attempt found little support for it.
- **Transcriber habit: partly open.** A transcriber always writes a break at a drawing, but decides about ordinary spaces. GC2a reads the same starts, so the reading of y is not a habit of ZL alone. Nobody marked the drawings without seeing the text.
- **A drawing read as y: no support** (picture test below).
- **Spacing: open.** We did not measure widths. A scribe who starts again beside a plant may choose or shape a word to fit.
- **Word length: not enough to explain it.** Words after marks are a little longer (4.6 signs against 4.3). The excess is there for words of 5 signs or more (18.5% against 6.5%) and points the same way for shorter ones (6.3% against 2.1%).

## Does the last sign of the word before explain it? (added 2026-12-17, exploratory)

**In this exploratory check the excess stays when the last sign is held equal.** On the new sheets it is 9.1 points [3.5, 15.3] between places with the same last sign before them. The same marks give 9.2 points without this control.

**Opinion of the other model (Astra), given on 80aa423: Astra agrees.** Its words: "On the new sheets, the excess remains 9.1 percentage points [3.5, 15.3] after matching the preceding sign, compared with 9.2 points on the same marks without that control. The change of −0.14 points [−1.31, 0.74] supports the plan's word 'stays'. The check is exploratory, and the small number of clash cases leaves the role of spacing and other writing habits open." The opinion further below is about the main result.

quimqu reports that a word with a tall sign often carries y after n, r, d, s or m. This is quimqu's proposed class, here called "clash". The post says that these signs cannot stand before a tall sign inside a word. A later post (page 2) calls rk and dk rare and says that n and m have too few cases to judge. In the open paragraph text of ZL3b, as we read it, there are 82 exceptions, such as dkol and ypchedpy. Four of them stand on lines with marks. The plan repeats the stronger claim. The classes and the count stay as planned.

Our main test does not control for this. The plan and code were committed before this count (restart-left-sign-plan.md, 1a1c249). The main result was known and the pages are the same, so this gives no verdict.

| Same sheet and same last sign | Marks compared | Excess without the control | Excess with the control | Change |
|---|---|---|---|---|
| New sheets | 204 of 222 | 9.2 [3.7, 15.5] | 9.1 [3.5, 15.3] | -0.14 [-1.31, 0.74] |
| Old sheets | 360 of 388 | 10.6 [7.2, 14.6] | 10.7 [7.7, 14.4] | 0.11 [-0.56, 0.79] |
| Together | 564 of 610 | 10.1 [7.1, 13.5] | 10.1 [7.2, 13.3] | 0.02 [-0.52, 0.55] |

- **Same class only** (clash or no clash): 9.3 [4.1, 15.5] on the new sheets, 10.6 [7.0, 15.0] on the old and 10.1 [7.1, 13.5] together. Every mark has a partner. The change is 0.14 in each set: [-0.06, 0.45] on the new sheets, [0.01, 0.31] on the old and [0.02, 0.28] together. By the words of the plan the excess "stays" on the new sheets and "grows" in the other two. A change of 0.14 points is very small.
- **Same line and same last sign:** 13.0 [6.0, 21.5], 11.9 [7.2, 17.2] and 12.3 [8.3, 17.0]. Only 144 of 222, 244 of 388 and 388 of 610 marks have a partner there. The changes are 1.23 [-0.06, 3.53], 1.75 [0.71, 2.98] and 1.57 [0.72, 2.65], upward.
- **None of the nine comparisons meets the plan's definition of "shrinks".** The estimate of the first one is slightly negative (-0.14).
- **The last signs alone** would give few hits. Here all sheets of a set are pooled, and the spaces are weighted to the last signs at the marks. The spaces then have 4.94% on the new sheets and 1.85% on the old. The marks have 29 of 219 (13.24%) and 49 of 387 (12.66%). Three new marks and one old mark are left out, all without a hit. No space of their set has the same last sign.
- **Exploratory exchange p** within the same sheet and last sign, new sheets: 0.000006. It is no new test.

**quimqu's rule shows at the ordinary spaces of these lines. After a drawing the y also stands where nothing clashes.** The share of y among words that start with a tall sign, with or without y:

| Word before ends in | New: after marks | New: at spaces | Old: after marks | Old: at spaces |
|---|---|---|---|---|
| n, r, d, s, m (clash) | 3 of 3 | 25 of 32 (78%) | 20 of 20 | 19 of 26 (73%) |
| Any other sign | 26 of 26 (100%) | 23 of 101 (23%) | 29 of 31 (94%) | 15 of 121 (12%) |

quimqu gives 69% and 23% for ordinary spaces, but does not state the base. So the figures may not be comparable.

On the new sheets 22 of the 29 hits follow a word that ends in y. Of all 222 marks, 122 do. So the control rests mostly on that sign. Four more hits follow other signs outside the clash class, and three follow a clash.

On both sets together, the gap in the share of y is 79 points [70, 88] after signs outside the class. After a clash it is 24 points [14, 35].

**The clash cases are few.** After marks, 23 words with a clash start with a tall sign, with or without y. Only three of them are on the new sheets, one each on B3, F1 and I1. So the new sheets say little about clashes. Their gap there is 22 points [9, 33]. This interval rests on 1,939 of the 2,000 draws. The other 61 draws held none of the three sheets, so they gave no share.

**Places that could not be compared.** In the first table 18 new marks (2 hits) and 28 old marks (3 hits) drop out. Their sheets have no space with the same last sign. Most often that sign is d (10 marks) or s (9). The comparison by class covers all of these marks. Three more marks have an unreadable last sign and no hit, one new and two old. The old sheets start from 390 marks here, against 389 in the main count. The extra one is on f7r, line 5, which has a mark and no ordinary space. The main test compares inside lines and leaves it out.

**Limits of the program.** The stored numbers come from commit 1a1c249. A run in a separate copy at that commit gives the same bytes. A run elsewhere replaces the file and writes another commit into it. The check with Git looks for a commit of the plan and for open changes. It does not see a plan that was deleted later, and it does not count runs.

**Two repairs after the review.** The program chose between "goes away" and "not settled" from rounded numbers. It also stopped with an error when no mark had a partner. Both are repaired and tested. The repaired code gives the same value for every stored number and word.

**What stays open.** quimqu also writes that y and o appear without a clash when the space is wide. The break at a drawing may be such a case. We did not measure widths. All numbers: restart-left-sign.json.

## Picture test: is the y really in the ink?

**Yes: for both graders the verdict is "the ink supports y".** Astra and Fable each saw 87 cut-outs of one size, mixed, with numbers for names and without the research question, the words or the groups. The rule was fixed and committed before any grade (picture-rule.md, 94ebdc9) and did not change. It asks for at least 80% whole signs with the shape of y after marks, and at most 15 points fewer than in ordinary y words.

| Astra | Yes: whole sign with the shape of y | Whole, other shape | Stroke | Nothing | Unclear |
|---|---|---|---|---|---|
| y and a tall sign after a mark | 27 of 29 (93%) | 0 | 0 | 0 | 2 |
| y and a tall sign at a space | 25 of 29 (86%) | 1 | 0 | 1 | 2 |
| Bare tall sign at a space | 1 of 28 (4%) | 0 | 2 | 23 | 2 |

| Fable | Yes: whole sign with the shape of y | Whole, other shape | Stroke | Nothing | Unclear |
|---|---|---|---|---|---|
| y and a tall sign after a mark | 29 of 29 (100%) | 0 | 0 | 0 | 0 |
| y and a tall sign at a space | 28 of 29 (97%) | 0 | 0 | 1 | 0 |
| Bare tall sign at a space | 3 of 28 (11%) | 0 | 0 | 24 | 1 |

The grades weigh against the explanation that a leaf, a stem or a lead-in stroke was read as y. Both graders could share an error. No grader called the sign after a drawing a stroke. Yes or no is the same for both graders on 79 of the 86 cut-outs. The two words after marks that only Astra found unclear (f41r line 4, f65v line 6) stand in faint ink. Where a grader saw a y before a bare tall sign (three places), it is the last sign of the word before.

- The sample was all 29 words after marks and 29 of each other group from the same 17 pages (c7cc533).
- Astra also found the places on the photos, in four separate calls that had the words. So that step was not blind. The author checked each place by the words around it: 86 are right, and one bare word is on the next word and left out.
- A drawing shows at the edge of some cut-outs and may give the group away.
- Both graders are models, and one of them belongs to the same model family as the author. No person who reads this script has graded the cut-outs.
- Fable ran outside this program. The coordinator checked that it opened only the nine pictures. So calls.jsonl holds the five calls of Astra only.

## Opinion of the other model (Astra), 2026-12-17

**Astra agrees in part.** It counted all primary numbers again in its own way and got the same ones. It agrees that the pattern comes back on other sheets and that this shows neither a cause nor a meaning. Its leading explanation is a habit of the writer when writing starts again after a drawing. Spacing or transcription stays open for it too.

It made two more checks after it knew the result, so they are exploratory. We recomputed both and got the same numbers:

- Of 168 marks with a readable word and an ordinary space on both sides, 4 have a hit one space earlier, 25 at the mark and 5 one space later.
- Among words of the same length in the same line, it is 16 of 137 after marks against 9 of 238 at spaces (one-sided p 0.0094).

Astra also brought the pattern into this project. So this is not an outside opinion.

## Limits and corrections

- The new sheets are other pages of the same book, read by the same transcribers.
- The test deals words freely inside a line. Habits of place are only checked beside it, as above.
- **Corrections of 2026-12-17 after a wider search of the literature:** the pattern was known (MarcoP 2019, quimqu 2026), and the sentence on word length after Steckley and Steckley is changed. No number of ours changed.
- **Corrections of 2026-12-17 after the review of the check of the last sign:** the claim that n, r, d, s and m never stand before a tall sign inside a word was wrong. The first version also said that the last sign "does not explain the excess". That was too strong for an exploratory check.
- **Correction to "before any text of the new sheets was read" in the prediction.** No count of a feature on a new sheet was used. But the program parses the whole open file before it leaves out the new sheets, and the layouts of the made texts include nine new sheets (their words come from old sheets only).
- **Correction to line 55 of the prediction.** ZL and IT2a have as many marks on 1,209 of 1,249 old lines, not 1,207. On 916 of these neither has a mark, so the agreement says less than it seems to.
- One made text has about 8,000 words for each Currier language. The generator cannot fill a layout ten times as large as this one.
- The marks of the first attempt are now kept in restart-first-marks.tsv, and the run checks their SHA-256.

**Next step:** the question is now why. Marks set on the photos by someone who does not see the text, with measured gap widths, position in the line and room left on the line, would test a writing habit against spacing.

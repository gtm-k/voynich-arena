# Prediction: how words start after a drawing inside a line

Written and committed on 2026-12-17 before any text of the new sheets was read for this question. The code (routes/g/restart.py, restart_made.py, restart_run.py) is in the same commit. The run refuses to start if this file or the code is not committed.

## What was found before

One model marked by eye 257 places where a plant interrupts a line. The next word starts with y and then k, t, p or f at 36 of them (14.0%), against 27 of 1,161 other spaces of the same lines (2.3%). The feature was chosen after looking, and the marking was not blind.

## What we already knew when we wrote this

- **The marks are almost the same marks.** On the lines of that attempt, 253 of its 257 places are also drawing marks in ZL, with all 36 hits. So this test brings new pages and a mark made by other people. It does not bring a new kind of mark.
- On all 18 old sheets with ZL marks the numbers are 49 of 389 (12.6%) against 34 of 1,738 (2.0%).
- Phase 3 listed pairs of edge glyphs at drawing marks on all open sheets together, new ones included. There, y was more common after a mark than in shuffled lines. We have not seen the sign after the y, nor any number for the new sheets alone.
- From the totals of phase 3 we expect about 220 marks on the new sheets.

## Data

- **New sheets:** all open sheets except the 19 that were in the folder of the first attempt (A1 A2 A3 A4 B1 B4 C2 D2 D4 E1 F2 F3 F4 G4 M2 M3 O1 O2 S1). One page in the folder rules out its whole sheet.
- **Text:** ZL3b, paragraph lines, first reading of an uncertain sign, uncertain spaces joined (as in the first attempt).
- **Mark:** "<->" between two words of a line. "<~>" is set aside. A mark at the start or end of a line does not count.
- **Comparison:** all other certain spaces of the same lines. A line needs at least one of each. The first word of a line does not count. A place with "?" in the first two signs is left out.

## Primary test

- **Feature:** the word after the place starts with y and then plain k, t, p or f. Benched forms (ckh, cth, cph, cfh) do not count here, as in the first attempt. A word with such a form is in the count of places, not of hits.
- **Direction:** more frequent after marks.
- **Test:** exact exchange inside lines, one-sided. The words of a line are dealt to its places at random; the p value is the exact chance of at least as many hits after marks, over all lines.
- **Level:** 0.05, for this one test only.
- **Minimum:** 100 marks on 5 sheets. Below that the verdict is "too few marks".

We chose the test and level on made texts in the lines of the old sheets, before this commit. The rule was: the strictest of 0.01, 0.02 and 0.05 that finds half of the effect in at least 80% of made texts. At 0.05 and about 195 marks (restart-check.json; 200 texts each):

| Made text | Markov | Copying |
|---|---|---|
| No rule: false alarms | 14 and 12 | 7 and 8 |
| Half the effect (5.85 points) planted: found | 169 and 174 | 183 and 180 |

A sign flip by whole sheets is stricter about sheets and found 159 to 177. It is reported beside the primary test and does not decide.

## Verdict

- **Confirmed:** p at most 0.05.
- **Confirmed, but it rests on one sheet:** the same, but p is above 0.05 without the sheet that adds most.
- **Not confirmed:** p above 0.05. If the 95% interval of the excess (bootstrap over sheets) also stays below 5.85 points, an effect of half the size is unlikely.

"Confirmed" would mean only that the pattern holds at the drawing marks of other open pages. It would say nothing about its cause or any meaning.

## Secondary, without a verdict

No level applies to these, and their p values are not corrected for their number.

1. Bare k, t, p, f at the start of the word: expected less often after marks.
2. d at the end of the word before and at the start of the word after: expected more often.
3. The primary feature with benched forms; y without a tall sign; o and then a tall sign.
4. By Currier language and section. IT2a with its own marks, which nearly copy those of ZL (the same number of marks on 1,207 of 1,249 old lines). GC2a has no drawing marks, so it is read at the marks of ZL, on lines with the same number of words.
5. The same count one space earlier and one space later.
6. A word divided by the drawing: do both parts joined, with and without the y, make a word that is written at least twice elsewhere?
7. Line starts in place of marks, for lines inside a paragraph and for first lines apart.
8. Word lengths, and the primary count for short (1 to 4 signs) and long words apart.
9. On the old sheets: the marks set by eye against those of ZL, and the ZL marks that the first attempt did not annotate.

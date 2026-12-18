# Plan: does the last sign of the word before explain the pattern?

Written and committed on 2026-12-17, before any count of this check. The code (routes/g/restart_left.py) and its tests are in the same commit. The run refuses to start if the plan or the code is not committed.

**This check is exploratory.** The main result (restart.md) is known, and the same pages are used. It gives no verdict. A p value here is no new test.

## Question

quimqu ([voynich.ninja thread 6265](https://www.voynich.ninja/thread-6265.html), 3 November 2026) reports a rule for ordinary spaces. After a word that ends in n, r, d, s or m, a word with a tall sign carries y in 69% of cases, against 23% after other words. These five signs do not stand before a tall sign inside a word.

More words before drawings may end in such a sign. Then the y could come from the word before, and the drawing would add nothing. Our main test does not control for this.

## What we already knew

- All numbers of restart.md and restart.json.
- Phase 3 listed pairs of edge signs at drawing marks on all open sheets together. MarcoP (2019) wrote that -d and -s are twice as frequent before a drawing break.
- We have not counted our pattern by the last sign of the word before.

## Data

- ZL3b, paragraph lines that hold at least one mark "<->" between two words, read as in the main test. Uncertain spaces are joined.
- A place is a mark or a certain space of such a line. "<~>" and the first word of a line are left out.
- **Hit:** the word after the place starts with y and then plain k, t, p or f.
- **Last sign:** the last sign of the word before, in the signs of the project. There ch, sh and the benched forms are one sign each, so sh is not s.
- **Classes:** clash is n, r, d, s or m. No clash is every other sign.
- A place is left out if the last sign is "?", or if "?" is in the first two signs of the word after. Such marks are counted.
- **Sets:** new sheets, old sheets and both together, as in the main test.

## Counts

1. **First: same sheet and same last sign.** Marks and spaces are compared only inside one sheet and one last sign. The excess is weighted as in the main test. The main test compared inside a line; few lines hold the same last sign at a mark and at a space.
2. **Second: same sheet and same class.**
3. **Stricter: same line and same last sign.** We expect many marks to drop out here.
4. **Baseline for each.** The same marks are compared with all spaces of their sheets (for count 3, of their lines), whatever the last sign. The change is the controlled excess minus this baseline.
5. **Weighted spaces.** All sheets of a set are pooled. The spaces are weighted to the last signs that stand before the marks. This shows how many hits the last signs alone would give.
6. **Share of y.** Among words that start with a tall sign, with or without y before it: how many have the y? After marks and at spaces, by class. Words with o and a tall sign are outside this share. quimqu does not state the base of his percentages, so ours may differ from his.
7. **Places without a partner.** Marks with no space of the same class are listed by last sign, with their hits.

Intervals are 95% bootstrap intervals over sheets (2,000 draws, seed 20261217), also for the change. They need five sheets. One exact exchange p is given for counts 1 to 3. It deals words among the places of one class, one-sided, and is marked as exploratory.

## Words that we will use

| Word | Meaning |
|---|---|
| stays | The interval of the controlled excess is above zero, and the interval of the change includes zero |
| shrinks | The interval of the controlled excess is above zero, and that of the change is below zero |
| grows | The same, and the interval of the change is above zero |
| goes away | The controlled interval reaches zero, and the controlled excess is under half of the baseline |
| not settled | The controlled interval reaches zero, and the excess is at least half of the baseline |

"Stays" does not show that nothing changed. The size and the interval of the change are given beside it.

Nothing is changed after the count. If an error in the code is found, the repair and both results are reported.

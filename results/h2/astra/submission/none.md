# No key proposed

I found no reading that I would send to a blind test. I have no page translation. The root REPORT.md gives the main results. The chronological record in logs/log.md includes failed searches, settings, seeds and reasons for discarding them.

## Useful results to reproduce

The clearest positive finding is a change in the writing across drawings. Inspect f52r, lines 3 to 5. Check the rightmost marked gaps in logs/crossings.tsv and logs/replication.tsv against the mapped images. The two tables contain 175 and 94 hand-marked gaps. Some positions may be off by a word. The second set was counted from the right on photographs without a transcription overlay.

A small fixed table also faces a measurable obstacle. With 69 entries in all, including at most six single signs, it cannot cover at least 268 A and 89 B lines, even ignoring spaces and allowing entries of arbitrary length. This is an exact-spelling constraint. A noisy system or one with more single signs has more freedom. The totals apply separately to the two texts.

From the attempt folder, the following commands check saved evidence without fitting any key.

    .venv/Scripts/python checks.py
    .venv/Scripts/python audit_bounds.py long
    .venv/Scripts/python audit_repair.py
    .venv/Scripts/python audit_pairs.py
    .venv/Scripts/python audit_rate.py long

In audit_bounds.py use the last number on the rows named proof-A-free-69-6-3-1-0.json and proof-B-free-69-6-3-1-0.json for unlimited length. The commonpara rows repeat the calculation on paragraph lines using only the twenty most common signs. The verifier checks the supplied text against integer weights. No language model or numerical optimizer is needed to check these bounds.

To repeat the image comparisons, use the following commands in order. All inputs are local.

    .venv/Scripts/python crossings.py planted control markov MS
    .venv/Scripts/python repl.py planted control markov MS
    .venv/Scripts/python precise.py test rep MS

For the first letter search, letters.py runs the eight calibration cases, bench.py cross contrast the larger grid, and study.py blinds silent voy the language competition, negatives and internal page split. Under rule 2.2 this search read 40 of 40 known-language controls and four of four with the language hidden. It detected none of 32 negative trials, including repeated samples. Rule 2.1 flagged 18. All 32 main comparisons on internal manuscript pages had negative prediction gains. Other searches and their controls are in the log. No solver is offered as a manuscript proposal.

# Earlier work on where the spaces stand

Written on 2026-12-17 for Route I, a planned comparison that is not built yet (it waits for a decision). No number of our own is in this file. Both sources were read in the original text, not in a summary.

| Source | What was measured | Result for the manuscript | Known texts measured the same way |
|---|---|---|---|
| P. Feaster, "Ruminations on the Voynich Manuscript", part 4, blog Griffonage-Dot-Com, 24 August 2020 | Seven rules on neighbouring glyphs decide space or no space at each adjacency inside a line. ZL transcription, paragraph text, uncertain spaces left out | All but 4.9% of the adjacencies come out right ("slightly over 95% accuracy"); 93.2% without adjacencies to e and i | none |
| L. Rozanova and A. Temerev, "A Glyph Is Not a Letter, a Token Is Not a Word, a Space Is Not a Space", arXiv 2608.17096, 17 August 2026, sections 2.9 and 3 | Space or no space at every place between two neighbouring signs of a line, from the pair of signs; fitted on 15 quires, scored on the 16th, all quires in turn; 162,330 adjacent sign positions, 28,797 of them written separators (corrected 2026-12-17, see below) | AUC 0.980; 71.9% of the cross-entropy of the base rate removed | not reported |
| the same | All spaces erased, units learned again (64 merges of byte-pair encoding); how often a learned unit crosses a hidden space | 2.5% of the certain spaces, 20.3% of the uncertain ones, 60.0% of all places | Latin 15.5%; two ciphers that write a letter with more than one sign: 12.4% and 3.8% |

The second paper also puts the word lengths of a line in random order, as we had planned. Its authors say that the high predictability "rejects random placement, but it is compatible with either linguistic morphotactics or a rule-governed surface process".

**Correction of 2026-12-17.** The first version called the 162,330 of the second paper "places" beside "a gap". They are all adjacent sign positions inside the lines, and most lie inside words. The paper has 166,280 EVA glyphs in 3,950 lines, so 162,330 neighbouring pairs (section 2.9 and Table 8). It erased 28,797 written separators. The AUC and the 71.9% are over all these positions.

Others on spaces: the preprint names RobGea (2022) for glyph pairs at uncertain spaces, and Currier (1976) for links between the end of one word and the start of the next. These two were not read here. J. Stolfi's notes of 1997 compare line breaks with word spaces; only a search result of them was read.

## What is left for Route I
A comparison of the prediction from the pair with known texts and ciphers, on the same layout. The search (five queries on 2026-12-17, one search engine) found no such comparison. That is no proof that none exists.

The numbers of the manuscript in this table were known before Route I was designed.

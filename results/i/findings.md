# Predicting spaces inside lines

## Published work

P. Feaster (2020, Ruminations on the Voynich Manuscript, part 4) used seven rules on adjacent glyphs.
The rules gave about 95% correct decisions and missed 4.9%.
Without gaps beside e and i, accuracy was 93.2%.
Accuracy and AUC measure different things.

L. Rozanova and A. Temerev (2026, arXiv 2608.17096, sections 2.9 and 3) used the pair beside each gap.
They fitted on 15 quires and tested on the other quire in turn.
They scored 162,330 adjacent sign positions. Of these, 28,797 hold a written separator (corrected by hand on 2026-12-17).
The first version said "162,330 gaps". In the tables below, too, a gap is any place between two neighbouring signs.
They reported AUC 0.980 and a 71.9% reduction in cross-entropy.
Their Table 8 compares known texts on a different task. It does not give pair scores for known texts.
We knew these figures before this comparison. See [the source notes](../../research/spaces.md).

## Open paragraph lines

We used ZL3b and kept A and B separate. The fit and validation sheets stayed fixed.
We omitted uncertain spaces, drawing gaps and gaps beside ?. The composite form also drops internal gaps.
p1 uses one glyph on each side. p2 uses two. Both use five prior observations at each step.
Reduction is the share of log loss removed against the space rate in the fit lines.

| Stratum | Fit pages / lines | Validation pages / lines | Validation sheets | Seed |
|---|---:|---:|---|---:|
| A | 60 / 814 | 26 / 370 | 6 (A1, C2, D3, E4, G3, O2) | 30001 |
| B | 46 / 1,380 | 20 / 671 | 5 (E1, G2, M1, T4, T6) | 30002 |

Brackets give 95% intervals. The final column counts valid draws for reduction and AUC out of 2,000.

| Stratum | Form | Predictor | Validation gaps | Spaces | Reduction | AUC | Valid draws |
|---|---|---|---:|---:|---|---|---|
| Published | Rozanova and Temerev | pair | 162,330 positions in the paper | — | 71.9% | 0.980 | — |
| A | raw EVA | p1 | 12,761 | 2,131 | 71.977% [67.438%, 75.520%] | 0.98122 [0.97530, 0.98547] | 2000 / 2000 |
| A | raw EVA | p2 | 12,761 | 2,131 | 77.346% [73.137%, 80.551%] | 0.98717 [0.98212, 0.99052] | 2000 / 2000 |
| A | composite EVA | p1 | 10,036 | 2,131 | 67.576% [61.686%, 71.996%] | 0.97252 [0.96189, 0.97976] | 2000 / 2000 |
| A | composite EVA | p2 | 10,036 | 2,131 | 72.585% [66.893%, 76.799%] | 0.97964 [0.97061, 0.98536] | 2000 / 2000 |
| B | raw EVA | p1 | 31,386 | 5,160 | 79.414% [75.451%, 82.017%] | 0.99010 [0.98564, 0.99269] | 2000 / 2000 |
| B | raw EVA | p2 | 31,386 | 5,160 | 84.842% [81.297%, 87.156%] | 0.99461 [0.99180, 0.99617] | 2000 / 2000 |
| B | composite EVA | p1 | 25,625 | 5,160 | 77.103% [72.536%, 80.069%] | 0.98670 [0.98020, 0.99029] | 2000 / 2000 |
| B | composite EVA | p2 | 25,625 | 5,160 | 82.414% [78.227%, 85.133%] | 0.99210 [0.98756, 0.99455] | 2000 / 2000 |

The published row is for orientation only, and no difference to it is read.
The pages, exclusions and fit differ. We used one sheet split and two forms. The paper rotated quires.

### Gaps left out

The three reasons can overlap. Excluded counts each gap once. Internal gaps are counted apart.

| Stratum | Form | Part | Uncertain | Drawing | Beside ? | Excluded | Internal | Eligible |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A | raw EVA | fit | 407 | 285 | 84 | 775 | 0 | 26,372 |
| A | raw EVA | validation | 207 | 128 | 50 | 384 | 0 | 12,761 |
| A | composite EVA | fit | 407 | 285 | 84 | 775 | 5,529 | 20,843 |
| A | composite EVA | validation | 206 | 128 | 50 | 383 | 2,726 | 10,036 |
| B | raw EVA | fit | 861 | 100 | 138 | 1,097 | 0 | 62,903 |
| B | raw EVA | validation | 492 | 96 | 36 | 623 | 0 | 31,386 |
| B | composite EVA | fit | 861 | 100 | 138 | 1,097 | 11,544 | 51,359 |
| B | composite EVA | validation | 492 | 96 | 36 | 623 | 5,761 | 25,625 |

## Comparison texts

Each cell gives the median with the lowest and highest of 20 draws.
Below counts scores strictly below the manuscript before rounding.
Latin, Italian and the homophonic cipher have known word ends.
The Naibbe family uses Latin, random tables in place of the published ones, and encoder boundaries.
M. A. Greshko made that cipher to write Voynich-like text
(2025, Cryptologia, https://doi.org/10.1080/01611194.2025.2566408).
Its native signs merge some EVA letters in a way of their own, so they match neither form exactly.
The free-space cipher and shuffled lengths are descriptive baselines.
Markov, copying and scrambled texts learn or keep spaces. They are not null models.
A Markov word that did not fit on a line starts the next one, though it was drawn in the earlier context.
Scrambling permutes each piece between two marks. A ? moves with it, so the left-out gaps can move too.

### Stratum A

| Manuscript | Predictor | Family | Draw form | Reduction [low, high] | Below | AUC [low, high] | Below |
|---|---|---|---|---|---:|---|---:|
| raw EVA | p1 | Latin | native | 34.634% [32.880%, 37.322%] | 20 | 0.87259 [0.86037, 0.88294] | 20 |
| raw EVA | p1 | Italian | native | 45.842% [43.117%, 48.254%] | 20 | 0.92230 [0.91317, 0.93062] | 20 |
| raw EVA | p1 | homophonic | native | 26.494% [23.450%, 30.427%] | 20 | 0.84490 [0.82411, 0.86853] | 20 |
| raw EVA | p1 | random Naibbe tables | native | 76.558% [73.698%, 79.515%] | 0 | 0.98685 [0.98194, 0.99042] | 0 |
| raw EVA | p1 | free-space | native | -0.691% [-1.138%, -0.358%] | 20 | 0.50521 [0.48805, 0.51984] | 20 |
| raw EVA | p1 | shuffled lengths | raw EVA | 1.642% [0.937%, 2.462%] | 20 | 0.58207 [0.56687, 0.59957] | 20 |
| raw EVA | p1 | Markov | raw EVA | 75.103% [73.594%, 75.930%] | 0 | 0.98509 [0.98322, 0.98663] | 0 |
| raw EVA | p1 | copying | raw EVA | 66.197% [61.070%, 69.671%] | 20 | 0.97322 [0.96394, 0.97970] | 20 |
| raw EVA | p1 | scrambled | raw EVA | 9.494% [8.190%, 11.543%] | 20 | 0.71258 [0.69978, 0.73267] | 20 |
| raw EVA | p2 | Latin | native | 47.840% [46.751%, 51.000%] | 20 | 0.92619 [0.91866, 0.93614] | 20 |
| raw EVA | p2 | Italian | native | 60.107% [56.777%, 62.311%] | 20 | 0.96154 [0.95329, 0.96756] | 20 |
| raw EVA | p2 | homophonic | native | 27.032% [23.966%, 30.828%] | 20 | 0.84796 [0.82782, 0.87044] | 20 |
| raw EVA | p2 | random Naibbe tables | native | 82.337% [79.333%, 84.732%] | 0 | 0.99213 [0.98848, 0.99473] | 0 |
| raw EVA | p2 | free-space | native | -2.498% [-3.051%, -1.723%] | 20 | 0.52619 [0.51838, 0.54156] | 20 |
| raw EVA | p2 | shuffled lengths | raw EVA | 0.410% [-0.865%, 1.286%] | 20 | 0.59096 [0.57032, 0.60156] | 20 |
| raw EVA | p2 | Markov | raw EVA | 82.691% [81.847%, 84.161%] | 0 | 0.99313 [0.99143, 0.99447] | 0 |
| raw EVA | p2 | copying | raw EVA | 70.767% [63.336%, 74.411%] | 20 | 0.97933 [0.96960, 0.98518] | 20 |
| raw EVA | p2 | scrambled | raw EVA | 18.521% [16.671%, 20.873%] | 20 | 0.79291 [0.78151, 0.81117] | 20 |
| composite EVA | p1 | Latin | native | 34.634% [32.880%, 37.322%] | 20 | 0.87259 [0.86037, 0.88294] | 20 |
| composite EVA | p1 | Italian | native | 45.842% [43.117%, 48.254%] | 20 | 0.92230 [0.91317, 0.93062] | 20 |
| composite EVA | p1 | homophonic | native | 26.494% [23.450%, 30.427%] | 20 | 0.84490 [0.82411, 0.86853] | 20 |
| composite EVA | p1 | random Naibbe tables | native | 76.558% [73.698%, 79.515%] | 0 | 0.98685 [0.98194, 0.99042] | 0 |
| composite EVA | p1 | free-space | native | -0.691% [-1.138%, -0.358%] | 20 | 0.50521 [0.48805, 0.51984] | 20 |
| composite EVA | p1 | shuffled lengths | composite EVA | 1.655% [1.065%, 2.403%] | 20 | 0.58650 [0.57874, 0.60550] | 20 |
| composite EVA | p1 | Markov | composite EVA | 71.791% [70.467%, 72.643%] | 0 | 0.97950 [0.97740, 0.98160] | 0 |
| composite EVA | p1 | copying | composite EVA | 62.006% [57.516%, 66.130%] | 20 | 0.96392 [0.95378, 0.97384] | 19 |
| composite EVA | p1 | scrambled | composite EVA | 10.592% [9.051%, 12.246%] | 20 | 0.71983 [0.70807, 0.73834] | 20 |
| composite EVA | p2 | Latin | native | 47.840% [46.751%, 51.000%] | 20 | 0.92619 [0.91866, 0.93614] | 20 |
| composite EVA | p2 | Italian | native | 60.107% [56.777%, 62.311%] | 20 | 0.96154 [0.95329, 0.96756] | 20 |
| composite EVA | p2 | homophonic | native | 27.032% [23.966%, 30.828%] | 20 | 0.84796 [0.82782, 0.87044] | 20 |
| composite EVA | p2 | random Naibbe tables | native | 82.337% [79.333%, 84.732%] | 0 | 0.99213 [0.98848, 0.99473] | 0 |
| composite EVA | p2 | free-space | native | -2.498% [-3.051%, -1.723%] | 20 | 0.52619 [0.51838, 0.54156] | 20 |
| composite EVA | p2 | shuffled lengths | composite EVA | 0.512% [-1.084%, 1.207%] | 20 | 0.59245 [0.56973, 0.60845] | 20 |
| composite EVA | p2 | Markov | composite EVA | 78.895% [78.238%, 80.498%] | 0 | 0.98879 [0.98748, 0.99046] | 0 |
| composite EVA | p2 | copying | composite EVA | 65.592% [60.133%, 70.114%] | 20 | 0.96946 [0.95990, 0.97924] | 20 |
| composite EVA | p2 | scrambled | composite EVA | 18.270% [16.877%, 20.490%] | 20 | 0.79087 [0.78213, 0.80644] | 20 |

<details><summary>Counts for each score in A</summary>

- For A, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Latin (native).
- For A, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from Latin (native).
- For A, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Italian (native).
- For A, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from Italian (native).
- For A, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from homophonic (native).
- For A, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from homophonic (native).
- For A, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from random Naibbe tables (native).
- For A, raw EVA and p1, the manuscript's AUC exceeded 0 of 20 draws from random Naibbe tables (native).
- For A, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from free-space (native).
- For A, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from free-space (native).
- For A, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from shuffled lengths (raw EVA).
- For A, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from shuffled lengths (raw EVA).
- For A, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from Markov (raw EVA).
- For A, raw EVA and p1, the manuscript's AUC exceeded 0 of 20 draws from Markov (raw EVA).
- For A, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from copying (raw EVA).
- For A, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from copying (raw EVA).
- For A, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from scrambled (raw EVA).
- For A, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from scrambled (raw EVA).
- For A, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Latin (native).
- For A, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from Latin (native).
- For A, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Italian (native).
- For A, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from Italian (native).
- For A, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from homophonic (native).
- For A, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from homophonic (native).
- For A, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from random Naibbe tables (native).
- For A, raw EVA and p2, the manuscript's AUC exceeded 0 of 20 draws from random Naibbe tables (native).
- For A, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from free-space (native).
- For A, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from free-space (native).
- For A, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from shuffled lengths (raw EVA).
- For A, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from shuffled lengths (raw EVA).
- For A, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from Markov (raw EVA).
- For A, raw EVA and p2, the manuscript's AUC exceeded 0 of 20 draws from Markov (raw EVA).
- For A, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from copying (raw EVA).
- For A, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from copying (raw EVA).
- For A, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from scrambled (raw EVA).
- For A, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from scrambled (raw EVA).
- For A, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Latin (native).
- For A, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from Latin (native).
- For A, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Italian (native).
- For A, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from Italian (native).
- For A, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from homophonic (native).
- For A, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from homophonic (native).
- For A, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from random Naibbe tables (native).
- For A, composite EVA and p1, the manuscript's AUC exceeded 0 of 20 draws from random Naibbe tables (native).
- For A, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from free-space (native).
- For A, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from free-space (native).
- For A, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from shuffled lengths (composite EVA).
- For A, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from shuffled lengths (composite EVA).
- For A, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from Markov (composite EVA).
- For A, composite EVA and p1, the manuscript's AUC exceeded 0 of 20 draws from Markov (composite EVA).
- For A, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from copying (composite EVA).
- For A, composite EVA and p1, the manuscript's AUC exceeded 19 of 20 draws from copying (composite EVA).
- For A, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from scrambled (composite EVA).
- For A, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from scrambled (composite EVA).
- For A, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Latin (native).
- For A, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from Latin (native).
- For A, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Italian (native).
- For A, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from Italian (native).
- For A, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from homophonic (native).
- For A, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from homophonic (native).
- For A, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from random Naibbe tables (native).
- For A, composite EVA and p2, the manuscript's AUC exceeded 0 of 20 draws from random Naibbe tables (native).
- For A, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from free-space (native).
- For A, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from free-space (native).
- For A, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from shuffled lengths (composite EVA).
- For A, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from shuffled lengths (composite EVA).
- For A, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from Markov (composite EVA).
- For A, composite EVA and p2, the manuscript's AUC exceeded 0 of 20 draws from Markov (composite EVA).
- For A, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from copying (composite EVA).
- For A, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from copying (composite EVA).
- For A, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from scrambled (composite EVA).
- For A, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from scrambled (composite EVA).

</details>

### Stratum B

| Manuscript | Predictor | Family | Draw form | Reduction [low, high] | Below | AUC [low, high] | Below |
|---|---|---|---|---|---:|---|---:|
| raw EVA | p1 | Latin | native | 36.145% [34.606%, 38.676%] | 20 | 0.87557 [0.86695, 0.88644] | 20 |
| raw EVA | p1 | Italian | native | 46.563% [45.436%, 48.636%] | 20 | 0.92289 [0.92025, 0.92955] | 20 |
| raw EVA | p1 | homophonic | native | 31.666% [30.577%, 33.453%] | 20 | 0.86345 [0.85906, 0.87247] | 20 |
| raw EVA | p1 | random Naibbe tables | native | 78.712% [76.820%, 80.415%] | 14 | 0.98868 [0.98625, 0.99039] | 19 |
| raw EVA | p1 | free-space | native | -0.431% [-0.642%, -0.269%] | 20 | 0.49791 [0.49325, 0.50993] | 20 |
| raw EVA | p1 | shuffled lengths | raw EVA | 1.097% [0.871%, 1.303%] | 20 | 0.56240 [0.55293, 0.56980] | 20 |
| raw EVA | p1 | Markov | raw EVA | 80.898% [80.079%, 81.843%] | 0 | 0.99120 [0.99032, 0.99208] | 0 |
| raw EVA | p1 | copying | raw EVA | 68.687% [66.484%, 72.859%] | 20 | 0.97679 [0.97229, 0.98213] | 20 |
| raw EVA | p1 | scrambled | raw EVA | 10.974% [9.282%, 12.855%] | 20 | 0.72824 [0.70909, 0.74805] | 20 |
| raw EVA | p2 | Latin | native | 54.365% [51.702%, 58.292%] | 20 | 0.94256 [0.93479, 0.95277] | 20 |
| raw EVA | p2 | Italian | native | 65.924% [63.810%, 67.648%] | 20 | 0.97222 [0.96809, 0.97558] | 20 |
| raw EVA | p2 | homophonic | native | 32.720% [31.669%, 34.324%] | 20 | 0.86848 [0.86443, 0.87764] | 20 |
| raw EVA | p2 | random Naibbe tables | native | 85.855% [84.581%, 87.183%] | 2 | 0.99482 [0.99397, 0.99586] | 6 |
| raw EVA | p2 | free-space | native | -1.736% [-2.378%, -0.873%] | 20 | 0.52072 [0.51157, 0.53084] | 20 |
| raw EVA | p2 | shuffled lengths | raw EVA | 0.492% [0.039%, 1.141%] | 20 | 0.57034 [0.56466, 0.58431] | 20 |
| raw EVA | p2 | Markov | raw EVA | 87.302% [86.075%, 88.175%] | 0 | 0.99629 [0.99541, 0.99661] | 0 |
| raw EVA | p2 | copying | raw EVA | 74.389% [72.180%, 77.741%] | 20 | 0.98443 [0.98143, 0.98781] | 20 |
| raw EVA | p2 | scrambled | raw EVA | 27.227% [25.547%, 28.075%] | 20 | 0.84667 [0.83711, 0.85177] | 20 |
| composite EVA | p1 | Latin | native | 36.145% [34.606%, 38.676%] | 20 | 0.87557 [0.86695, 0.88644] | 20 |
| composite EVA | p1 | Italian | native | 46.563% [45.436%, 48.636%] | 20 | 0.92289 [0.92025, 0.92955] | 20 |
| composite EVA | p1 | homophonic | native | 31.666% [30.577%, 33.453%] | 20 | 0.86345 [0.85906, 0.87247] | 20 |
| composite EVA | p1 | random Naibbe tables | native | 78.712% [76.820%, 80.415%] | 1 | 0.98868 [0.98625, 0.99039] | 1 |
| composite EVA | p1 | free-space | native | -0.431% [-0.642%, -0.269%] | 20 | 0.49791 [0.49325, 0.50993] | 20 |
| composite EVA | p1 | shuffled lengths | composite EVA | 0.984% [0.786%, 1.202%] | 20 | 0.56305 [0.55848, 0.56899] | 20 |
| composite EVA | p1 | Markov | composite EVA | 78.814% [77.920%, 79.769%] | 0 | 0.98828 [0.98716, 0.98942] | 0 |
| composite EVA | p1 | copying | composite EVA | 66.094% [64.195%, 69.954%] | 20 | 0.97072 [0.96659, 0.97800] | 20 |
| composite EVA | p1 | scrambled | composite EVA | 11.908% [10.896%, 13.595%] | 20 | 0.73573 [0.71989, 0.75380] | 20 |
| composite EVA | p2 | Latin | native | 54.365% [51.702%, 58.292%] | 20 | 0.94256 [0.93479, 0.95277] | 20 |
| composite EVA | p2 | Italian | native | 65.924% [63.810%, 67.648%] | 20 | 0.97222 [0.96809, 0.97558] | 20 |
| composite EVA | p2 | homophonic | native | 32.720% [31.669%, 34.324%] | 20 | 0.86848 [0.86443, 0.87764] | 20 |
| composite EVA | p2 | random Naibbe tables | native | 85.855% [84.581%, 87.183%] | 0 | 0.99482 [0.99397, 0.99586] | 0 |
| composite EVA | p2 | free-space | native | -1.736% [-2.378%, -0.873%] | 20 | 0.52072 [0.51157, 0.53084] | 20 |
| composite EVA | p2 | shuffled lengths | composite EVA | 0.092% [-0.522%, 0.440%] | 20 | 0.56556 [0.55575, 0.57174] | 20 |
| composite EVA | p2 | Markov | composite EVA | 85.205% [84.066%, 86.107%] | 0 | 0.99458 [0.99344, 0.99501] | 0 |
| composite EVA | p2 | copying | composite EVA | 70.518% [68.686%, 74.413%] | 20 | 0.97771 [0.97479, 0.98278] | 20 |
| composite EVA | p2 | scrambled | composite EVA | 27.470% [25.897%, 28.416%] | 20 | 0.84780 [0.83781, 0.85529] | 20 |

<details><summary>Counts for each score in B</summary>

- For B, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Latin (native).
- For B, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from Latin (native).
- For B, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Italian (native).
- For B, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from Italian (native).
- For B, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from homophonic (native).
- For B, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from homophonic (native).
- For B, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 14 of 20 draws from random Naibbe tables (native).
- For B, raw EVA and p1, the manuscript's AUC exceeded 19 of 20 draws from random Naibbe tables (native).
- For B, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from free-space (native).
- For B, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from free-space (native).
- For B, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from shuffled lengths (raw EVA).
- For B, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from shuffled lengths (raw EVA).
- For B, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from Markov (raw EVA).
- For B, raw EVA and p1, the manuscript's AUC exceeded 0 of 20 draws from Markov (raw EVA).
- For B, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from copying (raw EVA).
- For B, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from copying (raw EVA).
- For B, raw EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from scrambled (raw EVA).
- For B, raw EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from scrambled (raw EVA).
- For B, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Latin (native).
- For B, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from Latin (native).
- For B, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Italian (native).
- For B, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from Italian (native).
- For B, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from homophonic (native).
- For B, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from homophonic (native).
- For B, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 2 of 20 draws from random Naibbe tables (native).
- For B, raw EVA and p2, the manuscript's AUC exceeded 6 of 20 draws from random Naibbe tables (native).
- For B, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from free-space (native).
- For B, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from free-space (native).
- For B, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from shuffled lengths (raw EVA).
- For B, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from shuffled lengths (raw EVA).
- For B, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from Markov (raw EVA).
- For B, raw EVA and p2, the manuscript's AUC exceeded 0 of 20 draws from Markov (raw EVA).
- For B, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from copying (raw EVA).
- For B, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from copying (raw EVA).
- For B, raw EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from scrambled (raw EVA).
- For B, raw EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from scrambled (raw EVA).
- For B, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Latin (native).
- For B, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from Latin (native).
- For B, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Italian (native).
- For B, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from Italian (native).
- For B, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from homophonic (native).
- For B, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from homophonic (native).
- For B, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 1 of 20 draws from random Naibbe tables (native).
- For B, composite EVA and p1, the manuscript's AUC exceeded 1 of 20 draws from random Naibbe tables (native).
- For B, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from free-space (native).
- For B, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from free-space (native).
- For B, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from shuffled lengths (composite EVA).
- For B, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from shuffled lengths (composite EVA).
- For B, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from Markov (composite EVA).
- For B, composite EVA and p1, the manuscript's AUC exceeded 0 of 20 draws from Markov (composite EVA).
- For B, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from copying (composite EVA).
- For B, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from copying (composite EVA).
- For B, composite EVA and p1, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from scrambled (composite EVA).
- For B, composite EVA and p1, the manuscript's AUC exceeded 20 of 20 draws from scrambled (composite EVA).
- For B, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Latin (native).
- For B, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from Latin (native).
- For B, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from Italian (native).
- For B, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from Italian (native).
- For B, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from homophonic (native).
- For B, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from homophonic (native).
- For B, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from random Naibbe tables (native).
- For B, composite EVA and p2, the manuscript's AUC exceeded 0 of 20 draws from random Naibbe tables (native).
- For B, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from free-space (native).
- For B, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from free-space (native).
- For B, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from shuffled lengths (composite EVA).
- For B, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from shuffled lengths (composite EVA).
- For B, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 0 of 20 draws from Markov (composite EVA).
- For B, composite EVA and p2, the manuscript's AUC exceeded 0 of 20 draws from Markov (composite EVA).
- For B, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from copying (composite EVA).
- For B, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from copying (composite EVA).
- For B, composite EVA and p2, the manuscript's relative log-loss reduction exceeded 20 of 20 draws from scrambled (composite EVA).
- For B, composite EVA and p2, the manuscript's AUC exceeded 20 of 20 draws from scrambled (composite EVA).

</details>

The tables have 0 missing score comparisons.

## What this does not show

A rank is not a significance test. Draws can share source passages. Alphabets and sign systems differ.
The intervals cover resampling validation sheets only. They omit variation in the fit and the 20 draws.
These scores measure the two predictors. They do not establish how much information spaces carry,
where spaces came from, whether they mark words or whether the text has meaning.

## Review and limits of the record

This report is interim. A program writes it, so it cannot tell if this run was reviewed.
The README of this folder has the history and the review of the first run (commit 7f75efb).

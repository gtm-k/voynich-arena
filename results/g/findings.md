# Route G: the link between word edges, and which model predicts the text

Text: ZL3b, paragraph lines of the open sheets (3,330 lines, 39 sheets), plain EVA. Brackets: 95% intervals from 2,000 bootstrap draws of sheets. Source: numbers.json, seed 20261216, code commit 57e0b03. No claim about language or meaning.

## 1. Does the link between words depend on the gap?

**The link is clearly weaker at line ends than at certain spaces, in both languages (Currier A lies near the edge of the equal-rule range). At drawing gaps a weaker link is suggested in Currier A and open in Currier B.** Uncertain spaces are not a step in this order, because their number says little about the writer.

*Edge link*: information, in bits, between the last glyph of a word and the first glyph of the next, minus its mean over 100 shuffles of the words inside each line.

| Junction | All | Currier A | Currier B | Count |
|---|---|---|---|---|
| Certain space | 0.160 [0.131, 0.185] | 0.086 [0.070, 0.099] | 0.205 [0.181, 0.230] | 22,557 |
| Line end | -0.007 [-0.024, 0.004] | -0.022 [-0.061, 0.007] | -0.008 [-0.030, 0.014] | 2,692 |
| Drawing gap | -0.012 [-0.106, 0.038] | -0.049 [-0.163, 0.031] | 0.020 [-0.240, 0.092] | 616 |
| Uncertain space | 0.499 [0.449, 0.561] | 0.485 [0.390, 0.577] | 0.593 [0.532, 0.662] | 1,985 |

*Matched comparison*: certain space minus the other kind, for equal numbers of junctions with the same left glyph, the same section and language of the page, and the same place in the line (first, middle or last junction; not used for line ends). It has its own correction: right glyphs are dealt anew inside each sheet and place, 50 times. Samples are matched once, so the intervals hold for these matches only. *Equal rule*: the range that the method gives on this layout when one rule holds everywhere.

| Certain space minus | | All | Currier A | Currier B |
|---|---|---|---|---|
| Line end | measured | 0.134 [0.096, 0.163] | 0.077 [0.039, 0.106] | 0.192 [0.153, 0.226] |
| | equal rule | -0.028 to 0.029 | -0.043 to 0.035 | -0.045 to 0.040 |
| Drawing gap | measured | 0.064 [0.010, 0.099] | 0.086 [0.017, 0.120] | 0.010 [-0.084, 0.104] |
| | equal rule | -0.052 to 0.056 | -0.072 to 0.046 | -0.121 to 0.114 |

The first version matched on the main section and language of the sheet. That gave 0.137, 0.081 and 0.194 at line ends, and 0.065, 0.100 and 0.005 at gaps.

- **Uncertain spaces.** As a mixture of pairs inside words and pairs across certain spaces, they fit best with a weight of 0.59 [0.50, 0.66] on "inside". This is a weight, not a count: 889 of 1,985 pairs (45%) are more likely inside a word. Mixing two kinds of pair raises the link by itself, and transcribers may choose the comma by looking at the glyphs.
- **Hands**, certain spaces: hand 1 0.088 [0.071, 0.101], hand 2 0.215 [0.175, 0.258], hand 3 0.193 [0.156, 0.214] (6 sheets). Hands 4 and 5 have too few sheets. Hand and language go together here.
- **What could explain it.** Ligatures, a cipher that runs across spaces, a habit of choosing the next word by the last glyph, or special glyphs beside margins and drawings. Zhang and Sheng (section 4.5) got a link and a reset from a program with no meaning. This result does not choose between them.
- **Published values, from a different sample** (3,950 filtered lines; ch, sh, iin and similar count as one glyph): 0.197 for all, 0.162 with weak spaces merged, 0.137 for A, 0.248 for B. Ours, counted that way: 0.198, 0.163, 0.133, 0.252. In raw EVA both are 0.188. This is not a replication.

**Opinion of the other model: agree in part.** The order holds as a description, but it shows neither an effect of physical gap width nor that the link is exactly zero.

## 2. Does a line reset help a model?

**Knowing where a line starts helps (0.021 bits per symbol); forgetting the line before changes nothing that we can detect overall.** For the 3-gram, the first gain is 0.021 [0.016, 0.025] for each symbol, or 1.11 [0.71, 1.40] for each line. The second is 0.0001 [-0.0005, 0.0007] for each symbol.

Gain for each line by place: first symbol 0.60 [0.38, 0.81], second 0.31 [0.26, 0.35], third 0.00, the rest 0.21 [-0.03, 0.39]. The rest can gain because a model that cannot see line starts also mixes them up with spaces.

*Exploratory, chosen after the main result was seen.* The overall zero hides two opposite effects of remembering the line before:

| Line start | Lines | Cost of remembering, bits for each start |
|---|---|---|
| The paragraph runs on | 848 | -0.027 [-0.043, -0.005] (helps a little) |
| Other start on the page | 147 | 0.182 [0.061, 0.278] (harms) |

**Opinion of the other model: agree in part.** Pooling kinds of line start can hide effects, so "no use at all" would say too much.

## 3. Do hidden units beat n-grams?

**Not this model at this size.** Eleven validation sheets, all models with a line reset; lower is better. "Glyph" divides the same bits by glyphs only, without spaces and line ends.

| Uncertain spaces kept | Bits per symbol | Bits per glyph |
|---|---|---|
| 3-gram (chosen inside the fit sheets) | 1.958 [1.877, 2.116] | 2.351 [2.250, 2.560] |
| Hidden units, 32 classes | 2.012 [1.920, 2.174] | 2.415 [2.304, 2.629] |
| Hidden units minus 3-gram | 0.053 [0.038, 0.069] | 0.064 [0.045, 0.083] |

| Uncertain spaces removed (another stream) | Bits per symbol | Bits per glyph |
|---|---|---|
| 3-gram (chosen inside the fit sheets) | 1.928 [1.848, 2.083] | 2.286 [2.187, 2.490] |
| Hidden units, 32 classes | 1.971 [1.893, 2.114] | 2.336 [2.243, 2.527] |
| Hidden units minus 3-gram | 0.043 [0.027, 0.052] | 0.051 [0.032, 0.062] |

Hidden units beat the 2-gram and lose to the 4-gram; against the 5-gram the result is open. On made-up text with hidden units, the same model wins. STRING, HABIT and self-citation are simulators without a normalised probability, so they are not compared.

*Check beyond the settings tried, inside the fit sheets only.* The chosen setting sat at the edge: 32 classes was the largest, and strength 10 (first stream) the smallest. The 3-gram scores 1.970 and 1.943 there.

| Held-out fit sheets, bits per symbol | Kept | Removed |
|---|---|---|
| Chosen setting, 100 rounds | 2.074 | 2.019 |
| Chosen setting, 300 rounds | 2.066 | 2.018 |
| 64 classes, chosen strength | 2.083 | 2.019 |
| 32 classes, strength 3 | 2.092 | 2.061 |
| 64 classes, strength 3 | 2.099 | 2.050 |

None of these closes the distance to the 3-gram.

**Opinion of the other model: agree.** The conclusion is defensible at the tested size, though the model may be underfitted.

## Limits

- The model intervals rest on 11 sheets. Restarts of the hidden-unit model differ by 0.02 to 0.03 bits per symbol.
- At 300 rounds the objective still rose slightly.
- At drawing gaps the shuffle estimate leans low (bootstrap mean -0.037), so the matched value is the better guide.
- The equal-rule check redraws right glyphs only, so in its copies a one-glyph word can have two different edges.
- The model streams write a drawing gap as a certain space. Labels, circular and radial text are left out.
- The hidden-unit code suits texts of this size. Ten times the lines needs about 2 GiB for one table in each process, and lines ten times as long stop with an error.

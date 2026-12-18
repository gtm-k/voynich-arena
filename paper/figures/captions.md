# Figure 1

![In all 5 conditions, both manuscript samples fell below every control and within the combined range of the 4 artificial text types. Both exceeded the first threshold and fell below the second.](figure1.png)

Figure 1. Scores minus thresholds in bits per letter for the free solver, which ignores spaces. Each threshold lies at 0. Thin lines span 20 scores, thick bars cover the middle half and white ticks mark medians. Circles show manuscript sample A and diamonds show manuscript sample B. Percentages give copying error rates, and “Shuffled” means we shuffled letters before encipherment.

<!-- results/a/final_runs.jsonl: event, run. Final free folders: run.json cell, inputs/*.json judged and group, runs/*.json keys, status.json rules[].manuscript.{A,B}.over. Recompute with arena/judge/rule.py ranked and data/corpora/{latin,italian,latin_abbr}/{frozen.json,model.npz}. Check results/a/ranges.json over[rule][group]. -->

# Figure 2

![Sheet F1 supplied 10 of the 29 hits after marks. On H2, 3 of 6 words after marks began with y and a tall sign. On 4 sheets, no hit followed a mark. Totals were 29 of 223 after marks and 48 of 1,190 after ordinary spaces.](figure2.png)

Figure 2. Word beginnings on 14 follow-up sheets. A hit is a word beginning with *y* followed by a tall sign (*k*, *t*, *p* or *f*). A mark records an interruption within a line, often at a drawing. Diamonds show shares after marks and circles show shares after ordinary spaces on the same lines. Entries give hits over words and the bottom row pools positions without line weights.

<!-- results/g/restart.json: primary.by_sheet[sheet] = [places,hits,spaces,hits_at_spaces], primary.sheets, primary.hits, primary.places, primary.hits_at_spaces, primary.spaces. -->

# Figure 3

![With separate signs, log loss fell by 72.0% in Currier A and 79.4% in B. Every Markov text scored above the manuscript estimate. The bands included 18 of 20 Markov scores in A and all 20 in B.](figure3.png)

Figure 3. Reduction in log loss for space prediction with 1 separate sign per side. The dashed zero line means no gain over the constant training space rate. Dots show 20 texts per row and column, and vertical lines in the upper panels show manuscript estimates. Bands span the middle 95% of 2,000 resamples of 6 A and 5 B test sheets with fitted probabilities fixed. The 3 blocks use different scales.

<!-- results/i/summary.json: resamples, strata.{A,B}.validation.sheets and manuscript.raw.{scores.p1.reduction,intervals.p1.reduction.bounds}. results/i/draws.jsonl: scores.p1.reduction on rows for each family matching comparisons[].family_form where form=raw and context=p1. -->

# Figure C1

![With grouped signs, log loss fell by 67.6% in Currier A and 77.1% in B. Every Markov text scored above the manuscript estimate. The bands included 14 of 20 Markov scores in A and all 20 in B.](figure3-grouped.png)

Figure C1. Reduction in log loss for space prediction with 1 grouped sign per side. The dashed zero line means no gain over the constant training space rate. Dots show 20 texts per row and column, and vertical lines in the upper panels show manuscript estimates. Bands span the middle 95% of 2,000 resamples of 6 A and 5 B test sheets with fitted probabilities fixed. The 3 blocks use different scales.

<!-- results/i/summary.json and results/i/draws.jsonl as in Figure 3, with composite for grouped signs. The five repeated families use family_form=native. -->

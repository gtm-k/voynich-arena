# Rule 2.2 on 760 true keys

Tuning evidence. SPEC 2.1 was the official rule when the tuning ran. The owner chose rule 2.2 as official on 2026-12-17
05:33, after the results under both rules were known. The change of the code follows in phase 11.

Opinion of the other model: Astra designed the rule. A Codex session checked this recount on 2026-12-17. It agrees with both sets of counts (the decisions of the tuning and the replay). The cause of their difference is not shown.

**Source.** `evidence.json` of the tuning of rule 2.2, SHA-256 `2733d086908fb4831ea8af87fbfdc9a6ab4201231aade2788876dbec36c694a8`,
fixed 2026-12-17 01:06, designed by gpt-6.3-astra. It was made from generated texts and public corpora only, and it
holds no path of a computer. The original is about 1 MB and lives in the private folder of the project.
`rule22-evidence.json` keeps the part that the recount needs: for the 760 true keys of `true_grid`, and the 32 texts of
`calibration` and the 32 of `negative_check` (no meaning), the language, the letters, F, T under 2.1, T under 2.2, the gains
and the decisions D, with the key of the file and the hashes of the files that the tuning pinned. `rule22.json` holds the
decisions in a short form and the replay below. A test makes the first from the original (when it is on the computer) and
the second from the first.

**Which field is which rule.** The key inside the file says: `gb` is the "gain over whole output frequencies (proposed
2.2)", and `s21` is "F minus T in 2.1". `gb_D` and `s21_D` are the decisions D that follow from them. Two checks
support this reading. In every language result of the three batches, `gb` equals F minus `t22` and `s21` equals F
minus `t`, where `t22` is the T of the proposal (output strings drawn one by one) and `t` is the T of 2.1. And
README.md describes 2.2 as the score of the same output strings drawn independently, which is `gb`. So `gb_D` is rule
2.2 and `s21_D` is rule 2.1.

**Recount.** Run `python -m results.p2.rule22`. True keys that D accepts, of 190 at each error rate (the true key is
sent in alone; four language models: German, Italian, Latin and abbreviated Latin; five families). "Tuning" is the
decision stored in the evidence. "Frozen judge" is a replay: each case is regenerated from its recorded seed and judged by the
code of this repository. The evidence does not show that the regenerated keys and inputs are the same as those of the tuning.

| Copying error (words) | Rule 2.2, tuning | Rule 2.2, frozen judge | Rule 2.1, tuning | Rule 2.1, frozen judge |
|---|---|---|---|---|
| 0% | 190 | 190 | 190 | 190 |
| 5% | 186 | 187 | 190 | 190 |
| 37% | 62 | 62 | 127 | 127 |
| 56% | 2 | 2 | 100 | 102 |

**Three keys decide differently.** The three keys are German nomenclator at 56% (seed 306, layout B),
abbreviated Latin simple at 56% (seed 304, layout B) and abbreviated Latin verbose_free at 5% (seed 306, layout B). All 520
keys of Italian and Latin agree in F, T under both rules and the decision. For German and abbreviated Latin, F and T under
2.1 differ in all 240 keys, and T under 2.2 changed materially in 158 of the 240 (it is the same in 80 and differs only by
rounding in 2). The language files of these two (model, T, word list, and for abbreviated Latin the control works) were
rebuilt after the tuning: the hashes that the evidence file pins for them do not match the files now, and the hashes
for Italian and Latin do (`pin_check` in rule22.json). This may explain the differences. The cause was not isolated:
the decoded lengths differ in 133 cases, and the sources of the generator and the judge also differ from the pins. The historical counts stay in the tables; the
replay gives the counts next to them.

**By family.** Rule 2.2, tuning (each cell is 38 keys):

| Family | 0% | 5% | 37% | 56% |
|---|---|---|---|---|
| simple | 38 | 38 | 23 | 1 |
| homophonic | 38 | 37 | 33 | 1 |
| verbose_hard | 38 | 38 | 3 | 0 |
| verbose_free | 38 | 35 | 0 | 0 |
| nomenclator | 38 | 38 | 3 | 0 |

Rule 2.1, tuning: simple 38, 38, 38, 37; homophonic 38, 38, 38, 38; verbose_hard 38, 38, 13, 0; verbose_free 38, 38, 0,
0; nomenclator 38, 38, 38, 25.

**By language.** Latin gives 20 of the 38 keys in each cell (a family and an error rate); German, Italian and
abbreviated Latin give 6 each. The counts of 2.2 and 2.1 in the tuning, of 30 keys (Latin 100) at each error rate:

| Language | Rule 2.2: 0% | 5% | 37% | 56% | Rule 2.1: 0% | 5% | 37% | 56% |
|---|---|---|---|---|---|---|---|---|
| German | 30 | 30 | 7 | 0 | 30 | 30 | 18 | 12 |
| Italian | 30 | 30 | 4 | 0 | 30 | 30 | 18 | 13 |
| Latin (of 100) | 100 | 100 | 40 | 0 | 100 | 100 | 72 | 60 |
| Abbreviated Latin | 30 | 26 | 11 | 2 | 30 | 30 | 19 | 15 |

**The seeds.** Seeds run from 301 to 306 for German, Italian and abbreviated Latin, and from 301 to 320 for Latin. Eleven
keys have another seed: 321 (3 keys), 325 (2), 326 (2), 327 (1), 328 (1) and 338 (2); five are German and six are Latin. Each is the seed of a missing
key plus 20: no key with the seed minus 20 exists in the same cell. So a key was drawn again with a new seed. The files do not
say why.

**Texts without meaning** (twin, Markov, copying, scrambled; 8 of each in the calibration and 8 of each in the check).
Rule 2.2 accepts none of the 64. Rule 2.1 accepts 24 of the 32 and 23 of the 32. So rule 2.2 is stricter on both sides:
it rejects the texts without meaning, and from a copying error of 37% on it also rejects most true keys. The data do not
say which of the two batches set the rule.

**Limits.** The tuning decisions are read from the file. The replay is the check of them with today's code. The keys
are made by our own generator, so the counts say how the rule treats those ciphers and nothing about other ones. The
file is tuning evidence and not a test on new data.

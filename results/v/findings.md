# Astra and ZL both marked a break on 392 of 408 lines where either found one. Astra may know the pictures and was given the number of lines.

Either Astra or ZL marked a break on 408 lines. Both marked a break on 392. Their counts matched exactly on 380. This supports using ZL marks to find interrupted lines in [Route G](../g/restart.md).

**Route V · 17 December 2026.** All experiments are closed. This report is interim. Earlier opinions remain “not yet checked”. Fable did not assess the [28 differences](differences.md).

**Later on 17 December 2026.** This page records the findings at closure. Two Fable observers then gave counts for the [second look](second-look.md). Their replies changed no score.

## How we checked the layout

ZL and IT are transcriptions of the Voynich manuscript. Can a reader find the breaks marked `<->` from photographs?

A colour filter hid the writing but lost all 20 unpainted crossings. We stopped that test. For Test 1b, Astra saw 125 anonymous pages from 35 sheets with numbered guides and ZL line counts. Astra marked both edges of drawings that crossed the small signs with writing on both sides. We froze the answers before comparison.

Astra skipped 14 of 2,610 lines. We excluded f106r for IT because IT counts 46 lines there and ZL counts 47. The [layout score](score-1b.json) compares exact counts.

| Check | Same count with ZL | Same count with IT | Separate check |
|---|---:|---:|---|
| Herbal (H) | 1,102/1,124 | 1,104/1,124 | |
| Biological (B) | 386/388 | 380/388 | |
| Plant parts (P) | 48/52 | 48/52 | |
| Stars (S) | 985/985 | 937/938 | |
| Text (T) | 47/47 | 47/47 | |
| **All compared lines** | **2,568/2,596** | **2,516/2,549** | |
| 13 repeated pages | — | — | 249/249 comparable lines, 51/51 marks within the edge tolerance |
| Five constructed pages | — | — | 168/168 items across 136 lines, including 88 crossings, 40 near misses and 40 blanks |

Most lines have no interruption. Astra and IT both marked a break on 385/410 lines where either did. Astra marked 399 lines, ZL 401 and IT 396.

Astra flagged seven pages as familiar. On repeats, edges could differ by up to 1.5% of page width. Guides and ZL sometimes split lines differently. After scoring, I checked the photographs again. I favour Astra on 12 lines and ZL on 7, with 9 open. This changes no score. Layout alone cannot identify signs after drawings.

## Why the other questions closed

**Test 2.** Did the gap after a restart resemble a gap within or between words? We stopped in design. At 97% simulated accuracy, 44.25% of trials that passed the controls retained enough comparisons. We required 80%.

Under [contract 1](contract.md), start pilots read 915 and 458 of 1,056 control signs correctly. Gap pilots located 8 and 5 of 16 sites. After two misses each, [contract 2](contract-2.md) allowed one repair round and one last pilot per question.

**Test 1b, starts.** Does y followed by k, t, p or f occur more often after a drawing than after an ordinary space? The last pilot used enlarged strips on `2b9c18e`. **The strict score was 0/1,056 control signs.** The contract required 94%. Of 88 control strips, 65 were lost and 23 unclear. All four real f1r strips were lost, with zero joins to ZL. Every f1r reading came from a rejected answer.

Only one of four calls gave a valid answer, all question marks. Three failed twice. “If unsure set unclear true” invited partial readings, but the format required twelve question marks for that flag.

The diagnostic count ignores the unclear flag, which the contract does not allow. First attempts had 567/1,056 control signs right (53.7%), none wrong and 489 question marks. Second attempts had 310/1,056 right (29.4%), 75 wrong signs and 671 question marks. On f1r, first attempts matched 44/48 unscored ZL positions (12, 12, 11 and 9). A later study needs controls from real lines and a format that accepts partial readings.

**Test 3, gap width.** Can neighbouring signs predict which gap is wider? A narrower left sign predicted a wider gap. The pair counts in [closing.json](closing.json) use the declared left box widths divided by printed body height. With half credit for ties, the scores were 6/6 pilot, 50/60 primary and 54/64 total, above the 75% limit.

The raster measure at grey below 200 and the 318 of 20,000 joint passes come from review p15r7 and are not rebuilt here. At 97% simulated accuracy, adding that check cut joint passage from 96.0% to 1.6%. The repair round was over. No gap call ran under contract 2.

Neither main comparison ran. The existence of `closing.json` locks the route. The builder states the fixed fields, including the decisions and review figures. Run `python -m routes.v.recount` and `python -m routes.v close-2 --check` to verify the counts and record.

## Opinion of the other model

Fable (orchestrator), 17 December 2026: I recounted the layout totals from score-1b.json and the control signs of the last start pilot from the stored replies with code of my own. They agree with this record, apart from the four real strips, where I had counted 46 of 48 against another reference and accept 44. I agree with the layout conclusion within its stated limits and with the three closures. I did not look at the photographs of the 28 differing lines, so I have no opinion on that table.

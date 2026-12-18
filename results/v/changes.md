> **17 December 2026 · Closed.** Contract 1 completed layout. Test 2 stopped in design. The only start pilot under contract 2 missed. Review p15r7 stopped Test 3 before any new gap call. Neither main comparison ran. See the [findings](findings.md). The design record follows.

**Limits of the last revision.** The proof concerns the measured ink. It cannot establish that every edit is invisible to a reader. A dark spot below the writing on f1r line 27 remains in all seven edited strips, one pilot and six main. At the local grey cutoff it is separate from both strokes. Part of the spot lies inside the rectangle around the right sign.

The Test 1b simulation of retained matches did not draw surplus marks on manuscript lines. In the planned comparison a surplus mark could remove the ordinary spaces on that line from the reference set.

# Last revision

17 December 2026. The [second contract](contract-2.md) covers the starts in 1b and the context question in 3. Both designs meet the simulation targets after the one repair round. Each can run its own pilot. No main start or gap measurement entered the revision. The earlier record below describes the rules at each decision.

## Why the pilots stopped

On reviewed commit `e08229e`, both readers got all 168 layout items right. [Reader 1](reader-pilot-score.json) read 915 of 1,056 characters and joined 43 of 88 crossings. [Reader 2](reader-pilot-2-score.json) read 458 of 1,056 and joined 0 of 88. Neither reached 94% correct characters.

The [first](pilot-score.json) and [second](pilot-2-score.json) gap pilots located 8 and 5 of 16 sites. Both boxes were correct at all 13 located sites. All 12 orders were correct and both median errors were zero. Six of eight unedited sites were located. Our reading of the replies is that observers took some isolated y signs for q or g and some r signs for e. The random strings lacked ordinary word shapes. This may explain some misses. The replies cannot establish the cause.

## Whole lines

The [fixed search windows and assignments](../../routes/v/real_lines.py) use open calibration page f1r only. Each cut lies within a ZL word. The two central signs and the exact locating context must occur together once on the corresponding line in each transcription. Reject any question mark in that fragment. The IT offset can differ. Test the IT sign window against the ZL locator and both measured boxes. Of 35 candidate sites, five failed this check. The main deck uses all 30 remaining sites on 22 lines, with up to eight edits per site. Each site and column shift occurs once across both decks.

Take the two largest eight-connected strokes darker than the window’s 75th grey percentile minus 30. Measure the height of the first small o or a. Use 20 pixels for heights up to 22, 28 pixels for heights of 26 or more and 24 otherwise. Use 24 for dy. Use an integer print scale for the ideal cards. Record gap in body units and the added column count separately.

Cut through paper. Find a low-contrast path above and below the writing. Move the row to the right by whole columns. Blend the outer paper borders over five pixels. Sample grain from blank patches within 160 columns of the cut and match the colour beside it. Check both sign rectangles byte for byte. Recover their four edges from connected ink on the edited strip and the ideal card at the corresponding grey cutoff.

All 140 edits reproduced the measured boxes. The 12 saved pilot grade cards matched the reconstructed cards byte for byte. This proof depends on the local cutoff. An independent measurement of the two largest parts at grey below 245 gave five of six orders and median errors of 0.125 and 0.232 body. The wider level would miss the 0.15 limit. At grey below 200 the same check gave six of six orders and zero for both medians. These are raster checks. No observer graded these cards.

Nine within-word sites on seven f1r lines start with l. The old targets lch, ld and lo cannot supply 40 distinct pairs. The revised plants keep l on both cards in 40 primary pairs. Of those 80 cards, 71 use ol, five use lo and four use al. This checks fewer initial l shapes than the natural sample. Different sites within a pair let the total ink width vary independently of order.

Give every call a fresh thread. Separate all versions of a numbered line across calls within each stage, including repeats. A locator sees only the target row on each f1r strip, including the four unedited pilot rows. Disjoint windows follow the original coordinates on the 380-pixel canvas. The window can make a control recognisable and trims some neighbouring context. It preserves both measured sign boxes. In the saved locator packets, zero of 12 pilot edits and zero of 128 main edits showed the original site in another view in the same call. Grading uses the original edited raster for the paper sample. The actual grading load depends on the cuts.

| f1r band | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pilot, including four unedited | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 0 | 1 | 0 | 1 | 0 |
| Main plants | 0 | 3 | 0 | 10 | 6 | 0 | 6 | 8 | 8 | 0 | 10 | 3 | 3 | 2 |

| f1r band | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pilot | 1 | 1 | 1 | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| Main plants | 6 | 10 | 5 | 5 | 0 | 4 | 0 | 3 | 5 | 10 | 3 | 6 | 6 | 6 |

The builder balanced the assignments on 44 visible measures before any new call. The strongest measure ordered 66.67% of [pilot](gap-pilot.json) pairs, 56.67% of [primary](gap-locations.json) pairs and 54.69% of all main pairs. For sign widths alone the maxima were 66.67%, 52.50% and 53.13%. Ties count halfway. Keep the veto at 75% in either direction on every control measure. Keep all 157 natural pairs, their print heights, the 32 repeated sites and the original natural screen.

For individual signs use the two largest eight-connected parts at grey below 245. Measure each width, height and ink mass, both raw and relative to the printed body. Also check position, stroke, tone and variation in light grey pixels from 200 through 254. The outer span of the two parts and the total dark spans below 140, 180, 200, 220 and 245 include the gap by construction. Report spans in pixels and per body. Width-based aspect and density also include the gap. The control screen keeps these measures separate from individual widths and checks both groups again after cutting.

## Reading starts

Use reader pilot 2 for the frozen pilot edges. Its f1r page returned no marks. Use the separately frozen 125-page layout for main strips. It passed 168 of 168 controls. Check the original lock, records, prompts, attachments, replies and tool audit before cutting. Use only the band and two edges of each mark. Omit repeat pages. Cut every other reported interruption, including extras. Allow 252 pixels per side on constructed pages and 450 on manuscript images, clipped at the page edge.

The pilot scores the 88 constructed crossings at 3×. It does not test the main photographs at 2×. Add four format strips at 2× from the same f1r photograph, pointing between the second and third words on lines 1–4. Report returns, uncertainty, recognition and correct joins separately. These four have no pass mark. They cannot replace a lost crossing. The 92 strips take four calls.

The frozen count replaces the 503-mark planning proxy. There are 490 marks on original pages, 88 controls and 51 marks on repeats. Use 578 strips in 25 main calls of at most 24. Assign aliases first. Render one call at a time. The earlier design would have required about 12 GiB for 5,030 enlarged interior strips alone, before obstacle widths and image overhead. The new limit is one call of enlarged strips plus source images and scratch space.

ZL supplies the outcome for both arms. Only reader marks need an address. Keep valid unique cases, with no substitution for a lost strip. Withhold ordinary spaces on skipped bands, count mismatches, duplicate joins and failed joins. The six following characters include the start. On equal-count bands compare the k-th reader mark with the k-th ZL mark from the left, even when the join fails. Report joins and same-address counts by ZL y-plus-tall versus other, overall and on later bands. Count unclassified marks. Append the warning to any outcome if either join-rate difference exceeds five percentage points.

## Operating checks for one chance

The [starts](starts-operating.json) and [gap](gap-operating.json) estimates use seeds 155218 and 155220. At each accuracy draw one pilot and one main control result per trial. For 1b include the risk of layout errors even though the actual layout passed. For each later ZL mark simulate 1,024 mixed readings. Count only a join at the correct offset. Apply the detection probability independently of the reading probability. Withhold ordinary spaces when any expected mark is missed or fails to join. Count the smaller of cases and references by page, line third and preceding sign. Seed 155318 gives the retention draws. The previous simulation already withheld spaces after missed detections. The live rule now does the same.

Test 3 keeps the preprinted pilot cards. For each main control simulate independent context errors, half-width shifts of either box and body errors of ±25%. Keep the locator box check separate. Use the same [issuance function](../../routes/v/real_lines.py) as live grading on all 27 geometry combinations for each of 128 edits. Use the same 0.35-body padding for controls and natural cards. Reject any control crop missing part of either sign before dispatch. A complete card remains eligible even with a box or scale error. Repeat both screens using the votes of the actual rendered variants. Carry the known blank columns through print rounding. A tie, a reversal or an abstention on an issued primary pair loses. A lost crop removes the pair. Keep the original natural reading, crop, repeat and power models.

Across the 3,456 main control variants, 1,583 produced a whole card. All 128 ideal variants passed. All 256 single inward half-width shifts at the correct scale failed. These counts give each combination equal weight. The trials draw each combination at its model probability.

At 97% accuracy, 19,300 of 20,000 trials passed both start checks and 19,203 passed both gap checks. All joint passes retained power. Mean retained counts were 271.23 matches and 121.98 pairs. At 85% accuracy all 20,000 trials failed jointly for each question. The [operating table](contract-2.md#operating-checks) assumes intact delivery, independent errors and no natural cue veto. It excludes later grading losses and the informative-sheet check. It cannot measure systematic errors on repeated handwriting. No main replies entered the simulation.

## Commands for the final attempt

Use `python -m routes.v` with the stage names below. Set VOYNICH_PHOTOS to the open images and VOYNICH_PACKETS to the separate packet root. For a fresh offline build of 1b alone use `prepare-starts`. It checks the archived reader evidence and generates only the reader attachments and start design. Its run and audit stages require no revised gap files. Use `prepare-2` to prepare both questions in a fresh root. Each command checks existing manifests for equality. Offline `replay-2` re-audits the four original pilots against the full packet root. Historical text digests come from the original reviewed commit. No preparation or replay command launches an observer.

Every live stage takes `--reviewed SHA` with the full reviewed revision commit. Keep the sources and prepared files fixed. Commit the audited records and locks before any dependent cut or score. Commit the score, its claim and each derived key before use. Use the existing main reader lock and evidence. Never re-run the page reader.

1. Run `run-flank-pilot`, `freeze-flank-pilot`, `score-flank-pilot`. On a pass use `cut-flanks`, `run-flanks`, `freeze-flanks`, `score-flanks`. No gap result is required.
2. Run `run-gap-pilot`, `freeze-gap-pilot`, `score-gap-pilot`. On a pass use `run-gap-locations`, `freeze-gap-locations`, `cut-gap-grades`. If controls and screens pass, use `run-gap-grades`, `freeze-gap-grades`, `score-gap-grades`.
3. Require one tool-free turn, one complete answer, at most one technical retry, two-reader review of alarms and one score claim. A completed, audited turn with a valid answer counts after a reconnect. Historical replay keeps its original retry rule. A failed pilot cannot reopen. A crash after a claim needs a recorded orchestrator reset.

# Phase 15 · Step A · Fifth revision

17 December 2026. No observer has run. Use packets-r4 with these manifests. The [contract](contract.md) gives the live rules. The [review](step-a.html) shows their consequences.

## Fifth repair

The old matcher accepted a different pair after a skipped sign. On f107v, band 28, removing the first ra selected the second. On f6v, band 4, reading past the missed y moved a mark from 33 to 32. Both readings now fail. A repeated y on f8r cannot supply a new target box. Exact twins and near twins have separate fixtures.

Test 2 stopped before observation. Of 19,412 control passes at 97% accuracy, 8,590 retained power (44.25%). Test 3 retained power in 19,660/19,660 (100.00%). The target was 80%. The false-alarm, control and power thresholds did not change.

## Fourth repair

The fourth repair used substitutions alone. The fifth repair replaces those address and power figures.

| Finding | Repair | Fixture |
|---|---|---|
| 1 | Check the recorded f1r hash before the score claim and when replaying either pilot. Missing and changed files stop scoring. | `test_pilot_donor_before_claim_and_replay` |
| 2 | Request exactly six characters per side where available and one ? per unreadable position. Six plus five still gives 968/1,056, below the unchanged 94% control. | `test_reader_request_matches_character_gate` |
| 3 | Read outer answer objects. Ignore rows inside progress. A second answer or explicit unfinished reply still costs an attempt. | `test_json_progress_and_two_answers` |
| 4 | Preserve layout from the first pilot when the second fails. Starts require both passes together. Only two layout misses end layout. | `test_reader_pilots_combined_status` |
| 5 | Exclude unknown preceding signs from eligible references. With empty marks, 13,960 of 14,195 qualify. | `test_exclude_unknown_previous_from_reference_count` |
| 6 | Count each missing original and repeat, including in band-count groups. Compare only bands returned by both. | `test_either_repeat_member_lost` |

## Address checks

For each internal sign boundary, use the nearest six EVA characters per side, including the pair. Count ch, sh, cth, ckh, cph and cfh as single signs. Include non-paragraph text. Find the fewest edits from that location to a different clean address on the same page before using any reply. Omit a sign and keep reading outward, insert a sign and clip the outer excess, or substitute one sign. The reverse journey can cost a different amount.

A shift of one sign costs at most two edits, one omission and one insertion. Compare clean twins and all one-edit neighbours, which must share at least one exact side. Lose twins. Require an exact reading with a one-edit neighbour. Else allow one edit, also on isolated two-sign lines. Require three correct characters per side or all if shorter. Count ? as wrong. Require a unique best match on the requested band before checking word boundaries. Reject equally good alternatives even if they would fail a later check. Reject any best path that inserts or omits a central sign. For locators also require a unique best cut between two whole boxes. Planted controls keep their exact rule.

The builder also counted insertions, omissions and substitutions. The builder reported agreement on all 1,460 tolerance assignments. That enumeration was not stored. On ZL, 6 of 503 reader marks required an exact match. On IT, 5 of 505 did. Test 2 had 1 exact-only site out of 138. Test 3 had 15 out of 314 and lost 4 indistinguishable sites. The remaining addresses allowed one edit.

Test every original site and every transcribed interruption on compatible reader pages. Use each clean reading once and 50 independent readings per site, rate and model. Seeds are 155517 plus the test number. Choose a different page sign for substitutions and a random page sign for insertions just before the current sign in outward order. In the mixed model choose the three errors equally. Read to six characters or the edge for joins and up to seven surviving signs per side for locators. Compare both returned box identities against original offsets. Insertions have no original box.

Wrong addresses per accepted reading at the intended sites follow. Require under 1% at 6% sign errors in each column and model. The 10% case gives information only. The actual observer error mix is unknown.

|Error per sign|1b ZL|1b IT|2 ZL (stopped)|3 ZL|
|---|---:|---:|---:|---:|
|3% substitution|0/23,989|0/24,230|0/6,627|0/14,625|
|3% omission|0/22,755|0/23,027|0/6,191|0/13,968|
|3% insertion|0/22,922|0/23,142|0/6,315|0/14,098|
|3% mixed|1/23,369|4/23,414|1/6,432|2/14,241|
|6% substitution|0/21,669|0/21,889|0/5,967|0/13,125|
|6% omission|2/19,805|1/20,034|1/5,336|0/11,971|
|6% insertion|0/20,410|0/20,654|0/5,625|0/12,464|
|6% mixed|18/20,625|15/20,873|11/5,664|17/12,468|
|10% substitution|0/17,913|0/18,142|0/4,931|0/10,717|
|10% omission|4/15,439|4/15,653|1/4,178|0/9,368|
|10% insertion|0/16,686|0/16,808|0/4,557|0/10,189|
|10% mixed|32/16,825|38/17,045|17/4,525|30/10,128|

The clean wrong-band and next-space probes produced no wrong matches. A neighbouring window can still contain the target boxes. A reader join at the actual next space is correct. This cannot tell whether the observer mistook a space for a drawing. At 6% omissions the only accepted wrong-band IT probe was wrong (1 of 25,250 offered). Pooling all three probe types, the highest rate at 6% was 12 wrong among 6,084 accepted (0.197%, Test 2 mixed). These deliberately displaced probes are separate from the intended readings above. See `addresses_checked` in design.json for all offered, accepted and wrong counts.

The independent script `python -m routes.v.tests.attack_addresses` uses the public join and box functions with its own sign parsing and original offsets. It tries deleting or duplicating each of the nearest seven signs on either side, then deleting two consecutive signs. Single edits gave 0 wrong among 32,632 accepted. Double omissions gave 7/2,613 wrong joins on ZL, 8/2,667 on IT, 0/650 wrong pairs in Test 2 and 0/1,313 in Test 3. These targeted challenges do not estimate observer frequencies.

## Comparison losses and retained power

Each entry is an incremental share of all original comparisons at 97%, before conditioning on controls. The old column uses the exact expected loss under the prior independent model. The new column uses the 20,000 trials. Evaluate boxes at correct scale first, then the net change with scale errors.

|Gate|2 old (stopped)|2 new (stopped)|3 old|3 new|
|---|---:|---:|---:|---:|
|Reading|42.91%|20.77%|34.34%|17.15%|
|Boxes|9.54%|6.87%|7.53%|4.88%|
|Body|4.15%|0.39%|3.44%|0.29%|

|Test|Accuracy|Joint passes / 20,000|Mean retained|Powered / passes|Share|
|---|---:|---:|---:|---:|---:|
|2 (stopped)|95%|5,665|24.73 of 46|24/5,665|0.42%|
|2 (stopped)|97%|19,412|33.12 of 46|8,590/19,412|44.25%|
|2 (stopped)|99%|19,997|41.99 of 46|19,991/19,997|99.97%|
|3|95%|4,255|99.68 of 157|4,203/4,255|98.78%|
|3|97%|19,660|121.96 of 157|19,660/19,660|100.00%|
|3|99%|20,000|143.96 of 157|20,000/20,000|100.00%|

Run `stats.ideal` on each successful trial’s sorted nonempty sheet counts. Identical counts share the same seeded calculation. Keep whole pairs or triples only. This measures power before grading losses, ties in the answers and the informative-sheet check. The separate finish simulation includes those design stresses without reading errors. The two probabilities cannot be multiplied.

Regression checks include `test_one_edit_unique_best_and_short_edge`, `test_f107v_missing_ra_cannot_move_boxes`, `test_f6v_omission_reads_on_outward`, `test_f8r_inserted_y_is_not_the_physical_y`, `test_twin_and_one_edit_neighbour`, `test_nonparagraph_competitors_and_extra_character`, `test_real_address_challenges`, `test_visible_crop_despite_box_and_scale_errors`, `test_pilot_geometry_matches_rendered_donor`, `test_retention_uses_surviving_sheet_counts` and `test_power_among_control_passes`.

## Stopped Test 2 design

Match later herbal or plant-parts yk or yt after drawings to word-initial and spaced examples by section, sheet and tall sign. Require spaced wider in ≥75% of complete triples and median separation ≥0.35 body. Compare absolute distances. Report share nearer close and median advantage. Positions differ. Neither direction assigns y to a word.

The design used one-body separation and the pilot error limit, six pilot orders, 60 primary controls, 46 triples on 17 sheets, 17 location calls and up to 16 grading calls. The pilot shared narrow anchors with Test 3. Remove both one-body pilot jobs and all Test 2 main jobs. Keep the sites, controls and cue directions in locations-2.json for simulation only. Its call list is empty. Preserve the 472-line exclusion in Test 3. These historical outcomes cannot be issued by a new run.

| Historical outcome | Wording |
|---|---|
|2 (stopped), found|Among retained triples the gap after a drawing more often resembled the close reference. This is expected in ordinary writing and says little about y.|
|2 (stopped), not found|The retained triples missed the two-sided 1% threshold. A preference remains possible. Before applying the power rule, with correlation 0.10, 10% ties and 10% loss, the first grid point with at least 80% power was {effect} among decisive triples. The simulation assumes no further measurement error.|
|2 (stopped), control failed|A control failed. The grouping test is inconclusive.|
|2 (stopped), too few|Too few reliable triples remained for the grouping test.|
|2 (stopped), spaced|Among retained triples the gap after a drawing more often resembled the spaced reference. This does not assign y to a word.|
|2 (stopped), no crossing|The retained triples missed the two-sided 1% threshold. A preference remains possible. Even the grid through 99% did not establish 80% power under the stated stress assumptions.|

## Prior decisions

Test 1 asked whether an outline could be found while hiding the signs and matching available room. The colour mask preserved 0/20 unpainted crossings and rejected 20/20 near misses. All paired images were identical. Each class needed 18/20. The test ended without a manuscript comparison. Only its control failure applies. These four historical sentences stay here for reproducibility.

| Historical outcome | Wording |
|---|---|
| Mask, found | After matching room, more starts after an outline had y and a tall sign. |
| Mask, not found | We did not find an excess of y and a tall sign after matching room. |
| Mask, control failed | The mask lost the outlines. The masked restart test is inconclusive. |
| Mask, too few | Too few reliable matched starts remained for the restart test. |

The records at 1eb28bf and 1f42b24 preserve the earlier proposals. The second revision expanded the samples and replaced fixed retained counts with power on the retained sheet sizes. The third follows the orchestrator’s Phase 15 decisions before any pilot. In particular, PLAN.md approves comparing starts by page, line third and preceding sign. A reader’s drawing edges supply no comparable obstacle distance for ordinary spaces.

The literature notes identify [MarcoP, 28 September 2019](https://www.voynich.ninja/thread-2945-page-2.html) and [quimqu, 3 November 2026](https://www.voynich.ninja/thread-6265.html). Use the corrected Route G report at `66f9d8149e1e9747809c34f81fc06f91e7e44769:results/g/restart.md`. Its check matched 204/222 marks and changed the excess from 9.2 to 9.1 percentage points. The later-line split followed inspection. The present tests use already studied sheets.

## Reading and selection

The frame contains all 125 eligible panels with running text. Eligibility ignores recorded interruptions. The guides were fitted to ZL line counts. IT has 46 lines against 47 on f106r, so omit those 47 bands from IT. Report agreement both ways, by page, section and number of bands. Compare 13 independent repeats by geometry. A repeat cannot replace the original. No disagreement alone establishes which reading is right.

The key contains 88 interruptions on 56 rows plus 40 near misses and 40 blanks. A lost page leaves the denominators. Fewer than 123 returned rows or a missing class means insufficient control evidence. Unreadable rows on returned pages lose. Match both edges one-to-one. Report wrong items, extra marks and skips separately. Score up to six characters per side from the interruption outward. Count omitted and unknown characters as errors. A missed character threshold leaves band agreement available if layout passed. Full starts require both checks in the same pilot and again on main controls.

Each pilot combines five independently constructed pages with f1r. The second uses new controls and the same excluded manuscript page with a different guide tint and identifier. On f1r require a formatted reply, report how many marks join and leave an empty denominator undefined. There is no content cutoff. The reader pilot includes 164 bands. Main calls span 78 to 201. The photograph is 2,400 pixels high so the smallest main guide pitch is 28.8 pixels. At 1,200 pixels high it would be 14.4. Full source height would more than double the area. Straight constructed rows and a limited alphabet cannot reproduce curved lines, ligatures, uncertain band splits, unusual drawings or all six-page workloads. Observer-side resizing remains untested. Source-coordinate masks hide foliation on copies only.

A join checks unspaced page text before looking at boundaries. Apply the fifth repair’s address rule. Agreement counts one hit and the extra copies separately. The start analysis excludes all copies at a duplicated address and withholds references on ambiguously read bands. Interpret ch and sh as separate single signs and stop at each Route G word boundary. A lone y cannot borrow a tall sign.

Ordinary spaces require no reading. The reference denominator is all later ZL spaces on original pages, including skipped bands. Show eligible and matched counts. Unjoined marks have no dependable location. Estimate join rates by following sign only on bands with one reader mark and one readable transcription mark. Also give exact agreement there, unclassified counts and overall joins. These anchors can differ from other marks. If either overall or later-line rates differ by more than five points between sign groups, append the selection warning to either statistical finding.

## Gap measurements

The stopped Test 2 design had 46 triples on 17 sheets. Forty-two span pages. Mean relative positions are 0.650, 0.530 and 0.428 for drawing, close and spaced. Test 3 reserves 472 potential Test 2 lines. It retains 157 pairs on 24 sheets, with 128 on eight sheets. Fine position and crowding can still differ.

The third revision changed these f1r donors, in source pixels. The second y moved to (915,1852,950,1900), the two t boxes to (989,746,1075,822) and (776,744,865,826), r to (1156,777,1195,828) and d to (1236,1223,1272,1276). It added l at (1244,791,1277,829) and (1231,1495,1264,1532) and ch at (1269,1160,1326,1190). The fourth tall donor excludes the preceding o. Donor extraction keeps the largest connected stroke.

Keep the heavier ink variant at MaxFilter width 3 in the pilots and 5 in main controls. Both also use unfiltered strokes. This preserves the checked pilot contours and tests a wider stroke range in the main deck. On the same planted lines the strongest full-deck cue with width 3 versus 5 was 61.67% versus 56.67% in Test 2 and 56.25% versus 54.69% in Test 3. Both remain below the fixed 75% veto. Independent tests read connected contours against a fixed raster grid. The four f1r locations in each pilot must pass the production crop check to count. Their body errors have a separate median. Widths use the same 10⁻¹² boundary tolerance throughout. Equality at 0.15 fails the strict gap-error check and passes the body-error check. Equality at 0.35 passes natural separation.

Test 3 has l in 106/157 natural and 40/60 primary planted pairs. The latter include 15 lch, 15 ld and 10 lo. Each pilot width peaked at 66.7% on the cue screen. The full main planted sets peaked at 56.7% and 54.7%. Recheck the 75% veto on surviving plants and on primary pairs alone. The four quarter-body pairs cannot rescue a failure. Apply the natural screen separately. Only natural gap-bearing width, aspect and density measures are exempt.

At location count returned controls, exact boxes and repeat agreement. At grading, separate uncut pairs, technical loss and abstentions. A technical shortfall below the minimum returned evidence gets its own sentence. Discard incomplete comparisons. At each stage report attributable arm losses against that stage’s input, plus partners removed solely for completeness. Accumulate attributable losses against original arm counts. A spread above five points at any stage or cumulatively triggers the warning.

## Simulations and limits

`operating.simulate` reads both decks and the main manifest. Seeds 154218, 154219 and 154220 each give 20,000 trials per accuracy. Within each trial combine a pass in either pilot with a pass on main controls. The second chance operates only on a missed test. The stopped design used the same six pilot orders and locator inputs. These probabilities are per test.

Each displaced crossing misses the tolerance and counts against precision. Each failed negative adds one false mark. Draw 12 independent characters per detected crossing. Planted main controls retain the conservative assumption that a box or scale error loses the card. For each natural site and accuracy, draw 1,024 independent mixed readings (8,192 for each pilot site) seeded by the design seed, line text, gap offset and accuracy. Use the production matcher and count only the correct pair of original boxes. Use the resulting site probabilities in the joint trials. Repeat appearances receive independent draws.

Model a box error as a half-width horizontal shift and a body error as ±25%, both directions equally likely. Pilot checks use their own box positions, intersection-over-union and median errors. All 216 pilot geometry combinations agree with the real renderer on whether it can make the card. No main target has ground-truth boxes. For each main site draw one of the eight pilot geometries uniformly, apply its assigned print size and require the padded crop to contain both complete signs. Retained means a usable crop; its scale can still be off by up to 25%. The live grader must still reject clipped or ambiguous ink. This model cannot establish how often other shapes, vertical shifts, neighbouring ink or biased scale estimates will spoil a card.

Compare repeat windows and both pairs of boxes using the same primary draws as the main sites. A reversed order swaps the two known widths. At the required order rate both level medians then pass. Recompute planted cue votes after crop loss. For Test 2 model correct and reversed natural separations as +1 and −1 body. Assume successful delivery, valid format and no natural cue veto. The estimates do not cover correlated observer errors or a systematic scale bias.

Power is separate. The stricter matching rule reduces the proxy from 407 to 314 on 27 sheets. At 6, 8, 9 and 10 points the independent detections per 1,000 are 711, 885, 940 and 973. At correlation 0.10 they are 374, 571, 627 and 727. Six points came from the original proposal as a weaker association. Its precise historical rationale is undocumented. The decision uses nine points. Recompute power on retained sheet counts even for a negative result. Stress adds 10% ties and 10% loss. Passing controls does not guarantee enough data. Whole-sheet intervals describe retained comparisons and cannot correct differential loss.

For scale, take one random order of each frame with seed 151717 plus the test number. The first passing counts on the tested grids were 225 matches on 27 sheets, 34 triples on 16 and 90 pairs on 19. These figures change with the sheet mix. Test 2 detected a 65% preference in only 132/1,000 correlated trials. Under stress its first grid point with at least 80% power was 83%.

## Preparation and handoff

`design.photos()` uses manifest eligibility without checking local file existence so a photo-free checkout can reproduce selection. Preparation hashes and loads the required open photographs. A missing file stops the build without silently changing the sample. Use `python -m routes.v prepare` only with a fresh external VOYNICH_PACKETS directory and the open VOYNICH_PHOTOS directory. Preparation runs the reader evaluator on real ZL and IT with empty and constructed replies before any claim. The resulting 0 and 503 counts are fixtures.

Check the 60-call per-gap-test budget before rendering. Test 3 uses 58. Its 442 distinct strips occupy about 1.34 GiB as raw RGB before image objects, crops or scratch space. This design holds one test’s strips in memory. A larger frame would need streaming and a new budget. Above 60 sheets exact simulation uses slower Python convolution. No current sample reaches that limit.

| Deck | Calls ready | Images |
|---|---:|---:|
| Reader pilot | 1 | 6 |
| Gap pilot | 3 | 28 |
| Second reader pilot | 1 | 6 |
| Second gap pilot | 3 | 28 |
| Reader main | 24 | 143 |
| Test 3 locations | 30 | 474 |

The manifests select 62 jobs and 685 images from packets-r4. No remaining image or instruction changed. Ignore the 19 unlisted jobs. Allow up to six pages, 16 locator strips or 18 grade cards per call. Frozen locations determine up to 28 grading jobs. Allow 86 first attempts with one pilot round or 90 with both. One technical retry per job gives a ceiling of 180 attempts. At ten minutes each, allow 15 hours serial or 25 four-lane waves (4 h 10 min) with separate stages. Double those times for universal retries. Review and holds are extra.

After external approval use `python -m routes.v STAGE [T] --reviewed SHA` with the full reviewed commit. Keep the code, wording, thresholds and decks fixed. Commit the audited evidence and lock before each score or cut, and the scores and grade keys before use. A score claims its single run before computing. A crash after that claim requires a recorded reset by the orchestrator. Preserve the claim and evidence pending that decision.

1. Run `reader-pilot`, `freeze-reader-pilot`, `score-reader-pilot` and `pilot`, `freeze-pilot`, `score-pilot`. For a missed pilot append `-2` to each of its three stages once before any main call. A missed gap pilot uses the second locator, narrow anchors and half-body cards. Recompute the full pilot summary from the frozen replies before admitting a main test.
2. For 1b follow `read`, `freeze-reader`, `score-reader`. For a passing Test 3 follow `locate`, `freeze-locations`, `crops`, `grade`, `freeze-grades`, `score`. Reconstruct the grade key from frozen locations before use.
3. A progress message may precede one answer. Two answers cause a technical failure. An earlier answer wrapped in another object is not seen as an answer. Missing audit evidence and tool alarms remain separate. Read diagnostics for malformed or unreadable peer thread evidence. A partial scan cannot rule out a collision. Keep earlier answers fixed.
4. The sibling `.alarm.votes.json` names the alarm SHA-256 in `alarm` and two distinct readers, each with a decision and reason. Split votes and unreadable evidence remain blocked. Two outside votes void that test. Two clear votes discard the affected tool answer and permit only a remaining technical attempt.

## Third revision regression checks

| Finding | Change | Regression test |
|---|---|---|
| 1 | Require page uniqueness on the stated band. The fourth repair changes the error tolerance. | `test_longer_flanks_and_wrong_band` |
| 2 | Isolate the donor and measure the two main contours against a fixed grid. | `test_fourth_t_real_contours`, `test_pilot_raster_truth_table` |
| 3 | Check real crops and natural body error separately. | `test_natural_crop_and_body_separate` |
| 4 | Preserve strict and inclusive thresholds at equality. | `test_strict_gap_error_at_pilot_heights`, `test_inclusive_separation_on_46_triples` |
| 5 | Pool flank characters, expand controls and simulate both pilot chances with the main checks. | `test_joint_control_operating_points`, `test_reader_pilot_character_and_format_boundaries` |
| 6 | Include dense pages, multiple interruptions, balanced heights, f1r and l. | `test_control_density_multiplicity_and_height`, `test_context_controls_use_realistic_pairs`, `test_pilot_folio_is_covered` |
| 7 | Accept progress and classify extra answers as technical failures. | `test_json_progress_and_two_answers` |
| 8 | Match page, line third and preceding sign without fallback. | `test_thirds_and_sign_are_required_for_matching` |
| 9 | Replay pilot results and limit second attempts to missed tests. | `test_swapped_pilot_replayed`, `test_second_pilot_retries_only_live_width`, `test_reader_second_attempt_before_main` |
| 10 | Accumulate original arm losses separately from partner exclusions. | `test_cumulative_case_loss_across_all_stages` |
| 11 | Distinguish missing evidence, skips, abstentions and wrong marks. | `test_reader_lost_skipped_wrong_and_precision_alone`, `test_grade_transport_loss_and_abstentions` |
| 12 | Use Route G signs and word boundaries. | `test_route_g_single_y_does_not_reach_next_word` |
| 13 | Cite dated reports, shorten the live contract and archive the mask. | `test_contract_sources_and_history` |
| 14 | Identify incomplete thread scans in the log. | `test_partial_thread_scan_warns` |
| 15 | Calculate the call budget before making images. | `test_call_budget_before_render` |
| 16 | Split touched preparation and scoring functions. Rehearse with both transcriptions. | `test_dry_run_real_transcriptions`, `test_closed_rehearsal` |
| Reader notes | Report duplicates, agreement by band count, selection warnings and retained power. | `test_separate_duplicate_and_unmapped_marks_by_density`, `test_join_selection_and_retained_power`, `test_join_warning_is_strict` |

# Phase 6, Route D1: inventory and calibration

The repair was reviewed on 2026-12-17 by a fresh Codex session and two Claude lenses: GO. Both models qualify on calibration set b. Both mask rounds are scored.
**Phase 7 uses only the 116 crops under "usable" in usable_crops.json, in 480-pixel cells.** Keep usable_map.json
and visual_exclusions.json outside every matcher folder and prompt. They give sources and review evidence.

**Opinion of Astra (a fresh session that did not build the repair):** it looked at all 116 kept crops and found no
calibration drawing that it could recognise and no second subject. It got the same counts and scores from the stored
files. Astra also built the repair, so this is a repeat and no outside opinion.

## Boxes (boxes.json)

- 109 open photos: 95 herbal, 7 pharma, 6 zodiac, and 1 fold-out with pharma and herbal pages. All have boxes.
- Trial (measures.json): 3 photos were sent one by one, 4 photos two in a call, and the same 4 photos four in a call.
  The drawing counts by kind were the same for each photo in each mode. After a margin of 0.6% of the height, 96.85%
  to 100% of the writing area of one run lay inside that of another. 4 photos a call were used.
- Boxes: 140 pharma plant parts, 30 jars, 239 zodiac figures, 102 herbal plants (102 roots, 276 leaves, 226 flowers).
- Check by count: the 10 zodiac pages have 239 label lines (@Lz). The pharma pages with a photo have 143 plant label
  lines (@Lf); f102r1 and f102r2 (3 more) have no photo in the open view.
- Pages with fewer boxes than label lines: plant parts on f99r (27 boxes, 30 lines) and f99v (20, 21); jars on f102v1
  and f102v2 together (4, 5) and on the fold-out f88v/f89r (10, 11); figures on f70v (44, 45); the label on f11v (0, 1).
- Groups of pages with more: plant parts on the fold-out f88v/f89r (36, 35); figures on the photo of f71v and f72r
  (90, 89). So equal totals do not prove that each label line has its drawing.

## Masks and crops (crop_map.json; the pictures are not committed)

- 1,115 crops, 481 of them of a kind that phase 7 may use. Every box that Astra gave is painted
  over. Writing that Astra did not box is tested only by the mask check.
- The masks hide part of the drawing, because the writing stands close to it. Median hidden share
  (measures.json): herbal plants 16%, pharma parts 29%, zodiac figures 51%. 61 of the 239 figures and 2 of the 140
  plant parts are hidden by more than 60%. They are left out of usable_crops.json.

## Mask check by Fable (mask-1-plan.json, repaint-plan.json)

- Round 1, all 481 crops: Fable found 10 of 10 planted crops (8 are needed). It flagged 197 real crops and cleared 284.
- I looked at 12 flagged crops, 4 of each kind, chosen by seed. **5 flags are right, 6 show no writing that I can see,
  and 1 is unclear.** Right: 2c7a207e1e43, fdd0b9597059 and ed73111fa153 (a small rest of a glyph beside a patch),
  0d9b31eb5122 and 7d3e1fda26b9 (faint writing of the other side of the leaf shows through). Unclear: 3d331e40ef33.
  Not seen: eb7ae11c1b97, 2ae85ddfa49d, 8eda55fa8a70, 53156995c649, 9f9511c47813, 2230db9074f4. I am a Claude model
  like the checker, so this is not an independent opinion. The prompt told the checker to say "writing" when in doubt.
- Round 2: 100 of the flagged crops are in the calibration or are hidden by more than 60%, so phase 7 cannot use them.
  Astra looked again at the other 97, and the writing that it boxed is painted too. A crop that is flagged again is
  dropped.
- **Astra found writing in only 20 of the 97 (32 boxes; 15 figures, 5 plants).** 21 pictures changed, and 76
  are the same as in round 1. Of the 12 that I looked at, 5 were among the 97, and Astra boxed nothing in any of them. I
  had called 3 of these 5 flags right.
- Rule, set before any reply of round 2 was read: a crop that round 1 flagged and whose picture did not change is
  dropped, whatever round 2 says. A second answer about the same picture is no repair.
- Round 2: Fable found 10 of 10 planted crops. Of the 21 changed crops it cleared 8 (7 figures, 1 plant) and flagged 13.
  Of the 76 unchanged ones it flagged 65 again and cleared 11. The rule drops these 11 too.
- One of the ten planted crops of round 1 shows a red block, because its ink was taken from a painted jar. It is easy to
  see without any glyph. Without it, Fable found 9 of 9. Round 2 refuses such ink.
- Limits. The planted ink is strong, and real misses can be faint, so 10 of 10 is no detection rate for faint writing.
  In round 1 the planted glyphs stood on crops taken at random, so a hit could also come from other writing left on that
  crop. In round 2 they stand on crops that round 1 cleared. The mask-check ceilings in most_pixels_checked are
  600 pixels for a part or figure and 1,400 for a plant. **For matching, fit each picture inside a 480 by 480 pixel
  cell**, preserving its proportions. Calibration used these cells and scaled the rotated pictures to 60% to 97%
  of the cell width on their longer side. The saved crop files can be larger.
- Crops of the kinds root, leaf, flower and jar were not checked. They are never cleared.

## Crops for phase 7 (usable_crops.json)

| Kind | Original | Inspected | Usable | Possible label line on any candidate page | Page certain | Of those, with a label at most | Page unresolved |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pharma part | 140 | 51 | 23 | 23 | 10 | 10 | 13 |
| Zodiac figure | 239 | 85 | 66 | 66 | 10 | 10 | 56 |
| Herbal plant | 102 | 27 | 27 | 3 | 24 | 3 | 3 |
| **Total** | **481** | **163** | **116** | **92** | **44** | **23** | **72** |

Of the 116 crops, 92 have at least one line of the right type on a possible page. This includes 69 crops whose page
is unresolved. A page is certain when the photo can show only one page of that section. For the 44 crops with
certain pages, take the smaller of the crop count and the line count on each page. This gives at most 23 labelled
objects. No label was joined to a drawing. The counts use the existing line numbers and totals without label text.

**365 crops are excluded.** The first filters removed 318. Their reasons overlap. They include writing seen in the
last round (178), a calibration crop ID (169), no change after a round 1 flag (76), over 60% hidden (63), sharing
at least half of the smaller box with a calibration drawing (7), another crop of the same object
was selected before visual review (6), an exposed writing box (6) and several drawings by the box test (2).

**Visual rule.** At 480 pixels per cell, exclude a crop if a matcher could reasonably choose a neighbouring subject
or recognise a drawing from a practice trial. Keep a fragment only if it gives neither cue.

For this repair, Codex inspected all 163 masked crops with the longer side fitted to the cell. The open photos were
unavailable here, so the check used the saved renders and all 120 saved practice cards. Their hashes matched the
manifests. The dimensions in the Yale manifest reproduced all 1,115 crop rectangles. Replaying the cuts for all
600 practice cells located every overlap between a padded crop and a practice window on the same photo.
For 70 crops this gave 284 comparisons with 199 distinct cells, using the actual rotated and masked cards. The other
93 crops shared no source pixels with a card. The file visual_exclusions.json records a decision and reason for
each crop, the cells checked and examples for each recognisable practice detail.

The visual check removed 47 more crops (28 parts and 19 figures). Of these, 23 show recognisable practice detail
and 39 show a second possible subject. **15 meet both conditions.** For example, d03fb8b726c3 shows a fan of roots
from practice, and b9281172ba4f shows two faces and upper bodies. No substitute crop was promoted.

**Visual limit.** A clipped tip, arc or stroke can remain. This was one visual judgment at the stated size. The
program that replayed the practice cells is not stored; a second Codex session got the same counts.
It can miss a cue, especially in a smaller gap between masks. The overlap check cannot find another photograph of
the same drawing. The separate repeat check below covers only nearby photos.

- **Writing.** Each writing box of either round is tested against each crop of its photo. A crop that shows one pixel of
  such a box unpainted is dropped (8e8ef6514f83, 2980481f65f9). Limit: Fable gave flags and no boxes, so writing that
  only Fable saw in a crop cannot be located in the crop beside it.
- **Calibration.** The first filter drops a crop that shares at least half of the smaller drawing box with a
  calibration crop (b025abb9556a, f63404db17a7). Padding and smaller overlaps are reasons to check the render too.
- **Identity.** The same half makes two crops one object. The smallest box goes on to the remaining checks.
  For all six discarded duplicates, the selected crop later failed visual review too. 50 pairs on the same photo share
  0.3 or more of the smaller drawing box. I chose the half after I had looked at 32 of them: the pairs with at least
  one crop that is no calibration crop, passed the mask check and the limit of the hidden area, and had changed if it
  was flagged. Real repeats stood at 0.9 or more. From 0.5 to 0.74
  most pairs are neighbours, so the rule loses some good crops. A crop that holds half or more of each of two drawings
  is a composite and is dropped (21455748489b).
- **The same drawing on two photos (twice.json).** The repair uses the saved comparison of each of the 163 crops
  with the photos up to two places away. None reaches 0.9 of its own control (highest 0.83). I looked at the 12 highest
  matches: page edges, a hole, jars and other drawings, and no repeat. I set the 0.9 after I had seen the values. The
  control is the same photo, turned and made smaller, so a page that lies bent on the second photo could give less.
- **The page list of two photos does not fit.** Photos 165 and 166 show three different plants, but
  data/image_pages.csv gives them only f90r1 and f90r2. So usable_map.json gives all four pages of f90 as possible for
  the plants on photos 165, 166 and 167. The owner of the data file must correct it.

## Calibration (calibration-plan.json, calibration-b-plan.json)

| Model | Set | Matches found | False numbers | Precision | Recall |
|---|---|---|---|---|---|
| Astra | a, easy screen | 20 of 20 | 0 of 60 | 1.00 | 1.00 |
| Astra | b, decides | 20 of 20 | 0 of 60 | 1.00 | 1.00 |
| Fable | a, easy screen | not scored | - | - | - |
| Fable | b, decides | 20 of 20 | 0 of 60 | 1.00 | 1.00 |

**Both models qualify on set b.** In set a, both cuts of a match show the same patches of paint, so the patches alone
can
give the answer. In set b each cut has extra patches of its own over 15% to 30% of it, and 40 of the 80 near misses
come from the same photo. The others come from photos with a similar paint colour.

Limits: both models reached the top score, so set b does not rank them and does not show where they fail. In a match,
both pictures are cuts of one photo. Phase 7 asks whether two separate drawings show the same plant. That is harder, and
this score does not measure it. The two sets use 169 distinct crop IDs in all. Set b uses 128 of those IDs.
All 169 IDs are excluded from phase 7. Several IDs can show parts of one drawing.

## Counts before any matching (counts.json)

The two tables below describe the inventory before crop exclusions. The for_matching section of counts.json
and the counts in usable_map.json give the remaining objects by kind and page.

First table: label lines of the transliteration. No drawing is checked against them. "146 x 97" means 146 label lines
times 97 herbal pages.

| Kind | Label lines | Pages (blocks) | Possible pairs | Permutations in blocks (log10) |
|---|---|---|---|---|
| Pharma part with herbal page (146 x 97) | 146 | 12 | 14,162 | 119.6 |
| Pharma part with part on another page | 146 | 12 | 9,398 | 119.6 |
| Pharma jars on two pages | 40 | 12 | 728 | 12.2 |
| Zodiac figures on two pages | 239 | 10 | 25,440 | 241.5 |

Second table: only pages with a photo, and no more objects than boxes. Which label belongs to which box is not settled.
On 5 single herbal pages (f27r, f40v, f42r, f43v, f87v) there are two plants, and on the fold-out f89v/f90r three on two
herbal pages. So a herbal page is not always one plant.

| Kind | Objects at most | Pages (blocks) | Possible pairs | Permutations in blocks (log10) |
|---|---|---|---|---|
| Pharma part with herbal page (139 x 97) | 139 | 10 | 13,483 | 113.6 |
| Pharma part with part on another page | 139 | 10 | 8,509 | 113.6 |
| Pharma jars on two pages | 30 | 10 | 402 | 8.2 |
| Zodiac figures on two pages | 238 | 10 | 25,231 | 240.1 |

- Two matched objects in the largest pharma or zodiac block already allow 100 assignments. For jars, 4 matched objects
  give 120 assignments in either of the two blocks of five label lines of the first table. With boxes, the largest jar block has 4
  objects and at most 24 assignments, so no single jar block reaches 100.
- **The herbal pages have 6 label lines in all.** So a match of a pharma part with a herbal plant gives, with at
  most a few exceptions, a label on one side only, and the label similarity of SPEC section 6 is not defined for it. Two
  pharma parts that match the same
  plant, and zodiac figures, do give two labels. Phase 7 must settle this before labels are joined.

## Space audit (spaces.json), descriptive

40 lines of open herbal pages, chosen by hash. Astra measured all gaps and was not told which spaces are uncertain.
Gap width over the height of the small letters, median (quartiles):

| Gap | All 40 lines | 37 lines that pass a check by code |
|---|---|---|
| Certain space | 1.38 (1.00 to 1.77), n = 245 | 1.44 (1.09 to 1.82), n = 225 |
| Uncertain space | 0.67 (0.46 to 0.79), n = 31 | 0.71 (0.55 to 0.81), n = 27 |
| Widest gap inside a word | 0.41 (0.30 to 0.53), n = 120 | 0.41 (0.33 to 0.55), n = 111 |
| Gap over a drawing | 9.29, n = 23 | 9.53, n = 21 |

The check asks for less than half of the ink in the gaps, and a usual letter height. These 3 lines fail it:
f55v.3, f1v.5, f5r.6. Limits: the model saw the words
split at both kinds of space, so it knew where to look. The inner gap is the widest of its word, not a typical one.
Gaps of one line are not independent, so no test is given.

## Calls (calls.jsonl)

- **Astra:** 84 Astra calls passed schema and audit at the first attempt (53 of the first round of work, 6 of set b, 25
  of
  the second look). Before them, 12 records (6 runs named trial-*, two attempts each) failed with the stored error "The
  'gpt-6.3-astra' model is not supported when using Codex with a
  ChatGPT account." The same 6 were run again as trialb-* and passed. In the session I saw that the first Codex on the
  path was version 0.160.0 and that the launcher in use now is 0.172.0; these numbers are not stored in the records.
- **Fable, used:** 18 calls (6 of set b, 9 of mask round 1, 3 of mask round 2) passed schema and audit, and each file
  was opened (fable-reads.json). A Read must succeed and report an image. If the record lacks result metadata,
  the result itself must carry image data. A text-only reply such as "Image omitted" gives no credit. Rechecking
  all 18 transcripts with this rule left all 286 files and all scores unchanged. This does not show at what size
  the model saw a picture. A result that carries metadata of an image is trusted; its content is not looked at.
- **Fable, not used:** 15 earlier calls (fable-calibration-1 to 6, fable-mask-01 to 09) are recorded as failed audit,
  with
  the hashes of their transcripts. The agents read their files in loops inside a REPL script, and the audit took words
  of
  the loop, such as "const" and ".png", for paths outside the folder. I saw no look outside the folder. No score, flag
  or choice of a crop comes from them. Set a was not run again for Fable.
- **Open point for the owner of phase 1:** the allow-list mode of arena/audit.py gives such false alarms on loop code in
  REPL calls. The file was not changed here. The new prompts list the full path of each file instead.

## Limits of the program

- The building of the calibration keeps 47 masked photos in memory, 1.73 GB. With ten times the photos it would need
  about 17 GB, so it must then work photo by photo.
- The phase reads data/image_pages.csv and adds routes/d/__init__.py. Neither is in the phase table of the plan.

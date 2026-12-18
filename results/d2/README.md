# Route D2. Do drawings that match carry similar labels?

Step A fixes the choices below before either session sees a crop. This is exploratory. It has no arena status.
The contract is section 2 of SPEC amendment 1, version 4. Use the replacement Phase 7 in PLAN amendment 1.
The opinion of the other model is pending. No drawing match enters this plan.

**Both measures must stop at “too few pairs” with this map.** The two lists and their intersection still matter.
All 1,802 figure pairs have at least one unclear object. Of 621 part–plant pairs, 599 have an unclear object.
The other 22 have the same part and 21 distinct target pages. Even if both groups form, only one assignment exists.
These are bounds before any votes.

## Private places

Use only the 116 entries under `usable` in D1. Keep the object ID from `usable_map.json`.
Each object has one crop. Keys in the lists, pairs and blocks are crop IDs.
The program checks the page candidates against the open sheet list, the photo table and ZL3b.
It keeps each possible page when the page is uncertain. It leaves the page, hand and locus null where unknown.
A sign is enough to offer a pair. It cannot settle a text page.

| Kind | Labelled | No label | Unclear | Evidence |
|---|---:|---:|---:|---|
| Figure | 10 | 0 | 56 | 10 clock positions on f71r. 56 have several possible pages. |
| Part | 1 | 0 | 22 | One isolated part. 13 have several possible pages. 9 have no unique locus position. |
| Plant | 1 | 21 | 5 | One enclosed label. 21 plants on 20 pages have no L locus. Two share f40v. 3 photos conflict. 2 positions are unclear. |

- Take the page only when D1 gives one possible page of that section. Keep photos 165–167 unclear in all cases.
  The f90 photo table conflicts with the open inventory. Never infer a page from the masked crop.
- On f71r, the two Lz sequences start at @. Their 10 and 5 clock tags agree with the outer and inner rings
  of all 15 figure boxes in D1 `boxes.json`. Scale the full figure bounds to a unit square. Use the box centres.
  The inner radii are below 0.33. The others are above it. Use a clock tag within 0.6 hours in the same ring.
  Require a single choice per figure and all 15 different loci. Only 10 of the 15 are in the usable list.
  The tie rests on the clock tags and the ring. There is no outside check.
  The figure closest to the limit is f71r.14. Its gap is 0.592 h against a limit of 0.6 h.
- On f99r, the tie to f99r.46 rests on the kind and order of the loci. Lc marks the jar and Lf the part.
  The last Lc starts the bottom group. Only one Lf follows it, and only one part lies beside that jar.
  One label box has its centre in that part. No coordinates tie the locus to that box.
  The other kept parts on f99r (6) and f99v (3) share rows with
  other parts. The Lf numbers have no box coordinates. Neither matching counts nor an assumed order settles them.
- On f41v the only plant encloses the only label box. The only L locus is f41v.1 (Lp).
  On f17r and f65r, two label boxes compete with one L locus each. Keep both plants unclear.
  Unclear objects can be matched but cannot enter either measure. A known plant without a label can enter M2.
- Page hand comes from $H. For M2, 23 known herbal pages give 1,853 clean P words and 15 with a question mark.
  Count each page once. The empty page f65r is also unclear.
  The 21 eligible pages have 1,779 clean words and 14 with a question mark.
  No mapped source label has a question mark or fails the applicable length limit.

## Which figures can be compared

The centres of the open rings identify the signs. I checked the ten panel images for the three
`boxes-zodiac-by4` calls against D1 `calls.jsonl`. The panel spans are in D1 `plan-all.json`.
The working images are local. The box positions and the call hashes are in git.
On a photo with more than one sign, the cuts below lie between rings. Each kept box lies wholly on one side of each cut.
The horizontal coordinate is a fraction of the full photo width, from the left.

| Photo | Sign by position | Kept figures |
|---|---|---:|
| 128 | Fish | 11 |
| 129 and 130 | Ram on both | 5 + 10 |
| 131 | Both bull rings left of 0.47, twins to 0.68, crab beyond | 17 + 6 + 5 |
| 132 | Lion left of 0.58, maiden beyond | 6 + 2 |
| 133 | Scales | 4 |

Take all unordered pairs on distinct signs. Omit the 343 same-sign pairs from 2,145.
For M2, take every one of the 23 parts with every one of the 27 plants. Put the part on the left.
Never send the map, offers, manifests, these notes or a transcript to a matcher.

## Packets and replies

Run from the worktree root in PowerShell. Python 3.11.5, Pillow 13.0.0 and NumPy 2.4.6 were used here.
The packet root lies outside the repository. The variable VOYNICH_PACKETS names it.
The two independent packet seeds are 71031 (m1) and 71047 (m2). Use Python Random.
The draw seed is 71059. The planting and simulation seed is 71069. No seed depends on a reply.

The two preparation commands are `& $py -m routes.d.match map` and then `& $py -m routes.d.match packets`.
The former writes `map.json` and `offered.json`. The latter needs this file and the exact masked PNGs in
`results/d1/crops`. It writes the two new packet folders and `m1.json` and `m2.json` here.
Do not repeat them over existing files. The manifests hold random aliases, cell order, allowed replies and SHA-256
for every prompt and image. Verify the D1 hash before sizing a crop. Fit its long side to 480 pixels.
Keep the aspect ratio. Use the D1 card renderer, with no new masking, colour change or turn.
Only new RGB cards and numbered prompts enter the packets. Each card holds five cells. A dash means a spare cell.

Each matcher gets four separate calls. Each call gets ten cards in the order below.
For each prefix use suffixes `-01.png` through `-10.png` in order. All paths are relative to the packet root.

| Prompt | Card prefix | Pairs |
|---|---|---:|
| m1/prompt-01.txt | m1/JFTLQX | 596 |
| m1/prompt-02.txt | m1/BEKCSH | 591 |
| m1/prompt-03.txt | m1/FXXTPS | 615 |
| m1/prompt-04.txt | m1/QCRYJX | 621 |
| m2/prompt-01.txt | m2/RXDVVD | 591 |
| m2/prompt-02.txt | m2/XZGWBK | 615 |
| m2/prompt-03.txt | m2/AUJBKZ | 596 |
| m2/prompt-04.txt | m2/ZHHBMA | 621 |

Split whole signs across three sets. Put larger signs in the smallest set available. Shuffle ties, sets, rows and cells.
For sets A, B, C, ask A against B, B against C, C against A. In each call also compare different rows within X.
Each row holds one sign. No pair is repeated. The last call compares all parts with all plants.
That fits 50 cells. The code checks all 2,423 offers against each packet.
Look for the same drawing or specific shared features. For figures, compare pose, garment, headgear, tub
and what is held. A star alone is too little. A wrong choice is worse than no match.
The calibration used cuts of one drawing.
It did not measure skill at matching types across drawings.

If any cell with a drawing is unseen or any comparison is unfinished, return only `{"complete":false}`.
This fails the attempt. It supplies no votes. Otherwise return one JSON object without a code fence.
Give `rows` and then `complete` set to true. Each X code must appear once, in the given order.
Each entry has `x` and `matches`. Use `[]` for “compared, and no confident match”.
A Y may recur for different X codes. Never give a Y twice for one X.
For figures, never take a Y from the X code's own row or an earlier row.
Extra fields, missing rows, unknown codes and pairs outside the offers fail. Two answers in a turn also fail.
Ordinary progress messages may come before the answer. A progress message that starts with `{` or contains
a reply field (`"rows":`, `"matches":` or `"complete":`) counts as a possible answer, even in an example.

Count pairs only after both sessions pass. A pair named by both is a match. A pair named by one is in neither group.
A non-match is an offered pair named by neither session. This does not mean the drawings were judged different.

## Fixed calculations

- Use ZL3b and `Line.words(comma="join")`. Concatenate label words. Drop the entire label if empty or if it
  contains `?`. For paragraphs use all P loci, with drawing gaps split. Drop individual words containing `?`.
  Count glyphs as EVA characters after cleaning. Remove braces and count the characters inside them.
  Use unit Levenshtein costs.
- M1 compares two figure labels. Use one minus distance divided by the longer length.
  M2 scores one for any whole paragraph word on the target page within distance one of the part label. Else score zero.
  Omit part labels below four glyphs and pages with no usable P word. Never compare the plant label.
  Give each omitted pair one reason in order of one vote, unclear object, absent or invalid source label, empty target.
  The map counts object and word losses separately. Keep all exclusions fixed during the draws.
- Take the match mean minus the non-match mean. Each included pair has one vote in its group mean.
  Use the distinct source objects in the two groups together. A repeated object moves once.
  Shuffle within page. Pool pages with one tested source by section and hand. A pool of one stays fixed.
  Keep pairs and target pages fixed. Multiply the block factorials, dividing out factorials of equal label counts
  within each block. The empty product is one. Omit empty groups, fewer than 100 distinct assignments or constant draws.
- Give the null mean whenever both groups have pairs, even below 100 assignments.
  With one assignment it equals the observed difference. Otherwise use 9,999 independent shuffles with replacement.
  Use NumPy default_rng with [seed, 0] for M1 and [seed, 1] for M2. Use population SD.
  Integer score totals allow exact comparison of standardised values including ties.
  For each draw take the larger standardised value among measures kept. Count values at least as large as the
  observed standardised value. Add one and divide by 10,000. This is one-sided.
  An omitted measure gets no p. If neither remains, report “too few pairs”.
  A corrected p at most 0.05 calls for a repeat. Size may be inflated. Otherwise report “not found” beside power.
- Power uses the same eligible pairs, blocks and exclusions. Exclude every tested source and target sheet from
  the donors. Draw one clean L locus uniformly with replacement per source object. For parts require four glyphs.
  Take a whole list of clean P words per distinct target page, sampled uniformly with replacement from other open
  pages on sheets outside the label pool. Keep repeated targets together. No manuscript pair supplies its own data.
- At each of 0, 10, 25 and 50 percent, run 200 joint simulations. Round the wanted copy count to nearest, halves up.
  For M1 shuffle the edges and seek disjoint pairs up to the target. Use the largest feasible count below it if needed.
  The search can take exponential time when the target cannot be reached. It repeats in each simulation.
  This map has no eligible M1 pairs. Before using a larger map, check the cost or use a maximum matching algorithm.
  Choose the direction by coin toss. For M2 sample matches without replacement and append each copy as a word.
  Leave each part label unchanged. Independently with probability one half, replace one uniformly chosen character
  of the copy by a different uniform character from the donor labels. Recompute assignments, draws and correction
  in each simulation using a fresh 63-bit seed from the power stream.
  Give the least, mean and most copies and shares reached over all 200 runs. Include runs with zero copies.
  Mark the share “not possible” if there are no matches or a positive target gave no copies in any run.
  With matches, the 0% target gives a share of zero. Count corrected p at most 0.05 and untestable runs separately.
  The zero row measures false alarms. An untestable run is never a negative finding.

## Step B in order

Use the same root and Python shown below. Run one command at a time. In PowerShell, check `$LASTEXITCODE`
after each Python or Git command. Continue only if it is zero. Keep all attempts.
Phase review, the Step A commits and the repairs in `log.txt` must be in place. Keep the configured Git author.
Do not give either matcher a project session. Use the calls below. They run in sequence.

1. The jobs need the two intact packet folders, committed map, offers, code, notes and manifests.
   Each job copies just its ten cards to a fresh `jobs/d2-mN-NN` folder under the packet root.
   It sends the recorded prompt and ordered attachments to Astra. Calls have separate threads.
   The program writes `calls.jsonl` and the per-attempt request, transcript, reply and stderr here.
   D2 runs its own attempt loop instead of arena's so it can check the whole turn before logging success
   and use only the remaining attempt after a restart.
   The call and the later audit use the same reply check. An invalid reply gets one retry in a fresh thread.
   If a call never starts or fails after a complete answer, the session is void. Do not retry.
   A failed audit or a second failed reply stops the run at once. The session is void.
   Both a restart and the start of m2 stop on a void session. The run owner decides what happens next.
   Never replace a reply by hand.

   If the process stops between attempts, keep the job folder, log and every attempt file.
   Run the same `call` command again. It checks the saved evidence before moving on.
   It skips a verified success and uses only attempt 2 after a logged failed reply on attempt 1.
   If an attempt left files without a log entry, stop and leave them for the owner.
   If a crash left an empty job folder before any attempt, only the run owner removes that empty folder.

```powershell
$py = 'python'   # of the project's environment
$env:VOYNICH_PACKETS = '<packet root>'
& $py -m routes.d.match call m1
& $py -m routes.d.match call m2
```

2. Keep the per-call folders. The audit needs those, both packets and all call evidence.
   It checks the allow-list, no tool use, one fresh turn, hashes, attachment order and replies.
   It writes `matches-m1.json` and `matches-m2.json` only after both sessions pass.
   Freeze checks them again. It writes `pre_join.json` with SHA-256 for the map, offers, both lists, seed,
   planting program, code, notes, manifests and call log. Commit the evidence and lock together.

```powershell
& $py -m routes.d.match audit
& $py -m routes.d.match freeze
git add -- results/d2
git commit -m 'Freeze both audited drawing lists before the label test' -m 'Built by Astra (gpt-6.3-astra)' -- results/d2
```

3. Power needs the committed lock, frozen inputs and open text. It writes `power.json` with the lock hash,
   donor counts and eight rows. Commit that record before the real test.

```powershell
& $py -m routes.d.match power
git add -- results/d2/power.json
git commit -m 'Record power on the frozen pairs' -m 'Built by Astra (gpt-6.3-astra)' -- results/d2/power.json
```

4. Run the join once. It checks the lock, current hashes and committed power record.
   It creates `join-start.json` exclusively, then writes `test.json` and `findings.md`.
   A stopped run keeps the start record. Do not remove it to run again.

```powershell
& $py -m routes.d.match join
& $py -m ruff check .
& $py -m mypy arena
& $py -m pytest -q routes/d
git add -- results/d2
git commit -m 'Record the single D2 label test and match list' -m 'Built by Astra (gpt-6.3-astra)' -- results/d2
```

Keep the result local for review. The audit checks the recorded activity. It cannot verify what details the model saw.

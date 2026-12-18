# Log

Started 02:15 local. Only the assigned solving folder, offline. README governs
the two single-threaded process limit and submission layout. Deadline for this
attempt is before 03:35. All times local. Control answers are reserved for the
kit judge. No fitting to evaluation data. I will separate a structural test
from a decipherment and require the latter to read controls under 2.2 and
reject negatives.

## H1. Short groups with free spaces

Try to infer the groups without any language information from repeated local
strings and forced breaks at line ends, then solve a many-to-one substitution
on groups. Compare hard words and single symbols. Test on made texts first.
Use arena/controls/ciphers.py for the hypothesis, kit.py and arena/judge/rule.py
for the test. A competing explanation is that the groups reflect the writer's
spelling habits. Even strong compression will not decide that.

## H2. Picture names and classes

Inspect the mapped images for unambiguous labels, repeated objects, and
possible sets of names. Calibrate tests on planted associations and shuffled
matches before treating a match as evidence. No automatic plant identifications.

### H1 pilot, 02:20

Implemented segments.py (expectation maximization over 1 to 3 glyph spans
within lines, then minimum cost cutting) and letterfit.py (48 simultaneous
annealed chains on two-letter counts, then coordinate ascent on the full
letter model with output entropy). No supplied control key or plaintext is
given to either. In the free Latin control, the fit went from 183 groups with
more than five uses to 39 at iteration 3. A conflict statistic sums, for
each group, the smaller of its count and the total count of its longer
extensions, divided by total groups used. In the pilot, free and hard
verbose controls had 0 conflict, a free shuffled twin 0.0004, Markov 0.354,
copying 0.377, scrambled 0.366. Group structure alone cannot detect meaning.

Latin A, seed 7, no noise, solver seed 19. The judge read free, hard, simple
and homophonic controls with zero edit error. Their 2.2 margins were +1.159,
+1.278, +1.260, +1.292 bits per letter. The free solver triggered 2.1 on
**all four** negatives. Under 2.2 none passed (twin −2.674, Markov −1.509,
copying −2.032, scrambled −2.177). See logs/trials.txt. Keep this solver,
replicate on other languages and layouts. Run a multi-language search on
negatives as well as positives. No 2.1-only reading will count.

### H1 replication, 02:23

batch.py replicate (logs/replicate.jsonl), solver seed 19, one specified
language per run. All eight clean verbose_free tests read under both rules,
layouts B and A, seeds 31 Latin, 32 German, 33 Italian, 34 abbreviated Latin.
Edit shares 0.005–0.083. The closest 2.2 pass was +0.168 for abbreviated
Latin A. All four further noisy cases read, seed 21, Latin A and Italian B at
1% and 3%, edits 0.013–0.113. Different error levels also redraw the cipher
and passage. Do not infer that the higher noise level is easier.

### H2a. Recipe rows, 02:24

I inspected contact sheets of all 74 images, then the individual pictures.
On f99r four red vessels line up vertically beside four bands of drawings,
each with text below. f99v has a similar layout. f88r and the f88v–89r fold
show both roots and leaves. f102v has a row of detached blades above a text.
The two adjacent okeody labels on the top of f102v1 sit by differently
shaped roots. Above the person-and-water pictures on f77r I see two figures
at the ends of a pipe, five internal openings, six labels between openings,
and two outer labels. I see no securely identified zodiac or month series.

Tested a concrete recipe prediction in labeltest.py. Use nine pages with
at least two illustrated bands followed by paragraphs. Take each block of
labels followed by its P lines, omit final bands lacking text. Split on
spaces, omit label tokens shorter than three or containing ?. Randomize
paragraph assignments within each page, with exact convolution. On simple
Latin made text (seed 78), planting one repeated label per block gave 38
exact hits vs 22.75 expected (p=0.000006), unplanted 18 vs 14.5 (p=0.125).
The unplanted three-letter prefix test itself gave p=0.017, a warning.

In 24 blocks, 147 label tokens and 1,253 paragraph words, only 3 exact hits
vs 4.75 expected (one-sided p=0.898): f99v doldam, f88r okol, f89v2 Seol.
The 24 eligible jar tokens did not match anywhere on their own pages in
these paragraphs. Prefix hits 36 vs 37.75, edit distance at most one 31 vs
28.17 (p=0.213), label as substring 9 vs 10.67. Drop frequent literal
repetition of captions as ingredients. The test has limited power for
inflection, different names or codes. It does not rule out recipes.

### H1, full four-language search, 02:27

In logs/multi.jsonl the search chose the correct language and read all
three Latin positives (free B, hard A, one-glyph homophonic B) under both
rules. Each mode was tried against four negatives. 2.1 fired 12/12 times
and 2.2 fired 0/12. These are 12 tests, not 12 independent texts, as the
two B searches use the same negatives. All twins in this batch use the
free cipher. Eight additional free controls, known language, seeds 61–64
on A and B, all read (logs/more.jsonl). Each method has shown sensitivity
on the generator, not guaranteed sensitivity on a historical hand.

I ran all three modes and four models separately on A and B. Fitting
diagnostics only, never a judged score. All 24 fitted language margins
against independent outputs were negative even in sample. Best A −0.365
(one sign, abbreviated Latin), B −0.286 (free, abbreviated Latin).
The free cuts had conflict 0.336 A and 0.282 B, much like the Markov
negative and unlike the random prefix codes. Logs/actual.jsonl and local
fit files record the search. Drop these keys. A low-scoring local optimum
is not a mathematical exclusion.

### H3. Are spaces inserted independently of their surroundings?

spacing.py trains only on other sheets. Predict whether there is a space
from the two bordering signs with four pooled pseudo-observations. Compare
with a constant rate. Use lines with four or more words, leaving at least
four glyphs on each side. Test controls first, Latin seed 84. Gains in
bits per candidate gap for free controls A/B −0.008/−0.009, hard verbose
+0.127/+0.113, simple +0.229/+0.229. A/B manuscript +0.547/+0.570 on
18,768/15,443 gaps (93.5%/94.8% accuracy vs majority 77.3%/79.2%).
Shuffling lengths within lines erased the gain (−0.006/−0.007).
Free segment boundaries cross only 6.7/8.6% of spaces but 60.9/64.3%
of inner gaps in A/B. Free controls cross about 58% of either. Crucially
Markov gives +0.533/+0.571 and copying +0.427/+0.497. This is evidence
about placement of spaces only. Reject independent cuts of the supplied
kind, retain structured cuts or real word breaks. See logs/spacing.txt.

### H2b. Three arches and two streams, 02:35

Photo 151_82v, a multicolored arch at the top with otedal beside the
right end (.4), then two green and blue arches over the pool, with otedol
and oteedy just inside (.47–48). Photo 150_82r, the two falling streams
in the lower band beside darol and darary (.35, .38). These are tentative
associations from position. The four surrounding women in the upper tier
of this band are next to okor, okal, okaldy, okairady. On f82v only 7/364
triples of labels have as much total shared prefix as the arches. On f82r
4/15 pairs in the tier match or beat the streams. Post hoc choices,
adjacency and shared initial forms make these descriptive ranks only.

arches.py tests five proposed arc words crossed with five stream words, in
the same spelling each time, 1–3 glyphs per letter, at most three variants
and no unit prefixing another. I stopped the first slow combinatorial run
and reordered constraints, discarding an eight-letter alternative too long
for the drawing. In 30 planted sets each, correct candidate retained/unique
for simple 30/5, homophonic 24/9 (up to four signs there), verbose 30/6.
One shuffled verbose set also admitted a fit. This is a feasibility check,
not a reliable name reader. Relaxing overlap and multiplicity allowed 17/25
combinations on MS labels. With prefix freedom and the limit only two:
unda/aqua and aqua/onda. No exact arcus, iris or arco jointly with a tested
stream term. No solutions in the 7,776 Latin or 1,024 Italian variant tuples
tested. Those lists are finite guesses and include mixed combinations.

extensions.py grants all new groups that respect the fixed prefixes, even
if they conflict with one another. Zero unspellable glyphs for true partial
keys of planted simple and verbose tests. Of the two unda/aqua partitions
the most permissive forces 41 whole words aq and 33 aa, the other leaves
at least 219 of 3,965 B words with a gap. The mixed aqua/onda option also
leaves 219. Drop all as readings. Repeated forms could mark graphic classes
or local copying. They do not determine their sounds.

### H4. Short words as whole-word codes

nomen.py: learn letters from words of length at least five, where the kit
nomenclator cannot use a code. Pick frequent shorter strings with weak
dictionary support. Match to the 100 function words by frequency and the
preceding and following 1–3 letters learned on model_words.txt, using
one-to-one assignment. An initial validation error (codes in free mode)
was corrected to hard mode before judging. Pilot seed 88, Latin A,
Italian B, German A, abbreviated Latin B: all four read under both rules
with 6.1%, 8.8%, 9.6%, 9.5% edit error. Without the codes none read
under 2.2. The four Latin negatives produced 3/4 detections under 2.1,
0/4 under 2.2. See logs/nomen.txt. Repeat before interpreting the MS.

H4 replication seed 911 (nomcheck.py). Across four known languages and
both layouts, 8/8 positive reads under both rules, 5.2–19.1% edit. False
alarms in 32 negative tests, 26 under 2.1, none under 2.2. These are tests,
not necessarily independent negatives. All eight manuscript fitting
margins negative, best −0.193 abbreviated Latin B. Drop this dictionary.

### H5. Two encoded letters per word

pairs.py fits separate distributions of left and right pieces with one
cut per word. Uncovered words fall back to individual signs. Test on my
paired controls made from passages of model_words.txt using unrelated
substitution alphabets at odd and even positions. These are favorable
in-model passages, not blind external works. Initial pooled bigram search
failed all three positives with 68–78% edits. It rewards artificial
alternation of vowels and consonants even when no information is read.
Changing to separate output histograms for each position and initializing
some chains by within-position frequencies read all five new runs (Latin
fixed and variable, variable Italian, German and abbreviated Latin), with
0–2.12% edits under both rules. Mixed-letter pairs plus all four kit
negative types failed 2.2 and passed 2.1 on Latin A. The old and new
results are in logs/pairs.txt and logs/pairs2.txt. The control design
uses craft rules from pairs.make, not a claim about the real script.

### H2c. Can pictures predict a vocabulary item? 02:40

herbal.py: coded six overlapping visible properties by hand on 55 one-page
plant pictures, e.g. blue heads, a red base, and a dominant fan or pad.
These are subjective bins, not plant names. Look for page presence of
each word on at least three pages. Compare largest standardized excess
across all words and all features to 4,999 reshuffles of pictures within
A/B, and separately within sheet. Planting one keyword on each of the
20 blue pages was detected at the minimum p=0.0002 in both tests.
Unplanted Latin, Markov and copying gave maximum-test p=0.981, 0.509,
0.746 within A/B. The aggregate statistic did not even detect the single
planted word, so I do not rely on it. In 289 manuscript words tested the
best pair was dals and red bases, four hits against 0.84 expected, but
after the full search p=0.143 within A/B and 0.224 within sheet. No
credible color word. A single coded name for a single species would
normally escape this test.

H5 follow-up. All ten tests on negatives failed 2.2 (five each in Latin
A and abbreviated Latin B). Best of eight real fits −0.024 abbreviated
Latin A, 446 entries, 85.9% of words paired. B 429 entries, 92.4% paired.
Reserve every third sorted sheet of the supplied solving lines only
(pairedcheck.py). Abbreviated Latin, fit to reserve: A +0.026 to −0.531,
B +0.051 to −0.642. Markov +0.074 to −0.457 and +0.199 to −0.429.
Positive pairs +0.830 to +0.776 and +0.800 to +0.813. The initial
near-threshold results are compatible with overfitting. Drop both keys.

### H6. Does a stem inside a line cause a restart? 02:47

Before scoring I counted words by eye up to plant interruptions in the
mapped images. gaps.tsv records 106 estimated cuts on 90 supplied lines,
14 pages. Some are narrow stems, some cross leaves or flower heads. Line
registration and ambiguous small spaces are sources of error. bridges.py
learns from other sheets of the same text how typical the glyph before
a cut is of a line end, and the next glyph of a line start, relative to
internal positions (smoothed log ratios in bits). Compare their sum with
other spaces on the very same lines. A full break uses the last word and
the next qualifying line's first word on that page, wrapping at the end.

The Markov calibration detected its line reset (+1.555 bits vs ordinary
spaces), not the sham plant gaps (+0.206, page sign p=0.172). Simple
Latin and copying showed no strong reset even at their line ends. MS
full breaks +1.896, plant cuts +0.630 (+0.255 before and +0.375 after).
Whole-page sign-flip two-sided p=0.0125 for the sum. Pair association
across plants was nearly the same as elsewhere on these lines (−0.007
bit difference). Against within-page re-pairing the observed matches
had p=0.026, but even the simple control had p=0.035. Exploratory only.
Keep the partial reset hypothesis. Try to replicate on additional pages
with the combined line-end and line-start score fixed in advance.

H6 replication. The second set of hand counts (gaps2.tsv) has 114
interruptions in 87 lines on 13 different pages. Same procedure as before.
Line edges +2.458 and plant interruptions +0.869 (+0.397 and +0.471,
two-sided page sign p=0.0027). Sham gaps on Latin, Markov, copying
−0.087, −0.188, −0.042. The pair association result did NOT replicate
(p=0.245 against re-pairing). The combined shift is a reproducible
layout association here. Sheet effects and hand segmentation still matter.

matched.py pools both sets, recomputes at 13 sheet clusters, seed 44
controls. Same-line contrast +0.754 bits, sheet sign p=0.00195 (controls
+0.008, −0.007, +0.015). Other-page controls matched to the exact number
of words and gap index +0.611, nearby positions within page +0.677,
immediate neighbors +0.698, single-interruption lines alone +0.931.
Removing the numerical contributions of m/g before and y after leaves
+0.497. Caution: an alternate length-matched test on simple control
also gave p=0.017 with a much smaller +0.061 effect. These are
sensitivity tests and comparisons, not independent replications.

### H7. A restart letter? 02:54

ends.py compares remaining letters under 12 possible prefix or suffix
replacements. Markov body calibration recovered all nine tested ordinary
affixes in first place. For 137 non-singleton y-initial line starts,
stripping y beat keeping it by 2.95 bits on average, but it did so on
Markov too (2.47). At 36 such plant interruptions, keeping y beat
stripping by 2.50 bits. Final m resembled r only weakly (+0.10). Do
not delete every initial y or equate m with r on this evidence.

Exploratory breakdown in ygap.py and crossings.py: y immediately before
one of k,t,p,f at 18/106 and 12/114 interruptions, vs 16/508 and 6/486
other internal spaces on those same lines. Bare k,t,p,f just 2/220 vs
64/994 and 44/177 at actual line starts. Markov y+high at 7/220 vs
37/994. The data suggested these features, so the apparent contrast
needs a prediction. Next count the remaining unambiguous one-page herb
images not used in either set. Freeze y followed by k,t,p,f at internal
gaps as the primary feature, and separately record bare tall initials.
Do not change the first two sets after seeing the result.

### H7 prediction result and limits, 02:57

In the remaining clearly mapped herb images I could place 37 more gaps
on 32 lines of nine pages (gaps3.tsv). I inspected the images and the
transcriptions together, so marking was not blind. y + k/t/p/f occurred
6/37 vs 5/167, one-sided within-line exchange p=0.013, but four hits
on f45v alone. Without it 2/28 vs 5/128, and the third set by itself
does not convince at sheet level (p=0.50 with f45v included). Bare tall
signs 0/37 vs 15/167. The same edge score shift is +0.940 bits vs
+2.486 at full breaks (page p=0.074 for the partial shift).

Pooled descriptive counts in allgaps.py: **36/257 (14.0%) vs 27/1,161
(2.3%)** other spaces on the same 209 lines, and 6/209 at full starts.
Bare k/t/p/f 2/257, 79/1,161 and 50/209 respectively. Markov y+high
8/257 vs 46/1,161. The pooled contrast remains after omitting f45v
(32/248 vs 27/1,122), considering just lines with one interruption
(24/173 vs 18/995), or dropping interruptions next to a line edge
(26/182 vs 21/920). Sheet sign p=0.0010 pooled, exploratory because the
feature was chosen after inspection. Strong reason to distinguish a
restart after a drawing from a full new line. No phonetic value follows.

### H8. Do word pairs recur beyond the known link at spaces?

recurrence.py compares repetitions of consecutive word pairs between
and within sheets to 499 random reassignments of the second word
preserving page and its first sign. The null is a shuffled pair table,
not a reconstructed continuous text. Check sensitivity by cipher family
and false positives first, then vary prefix held fixed and separation.

For A, observed cross-sheet pair collisions vs randomized means: simple
Latin 394/275, code words 500/255, homophonic 1/0.64, verbose hard 6/11.5,
Markov 242/221, copying 18/18.5, scrambled 153/79.5. A manuscript 347/243
(p=0.002) falls to ordinary levels with one intervening word (176/156,
p=0.186). B 261/249 (p=0.29), although without preserving the initial
sign it looks strong at 261/168. Holding two signs fixed still leaves an
A excess (347/263), not B (261/258). Scrambling each word type leaves
phrase identities intact, and the test is insensitive to homophones.
Keep it as a description of local order, drop as a meaning test.
See logs/recurrence.txt. Each pair of occurrences is counted once.

### H9. Silent filler, 03:04

nulls.py considers unused output for up to five units covering at most
8.7% of glyphs. Accept a deletion only if it improves the normalized
letter score against independent output before further refinement.
My positives put a distinct dummy between units with probability 7%
on model passages, ordinary and abbreviated Latin, simple and free.
All four were read under 2.2 (0 to 5.4% edits), as were four unmodified
kit controls. All 20 negative tests failed 2.2 including mixed-letter
versions of the carrier. Deletion was imperfect even on clean texts, so
do not infer that every dropped unit was silent. The 16 manuscript fits
were negative in sample. Best −0.280 abbreviated Latin B, free. No key.
Full details in logs/nulls.txt.

### H10. An exact obstruction for the supplied hard cipher

forced.py: a single-sign word forces that sign to be an entire unit.
It cannot begin any longer unit in a prefix-free code. Strip forced
signs at the left of other words and repeat when only one sign remains.
Use no guessed values. Clean Latin hard control seed 407 forced 2, and
the free control treated correctly forced none. Wrongly imposing word
boundaries on the free control forced all 20, showing why the assumption
matters. Noise, atypical spaces and different alphabets can break the test.

On ASCII alphabetic paragraph words only, A forced 24 singletons, of
which 10 already appear alone. These fixed runs account for at least
84.84% of the glyphs in 5,469 words. B forced 15 (7 already alone),
47.15% in 3,886 words. Both contradict the six-singleton ceiling of the
exact kit family. Requiring three occurrences per step gives 15 and 6
respectively, so the B inference is fragile. No forced singleton in
either paragraph text with free spaces. B including isolated marginal
letters does force 8 even with free spaces. Those nine marks on f76r
may have a separate function. Keep the proof conditional. See logs/forced.txt.

### H11. Fixed-position carriers and direction

carrier.py extracts first, last, middle or both outer signs from words,
or reverses each word or each line. Test the projection-plus-substitution
on planted carriers before use. These projections are diagnostics outside
the normal decoder. Its judge sees projected lines. For kit negatives
only their solving rows are used and resplit. For the manuscript reserve
every third sorted solving sheet; do not judge the manuscript with kit.

All 12 planted transformations (two passages reused six ways) read with
zero edit error under both rules. In 48 projected negative cases, 27
triggered 2.1 and none triggered 2.2. Four were too short for a score.
All 48 manuscript fit and reserved-sheet margins were negative. Best
reserved −0.358 for reversing each B word, abbreviated Latin. Drop.
See logs/carrier.txt and summary_run.py. The tests would miss sporadic
carriers, another order, or positions keyed to a drawing.

### H12. Nine characters down the margin, f76r

On the left of the text I see nine separated marks. In supplied label
order they read sdqsolkrs. Are they copies, counters, or a word written
vertically? With a copied series margin.py recognized nine agreements.
Against the first and last signs of the previous and following lines I
get respectively 0, 1, 1, 0 agreements out of nine, permutation p≥0.379.
There are 2, 2, 3, 3, 3, 4, 3, 5 lines between successive marks, or
25, 26, 35, 33, 34, 46, 35, 60 words. No fixed count. A nine-letter
dictionary pattern alone ranked 19, 29, 12, 11 of 100 sampled words
first in German, Italian, Latin, abbreviated Latin. Reshuffling them
still found matches 66, 64, 85, 89 times. The real pattern admits
10, 1, 12 and 13 words respectively, including infirmati and octonario.

partial.py tests a stricter prediction of a single substitution. For
each candidate, collapse every other letter to one category, then
compare observed pair counts with the model by divergence in bits.
On simple encodings of one model passage per language with each matching
word planted in turn, 36/36 first, including one trivial Italian choice.
Best divergences 0.007–0.045, shuffled minima at least 0.081. These are
favorable examples, with shared material. On f76r the best values were
0.973, 1.092, 1.012, 0.647, and across B paragraphs 0.914, 1.070,
0.962, 0.603. Even the attractive Latin infirmati fits the page very
poorly. Drop the single vertical word in a simple substitution. Other
functions remain open. See logs/partial.txt. This cannot identify a
counting system or a separate marginal alphabet.

### H13. Freeze one practical solver, 03:13

assemble.py writes submission/solver.py. Within each language the default
chooses by the fitting margin under 2.2 across single signs, free and hard
groups, and the nomenclator. audit_auto.py, solver seed 19. All four
languages supplied to the judge, drawn cases 710–719, no tuning on these.
Under 2.2, all six positives read in the correct language. Edits in
percent: free Italian 1.37, simple German 0.08, homophonic Latin 0,
abbreviated Latin nomenclator 9.92, hard verbose Latin 0, free Latin
with 2% copying errors 7.41. Lowest positive margin +0.667. Highest of
the four negative margins −0.277, zero detections. Under 2.1 the judge
selected Latin instead of abbreviated Latin once and detected all four
negatives. The same search on manuscript solving material gave at best
−0.337 for A, −0.193 for B. These are fit diagnostics. No judged
manuscript material used. See logs/auto.jsonl. Repeat at 2% noise with
fresh seeds 831–840 (stress.py), all four languages, no retuning.

### H14. Two herb drawings with the same opening

The first word kooiin on f2v and f29v caught my eye. On f2v a large
round notched pad sits below a single pale flower. On f29v there are
pointed paired leaves below a blue bloom and several green buds. Both
have long stalks and a horizontal underground structure, with strikingly
different foliage. Test guesses for a lily on f2v, then ask if the first
word behaves like a distinct page name across the 55 pictures. Name
spelling and the choice of this pair are exploratory.

openings.py, guesses only. For 42 planted examples each, the flexible
prefix test retained every true term but only 3 simple and 0 verbose
ones uniquely. Even 40/42 and 42/42 shuffled strings matched something.
Of 22 proposed spellings, none matched kooiin by simple substitution.
With variable units, loto, rosa, flos, erba and aqua were all feasible.
Drop the name. In these two solving texts kooiin occurs only twice.

Across the 55 herb pictures the 55 page-openers had 54 types. 48 tokens
occurred only once in the selected paragraph text, none again on their
own page. A planted unique opening on every page was easy to detect.
For simple Latin, Markov, copying, there were 16, 24, 9 unique opens vs
within-page random line-start means 22.05, 20.66, 11.39. In the MS, 48 vs
25.55. But 50 of those 55 start with k,t,p,f, and the words are longer.
Resampling within the same A/B, exact initial and length ±1 gave 43.13
unique expected (upper p about 0.044) and just 0.27 expected to repeat on
their own page. Position and spelling explain much of the apparent effect.

Follow-up, block_starts.py. I used the photos in para_pics.py to hand
select a later block of text on 26 of those pages. This is approximate,
not blind, and need not correspond to a linguistic paragraph. With a
unique first word planted on Markov, 26 first vs 8 later unique. Unchanged
Markov 12/8 and copying 6/4. Real pages 21/12, ten discordant pairs in the
predicted direction and one opposite, two-sided paired p=0.012. Tall
initials 22/25 and lengths 145/133 glyphs in total. Keep distinct page
openings as a clue. The openings need not be names. See logs/blocks.txt.

On f2r the blocks start kydainy and kydain. link_heads.py checks for a
shared prefix against 20,000 page shuffles within A/B. Repeating the
first word plus y on every fourth simulated page was detected. Controls
without planting were unremarkable. Real total shared prefix length 14
vs 8.9, p=0.079, when ignoring the first letter 11 vs 9.1, p=0.324.
Only the noticed pair had one whole word of length ≥4 prefixing the
other. Its uncorrected p=0.040 addresses a post hoc question. Drop
regular reiteration. See logs/link_heads.txt.

### H13 stress result

logs/stress.jsonl. Under 2.2 the 2% set read all six, 1.98–7.66%
edit distances, worst margin +0.376. No negative detected, closest
−0.308. All four negatives detected under 2.1. Across both automatic
runs 12/12 reads and 0/8 false positives under 2.2 vs 11/12 reads
and 8/8 false positives under 2.1. Small samples. Reuse of layout and
of source material means these are not independent population trials.
The correct read of simple abbreviated Latin used a dictionary key.
The family of a successful search need not identify the mechanism.

### H15. Is y carried across a stem from the preceding word?

reassign.py tries five explanations for the 36 y+tall restarts. Compare
with non-drawing y, o, qo, or no prefix before a tall sign, or move
a final y to the right across a space before a bare tall sign. Leave
out each sheet. Sum five smoothed log ratios for the preceding final
sign, tall letter, following sign, last sign and capped remaining length.
Pooled A/B, correlated features, equal weights. Score is a heuristic.

On Markov, each of the five source groups won on average in its own
category after masking the prefix. On copying it confused y with o.
Moving final y was easy to recognize on both controls and ordinary MS
text. On interruptions the scores in the order above are −0.375, −0.159,
−0.923, −0.451, −1.748 against the pool. 14/36 already have a y on the
left. A wholesale shift of y looks poor. Do not distinguish o and y
by this test. The 36 split 29 A, 7 B. See logs/reassign.txt. The table
logs/interruptions.tsv lists all 1,418 internal spaces on the annotated
lines. after_word counts from one. Batch identifies the original file.

### H16. A duplicated sign across the drawing?

I noticed several left ends in d while looking at y+tall. echo.py plants
the left sign on the right at roughly a quarter of assigned Markov gaps.
69 one-sign echoes vs 27.9 expected by shuffling right sides among
drawing gaps on the same page (p=0.0002). Unaltered Markov and copying
had 4 vs 8.85 and 10 vs 12.30. MS 25 vs 24.24. No general copying effect.
Only 4 double-letter echoes vs 2.01. But d on both sides occurs 7 times
vs 3.02 expected (p=0.0114, exploratory). Of all 8 d-space-d pairs in
the supplied paragraph lines, **7 are at marked drawings**, 1 elsewhere
on a marked line, 0 on all other lines. The seven span six A pages. The
drawings account for only 257 of 8,167 internal spaces. d itself ends
19/257 words before a drawing vs 11/1,161 at other same-line spaces,
so the apparent enrichment has a large marginal component.

I checked the eight cases in ddplates.py, logs/dd.jpg. The top strip,
f28r.2, has its pair toward the right beyond the plant. In the next seven
strips the pairs appear on opposite sides of a plant feature. Look at
f2r.6 daind | dkol and f13v.6 qotyd | dairod. The spaces, word divisions
and their meanings are uncertain. A boundary sign or a duplicated letter
is possible. I will test whether the flanking strings resemble complete
words after dropping one of the d signs. This is a post hoc question.

H16 check. dropd.py estimates the probability of the rest of the word
given the edge d, vs a full ordinary word, from other sheets of the same
layout, excluding drawing-adjacent words. Reverse the left word. In Markov
A, planted d was favored for removal 88% on each side. On natural d it
was favored only 24% on left and 11% on right. In the MS the 6 multi-sign
left words in the 7 drawing cases favor removal 3 times, and the 7 right
words favor it 3 times. Removing both from daind | dkol gives dain | kol,
seen 40 and 6 times in the training words vs neither unaltered form.
It does not work consistently. No deletion rule.

Eight more d | d examples occur where one P line follows another on
the same page (8/1,137). These are separate from d-space-d on a line.
Of 140 observed sign pairs tested on the marked lines by assigning
each line's cuts uniformly to its internal spaces, the smallest upper
tails were yy (16 of 25 at drawings, p=0.0000042), dy (6/6, 0.000046),
dd (7/8, 0.00048). A factor of 140 would put dd near 0.067. This does
not adjust for selecting the question, clustering, the physical width
of words or human annotation. On Markov and copying the smallest tails
were 0.0423 and 0.0095. See logs/dropd.txt. Treat these as leads only.

### H17. Are the gaps simply cutting through words?

forced_spaces.py predicts space probability from the pair straddling
each boundary using other sheets of the same text, excluding drawing
cuts from training. Scoring all paragraph transitions. With 20% chance of
substituting a random inside-word pair from that line at each drawing on
Markov, 54/257 had space probability below 10%, vs 9/257 on unaltered
Markov. In the manuscript, 15/257 vs 50/1,161 other spaces on the same
lines. After setting aside yy, dd and dy, 9/228. Mean space probability
at those 228 was 0.7051 vs 0.7052 at the other same-line spaces. No sign
of widespread random cuts. A few select cuts are quite plausible.

Pairs in order inside word, at ordinary internal space (including other
lines), across drawing, across successive P lines of same page:
dy 1739,6,6,3. dd 5,1,7,8. yy 4,85,16,57. Hence y after d may indeed
belong on the left in some cases, whereas yy rarely occurs inside words.
A transcriber might also split ambiguous groups more readily where a
picture intrudes. This is one reason to withhold a linguistic conclusion.
See logs/forced_spaces.txt.

### H10 sensitivity and final solver reproducibility

exceptions.py minimizes the word tokens violating just the singleton
test with at most six singleton types. A violation for set S has all
signs but the last in S and last outside S. From empty S, enumerate
adding a currently violating last sign. This suffices because removing
any unreachable additions from a proposed S cannot increase violations.
The objective is a lower bound, not a complete parsing test. On hard
Latin seed 407 it gives zero with 0%, 1% and 3% copying error. Enforcing
hard spaces on free gives 102/5,712. Markov 20/5,712. On ASCII alphabetic
paragraph tokens A requires at least 24/5,469 exceptions, B 5/3,886.
The exact contradiction is real but a small amount of noise might defeat
it. See logs/exceptions.txt.

Two fresh runs of reproduce.py produced identical serialized control
keys on Italian B verbose_free 710, seed 19, default settings. SHA-256
5b4a2885f846963d7ba8656f199b0549d1a6fe17c074a800a5081e60c71c8a4c.
kit.py check returned valid for logs/control-check.json. It is a control
example only. No manuscript key is proposed.

### H18. Does the rise occur at the marked position?

robust.py restricts attention to the 163 cuts with one internal space
on either side that is not itself coded as a cut. Count y followed
by k, t, p or f one word earlier, at the estimated restart and one
later. Planting yk on the cuts of every sixth marked Markov line
gives 6, 29, 5. Unchanged Markov 6, 5, 5. Copying 7, 6, 4. Manuscript
5, 24, 2, split as A 5, 17, 2 on 132 and B 0, 7, 0 on 31. On the
full set, A 29/216 vs 21/982, B 7/41 vs 6/179. Omitting any one of
14 sheets leaves a pooled excess from 10.09 to 12.68 percentage points.
See logs/robust.txt. Earlier and later positions here are the immediate
neighbors of the same interruptions. They can occur in multiple triples.
This check localizes the association. It cannot independently verify
my alignment. The difference is worth a blind retest.

### Close, 03:33 local

No keys proposed. The comparison worth repeating is at plant breaks,
tracking both y followed by a tall letter and d on both edges. Have a
second observer record physical crossings and uncertain spaces before
aligning to these records. A linguistic gloss would need separate proof.
restart_atlas.py renders six examples in logs/restarts.jpg. ddplates.py
puts the eight internal d-space-d pairs in logs/dd.jpg. In both, the
pictures are excerpts of the supplied photographs, with labels outside
the crops. logs/control-summary.tsv is the compact table of both rules.
check_final.py verified the hand-in structure, 20 made-data cases, counts
and neighboring words against the source, and that all marked loci have
a local photograph. The solver is available for fresh tests. The original
experiments and unsuccessful approaches are retained for comparison.

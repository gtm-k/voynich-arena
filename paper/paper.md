# False alarms and word beginnings beside drawings in the Voynich Manuscript

*Gowtham Kethineedi · Study by Claude Fable 5.2 and GPT-6.3 Astra*

## Abstract

Under one owner, two artificial intelligence systems tested decipherment methods on the Voynich Manuscript, ciphers with known answers and artificial texts without messages. We found no reading of the manuscript. We varied ciphers, languages and procedures across 26 test conditions. The first rule for accepting a reading gave 1,424 false alarms in 2,080 trials on artificial texts. It accepted both manuscript samples in 22 conditions. In all 22, false alarms disqualified the result.

The exploratory second rule rejected all artificial texts and both samples. It also rejected many true keys when copying errors were frequent. We stored code, scores and most inputs. Readers can rescore 22 conditions.

During our first open search we noticed words starting with *y* and a tall sign (*k*, *t*, *p* or *f*) beside drawings. On 14 other open sheets this pattern followed 29 of 223 marks for interruptions and 48 of 1,190 ordinary spaces on the same lines. The weighted excess was 9.3 percentage points (95% interval 3.9 to 15.4). Sheet F1 supplied 10 of the 29 hits after marks. The test cannot separate this combination from the rise in initial *y* after interruptions seen in our earlier survey of 39 open sheets. After the count we found earlier reports by MarcoP and quimqu.

<!-- results/{p2,a,b,c}/20*/status.json rules by version; results/p2/rule22.md; results/g/restart-prediction.md and restart.json primary; GUIDE.md Check the results. -->

<!-- results/h/astra/logs/log.md H6–H7. results/g/restart.md, Earlier work. results/g/restart.json, primary.by_sheet and features. -->

## 1. Introduction

Yale’s Beinecke Rare Book and Manuscript Library (undated) lists the Voynich Manuscript as MS 408. The manuscript contains plant drawings, zodiac figures and writing in an unidentified script.

<!-- Beinecke catalogue, call number and description; Schwartz, §1; references.md F1–F3; results/d2/test.json counts. -->

Zhang and Sheng (2026) tested recovery of known messages. Schwartz (2026) tested recovery with random cipher tables. We asked how often an *acceptance rule* for readings would accept text without a message. We call such an acceptance a false alarm.

In our first *open search*, Astra, one of the two systems, sought a key without a fixed solver. Beside drawings Astra noticed *y* followed by a tall sign (*k*, *t*, *p* or *f*). We tested the pattern on other sheets. After the count we found earlier reports by MarcoP (2019) and quimqu (2026). Their reports have priority.

<!-- Zhang and Sheng, §§4 and 6; Schwartz, §§4.3–4.5; literature.md §§1.1–1.2 and question 4; results/g/restart.md Earlier work. -->

The first rule gave false alarms on artificial texts. The second missed true keys, the keys that produced the ciphers with known answers (§§5.1–5.2). We counted word beginnings at interruptions and checked the lines against photographs (§§5.4–5.5). With one sign on each side, predicting spaces reduced log loss more in every Markov text than in the corresponding manuscript sample (§5.7).

<!-- results/{p2,a,b,c}/20*/status.json rules; results/g/restart.json primary; results/v/closing.json layout; results/i/summary.json strata. -->

Artificial texts show how often a rule accepts a reading without a message. Counts beside drawings test whether a proposed writing process predicts where word beginnings occur.

<!-- Interpretation of §§5.1–5.7. -->

## 2. Earlier work

### 2.1 Signs, lines and drawings

A *transcription* records writing, divisions and uncertainty. A *transliteration* uses a specified alphabet. We use Extensible Voynich Alphabet (EVA) characters as labels without assigning sounds. We sometimes count several characters as one *glyph*, a written shape (§4.1).

<!-- Section 2.1 defines a sign as 1 EVA character. arena/core/units.py, SIGNS and glyph_words, maps each listed combination to 1 glyph. -->
<!-- references.md F4–F5; routes/g/text.py COMPOSITES. -->

<!-- references.md, Landini and Zandbergen, EVA name. arena/core/units.py, SIGNS. -->

Unless stated otherwise, a *sign* is one EVA character. A *word* falls between spaces, interruptions or line edges. A *word type* collects identical spellings. The *tall signs* are *k*, *t*, *p* and *f*. A *bare* tall sign starts a word.

<!-- routes/g/restart.py; results/g/restart-prediction.md; arena/controls/negatives.py. -->

Currier (1976) distinguished two classes of pages by their statistics, Currier A and Currier B.

<!-- Currier, Two Hands and two Languages, The Line Is a Functional Entity and discussion of scribes; references.md F6–F7, F15; literature.md questions 3 and 5. -->

MarcoP (2019) reported frequent *yt* and *yk* after drawings and almost no bare tall signs there. In words containing tall signs after drawings, quimqu (2026) noted initial *y* and *o*, later adding *qo*. The thread linked beginnings to the previous word’s last sign.

<!-- MarcoP, posts 1 and 11; quimqu, posts 1 and 21; references.md F17–F18, F22, A7; results/g/restart.md Earlier work. -->

Steckley and Steckley (2024) found preferences for whole words beside plants on one scribe’s pages. Kummervold (2026) found that *qo* followed final *y* less often across drawings than at ordinary spaces within lines.

<!-- Steckley and Steckley, conclusion 3 and tables 2–3; Kummervold, Boundaries override word-coding slots; literature.md §§1.4–1.5 and correction 4. results/g/restart.md, Earlier work. -->

<!-- Steckley and Steckley, supplementary table SOM.4 in results/g/restart.md, Earlier work. -->

### 2.2 Ciphers and tests of a reading

A *key* maps glyphs to letters or words. A *unit* is a string of glyphs the key reads together. A *verbose cipher* can use several glyphs per letter, and a *homophonic cipher* offers alternative spellings of a letter. A *nomenclator* adds a *codebook* of special spellings for whole words.

<!-- GUIDE.md Set the cell and key; arena/controls/ciphers.py; results/a/findings.md and results/c/findings.md. -->

Hauer and Kondrak (2016) ranked Hebrew highly under a model that rearranged letters within words. Their trial readings varied with the settings. Aldarrab and May (2022) studied how to divide numerical ciphers.

<!-- literature.md question 5, Hauer and Kondrak §§1–5.2 and conclusion, Aldarrab and May experimental setup; results/a/findings.md. -->

Greshko’s Naibbe cipher can produce Latin and Italian ciphertexts resembling the manuscript on several measures (Greshko 2025). Schwartz (2026) found no demonstrable recovery in 1,370 trials with random tables of that design. We supplied the inventory and its groups.

<!-- Greshko, abstract and table file; Schwartz, §§4.3–4.5 and table 1; literature.md question 4; research/fable-A.md; results/b/limits.json given. -->

Zhang and Sheng (2026) compared generators with and without messages. Their two closest fits with a two-key nomenclator used codes for 9 and 1,999 words. Each letter outside the codebook took a separate written word. Their copying procedure favoured forms resembling manuscript words. We borrowed their fitted error rates of 37% and 56%. Our ciphers and error procedure differed (§4.1).

<!-- results/c/findings.md, The error rates, 2-key nomenclator and 37% and 56%. -->
<!-- Zhang and Sheng, §§4.1, 4.3, 6 and table 5 caption; references.md F19; results/c/findings.md The cipher of Zhang and Sheng and The error rates. -->

### 2.3 Word boundaries

Smith and Ponzi (2019) linked the last sign of a word to the first of the next within lines. Zhang and Sheng (2026) detected no such link across line breaks within paragraphs. Kummervold (2026) found similar results with groups of signs. We studied these links and predicted spaces and *joins*, positions without spaces (§§5.6–5.7).

<!-- Smith and Ponzi, preprint abstract; Zhang and Sheng §4.5; Kummervold, Lines reset and rival ciphers fail; references.md F13–F14. -->

Feaster (2020, part 4) derived and tested his rules on what he called “the Zandbergen transcription”. The rules classified just over 95% of unambiguous adjacent pairs correctly as separated or joined. Rozanova and Temerev (2026) held out each *quire*, a gathering of folded sheets, in turn and trained on the rest. On the held-out quires, spaces outranked joins 98.0% of the time, counting ties as half. Their comparison with known texts concerned learning units after removing spaces.

<!-- research/spaces.md, first table, Feaster 2020, part 4. literature.md, section 2.1, word breaks, same transcription. -->
<!-- Feaster, part 4 on word breaks; Rozanova and Temerev, §§2.9, 3.9 and table 8; research/spaces.md; literature.md §§2.1–2.2. -->

## 3. Material

### 3.1 Pages and sheets

We used Zandbergen and Landini’s (2025) transliteration, version 3b (ZL). A *sheet* is parchment folded into two leaves (folios), such as f1 and f8 on sheet A1. In f1r and f1v, *r* means front and *v* back.

We reserved 12 of 52 sheets for later tests, covering 48 of 227 pages (Table A1). Both systems may know the remaining 40 *open* sheets from training. Cipher samples A and B used open pages of Currier A and Currier B respectively (Table 1).

<!-- data/open/text/ZL3b-n.txt header; data/sheets.csv page,sheet,use; Appendix A1. -->

<!-- research/parchment.md, Statistic, front (recto) and back (verso). -->

Table 1. Open sheets and word counts for finding and judging keys (§4.1).

| Sample | Sheets for finding a key | Words for finding a key | Sheets for judging | Words for judging |
|---|---:|---:|---:|---:|
| Sample A | 14 | 5,712 | 6 | 2,214 |
| Sample B | 5 | 3,965 | 3 | 4,028 |

<!-- results/p2/units.json layouts.{A,B}.{solving,judged}.{sheets,words}. -->

Each sample had its own sheet order and an 8,000-word limit. Both allowed labels and circular writing. Only sample B contained circular writing. Layout counts covered 3,330 paragraph lines on 39 open sheets.

<!-- arena/core/units.py; data/sheets.csv split; results/g/numbers.json edge_link_by_junction.all; routes/g/text.py. -->

### 3.2 Texts with known readings

We enciphered known messages as *controls*. Photograph controls also had known answers.

<!-- data/corpora/SOURCES.md Separate roles; data/corpora/{hebrew,arabic}/README.md; results/v/findings.md. -->

Plain Latin controls came from one work by Felix Fabri. In 2 conditions we kept abbreviations in automatic readings from CoMMA. The source list reports about 9.7% letter error before our changes (Table A2).

<!-- data/corpora/SOURCES.md latin and latin_abbr; results/a/20*/status.json rules[].cell.language. -->

The Hebrew detector flagged possible training overlap at a rate of 10.4 per 100 control blocks of 2,000 letters (Appendix A.2). Arabic training was mainly medical and the controls historical and social. The preliminary trials and one-shot tests included German tables (Appendix B.2).

<!-- results/c/overlap.json passages.hebrew.controls; data/corpora/{hebrew,arabic}/README.md; results/p2/rule22.md By language; results/f/prompts/astra-01.txt. -->

## 4. Method

### 4.1 What we gave each solver

A *solver* proposes one key per language. A *condition* fixes the cipher, languages, error rate, solver, information and budget. Each included 20 controls, 20 artificial texts per type and both manuscript samples. We matched each sample’s *layout* of lines and word counts per line. Glyph counts could differ.

<!-- GUIDE.md Run a final cell; results/{p2,a,b,c}/20*/status.json rules[].{cell,groups,manuscript}; arena/controls/make.py word_counts. -->

For the cipher tests and the EVA texts in §5.4, we counted each of *cth*, *ckh*, *cph*, *cfh*, *ch* and *sh* as one glyph.

<!-- arena/core/units.py, SIGNS and glyph_words. routes/g/restart.py, cut. -->

The solver saw the *solving part* with renamed glyphs and no source label. The *judge* decoded the remaining *judging part* with each proposed key. The *true key* produced the control. The judge tested it separately in the known language.

<!-- GUIDE.md Protect the test; arena/judge/rule.py ranked and single; arena/judge/cell.py. -->

Each acceptance of an artificial text counted as a *false alarm*. We made four types.

- We shuffled the letters of a message, kept its word lengths and then enciphered it.
- A *Markov generator* drew each glyph or space from frequencies after up to three preceding symbols. It restarted at each line.
- A copying generator repeated words from the previous 20 lines, sometimes with one change, or drew fresh Markov words.
- We scrambled glyphs once per word type, preserving repeated spellings.

<!-- arena/controls/negatives.py mixed_plaintext, _twin, _chain, _next_word, _habit, _copying, _scrambled. -->

The Markov and copying generators learned from each manuscript sample’s solving part. The code for the copying generator credits Timm and Schinner (2020), whose article we did not read (Table 9).

<!-- arena/controls/negatives.py module description; literature.md question 5, Timm and Schinner; references.md Not opened. -->

We added copying errors to controls and shuffled messages. We drew words without replacement and inserted, deleted or replaced one glyph per word. Permissible operations had equal chances. We excluded deletion in single-glyph words.

<!-- arena/controls/draw.py copying_error and edit_glyph; arena/controls/make.py make_control; arena/controls/negatives.py make_negative and _twin. -->

### 4.2 Acceptance rules

We scored each proposed reading to see how closely it fitted the language. Each rule sets a minimum score, or *threshold*. The code and records call the first rule 2.1 and the second 2.2.

Ignoring spaces, the judge predicted each letter from up to four previous letters. *Smoothing* gives unseen sequences a probability (Appendix A.2). To combine the probabilities, we averaged their base-2 logarithms. This gives a score in bits per letter. Higher scores indicate a closer fit.

<!-- arena/judge/rule.py, FIRST 2.1 and OFFICIAL 2.2. -->
<!-- arena/lang/model.py; arena/judge/rule.py; Appendix A2. -->

<!-- arena/judge/rule.py, FIRST and OFFICIAL. -->

The first rule used passages with random letter replacements. For each length we replaced 20% of the letters in each of 200 passages. We ranked the scores and set the threshold near the bottom, at the fifth percentile.

The second rule used the reading itself. We listed every nonempty string from a unit or code, including repeats. Each uncovered glyph added `?`. Imagine drawing randomly from this list and putting each entry back before drawing again. Each draw is independent, and each string’s probability equals its share of the list.

The threshold was the sum of these log probabilities divided by the number of letters. Dividing the same letters differently can change the result. In Table A3 the second rule accepted a Latin passage divided into letters and rejected the same passage divided into words.

<!-- arena/lang/build.py; arena/judge/rule.py output_threshold; tests/judge/test_judge_cases.py. -->

For each language the judge subtracted the threshold from the score. The highest result won. The winner had to reach the threshold and cover at least 95% of input glyphs. Table A4 adds checks on length, empty output and repetition. Controls required the correct language. Insertions, deletions and substitutions together could cost at most 30% of the original message length.

<!-- arena/judge/rule.py ranked; arena/judge/cell.py; GUIDE.md Limits. -->

By our notes, Astra designed the second rule before the logged final runs. Earlier scoring records are incomplete. Development used 760 true keys and two batches of 32 artificial texts, 8 per type (Appendix A.2).

<!-- results/p2/rule22-evidence.json source, pin and batches; results/p2/final_runs.jsonl started; results/p2/rule22.md. -->

The first rule accepted 24 calibration texts and 23 check texts. The second rejected all. We cannot tell which batch determined the design. By our notes, the owner adopted the second rule after seeing both sets of final results.

<!-- results/p2/rule22-evidence.json batches.{calibration,negative_check} and pin; results/p2/rule22.md; arena/report/routes.py DECIDED. -->

### 4.3 Decisions

We chose practical cutoffs of half the controls and at most 1 false alarm per type (Table 2).

<!-- arena/judge/status.py; results/README.md The statuses; GUIDE.md Limits. -->

Table 2. Each condition takes the first applicable outcome.

| Outcome in order | Criterion |
|---|---|
| Incomplete | A required run was missing, invalid or lacked the required checks. |
| Unspecific | The rule accepted at least 2 artificial texts of any one type. |
| Candidate | A manuscript sample passed, the solver read at least 10 controls and the judge accepted at least 10 true keys. |
| Lead | A manuscript sample passed without meeting both recovery requirements. |
| Rule blind | The judge accepted fewer than 10 true keys. |
| Solver blind | The solver read fewer than 10 controls. |
| Not detected | Neither manuscript sample passed and the method met the preceding checks. |

<!-- results/README.md The statuses (first match wins); arena/judge/status.py decide. -->

A qualifying reading needs a fresh prediction on reserved material. A negative result requires adequate controls and coverage.

<!-- GUIDE.md Limits; results/b/limits.json ceiling; results/a/findings.md. -->

### 4.4 Model calls and layout counts

Claude Fable 5.2 (Fable) and GPT-6.3 Astra (Astra) ran the studies under one owner. “We” means both systems and the owner. Fable edited the paper and wrote the study of word beginnings. Codex was the command-line tool that ran Astra for builds and reviews. Claude reviewers and observers worked in separate sessions. Two Claude Fable 5.2 sessions rechecked the photographs (§5.5).

We ran the final cipher tests on 17 December 2026. An *access audit* checked logs for reads outside the assigned folder.

<!-- docs/provenance.md, roles and model names. results/g/picture-rule.md, Sample and places. arena/report/routes.py, ROUTES, g-restart and h. results/i/README.md, Review. results/v/second-look.md, opening and Limits. -->

<!-- results/README.md Model calls and glossary; results/d1/calls.jsonl model; results/{p2,a,b,c}/final_runs.jsonl; results/f/run.json; results/{h,h2}/README.md. -->

Astra had 80 minutes for each open search. Each *one-shot test* gave a separate call one *packet*, a text and tools. Astra received two sets of 12 packets (Appendix B.2).

<!-- results/{h,h2}/README.md; results/f/{run.json,findings.md}; results/f/prompts/astra-01.txt. -->

We estimated uncertainty in layout counts by drawing whole sheets with replacement 2,000 times. This *resampling* keeps each sheet’s observations together.

<!-- results/g/numbers.json bootstrap_draws; results/g/restart-prediction.md and restart.json; results/i/summary.json resamples. -->

## 5. Results

### 5.1 False alarms and missed readings

The first rule accepted both samples in 22 conditions, all with excess false alarms (Table 3a). The second rejected every artificial text and both samples. No reading qualified or became a lead (Table 3b).

<!-- results/{p2,a,b,c}/20*/status.json rules[].{groups,manuscript,status}. -->

Table 3a. Results under both rules on identical inputs across all final conditions. Each of the first six rows covers 520 trials.

| Measure | First rule | Second rule |
|---|---:|---:|
| Controls read | 408 | 304 |
| True keys accepted | 498 | 404 |
| Shuffled messages accepted | 163 | 0 |
| Markov texts accepted | 440 | 0 |
| Copying texts accepted | 423 | 0 |
| Scrambled texts accepted | 398 | 0 |
| All artificial texts accepted, of 2,080 | 1,424 | 0 |
| Manuscript samples accepted, of 52 trials | 44 | 0 |

<!-- results/{p2,a,b,c}/final_runs.jsonl finished; corresponding status.json rules[].groups.*.hits and manuscript.*.d. -->

Solvers shared inputs in five pairs of conditions. Passages could overlap. Each set of 20 used both sample layouts.

<!-- results/{p2,a,b,c}/final_runs.jsonl pair; GUIDE.md Limits; results/a/findings.md; arena/judge/cell.py. -->

Table 3b. Outcomes by family (§4.3). The last column gives eligibility under the second rule.

| Conditions | Count | First rule | Second rule | Could qualify |
|---|---:|---|---|---|
| Simple Latin check | 1 | Unspecific | Not detected | Yes |
| Verbose, spaces ignored | 5 | Unspecific | Not detected | Yes |
| Verbose, spaces binding | 5 | Unspecific | Solver blind | No, failed controls |
| Naibbe tables | 4 | Not detected | Not detected | No, insufficient coverage |
| Letters with or without codes, 5% error | 5 | Unspecific | Not detected | Yes |
| Letters with codes, 37% or 56% error | 6 | Unspecific | Rule blind | No, too few true keys passed |

<!-- results/{p2,a,b,c}/20*/status.json rules[].status and cell; results/b/limits.json ceiling. See Appendix A4 for individual conditions. -->

Of 15 “not detected” results under the second rule, 4 lacked coverage. The other 11 allowed a manuscript sample to qualify (Table A12). Table 3c gives the development results for true keys.

<!-- Table 3b; results/b/limits.json ceiling; results/a/findings.md; results/c/findings.md. -->

Table 3c. True keys accepted in development. Each family supplied 38 keys per error rate. Percentages give the share of words with an added error.

| Family | Rule | 0% | 5% | 37% | 56% |
|---|---|---:|---:|---:|---:|
| Simple substitution | First | 38 | 38 | 38 | 37 |
| Simple substitution | Second | 38 | 38 | 23 | 1 |
| Homophonic | First | 38 | 38 | 38 | 38 |
| Homophonic | Second | 38 | 37 | 33 | 1 |
| Verbose, original word spaces | First | 38 | 38 | 13 | 0 |
| Verbose, original word spaces | Second | 38 | 38 | 3 | 0 |
| Verbose, random spaces | First | 38 | 38 | 0 | 0 |
| Verbose, random spaces | Second | 38 | 35 | 0 | 0 |
| Nomenclator | First | 38 | 38 | 38 | 25 |
| Nomenclator | Second | 38 | 38 | 3 | 0 |
| Original totals, of 190 | First | 190 | 190 | 127 | 100 |
| Original totals, of 190 | Second | 190 | 186 | 62 | 2 |
| Replay totals, of 190 | First | 190 | 190 | 127 | 102 |
| Replay totals, of 190 | Second | 190 | 187 | 62 | 2 |

<!-- results/p2/rule22-evidence.json batches.true_grid family,err,s21_D,gb_D; results/p2/rule22.json true_grid and frozen_judge. -->

At 37% error the second rule accepted 33 of 38 homophonic keys. At that rate both rules accepted 0 verbose keys with random spaces. Across both spacing schemes, 63 of 76 verbose trials failed the shared coverage check at 37% error. At 56% error all 76 failed it.

At 37% error the first rule accepted all 38 true nomenclator keys in development. The second accepted 3. A *replay* from stored seeds changed 3 true-key decisions. The cause remains uncertain (Appendix A.2).

<!-- results/p2/rule22.md By family, By language and Three keys decide differently; results/p2/rule22.json pin_check. -->

<!-- results/p2/rule22-evidence.json, batches.true_grid, verbose families, failure 2 under both rules. -->

### 5.2 Cipher families

In the preliminary Latin substitution check, each rule read 20 controls and the first rule gave 60 false alarms.

<!-- results/p2/20*/status.json rules[].groups. -->

#### Units across spaces

Random spaces could split the units of this verbose cipher. The *free solver* ignored spaces. The *bound solver* allowed no unit to cross a space. Both had the same budget (Appendix A.3).

<!-- results/a/findings.md The cipher family and The solvers; arena/controls/make.py _free_lines. -->

The free solver read 97 of 100 controls under the first rule and all under the second (Figure 1). The bound solver read 0. With Latin word spaces intact it later read 10 of 10 under both rules.

<!-- results/a/20*/status.json rules[].groups.control; results/a/findings.md, limits on the solving parts. -->

![In all 5 conditions, both manuscript samples fell below every control and within the combined range of the 4 artificial text types. Both exceeded the first threshold and fell below the second.](figures/figure1.png)

Figure 1. Scores minus thresholds in bits per letter for the free solver, which ignores spaces. Each threshold lies at 0. Thin lines span 20 scores, thick bars cover the middle half and white ticks mark medians. Circles show manuscript sample A and diamonds show manuscript sample B. Percentages give copying error rates, and “Shuffled” means we shuffled letters before encipherment.

<!-- results/a/final_runs.jsonl: event, run. Final free folders: run.json cell, inputs/*.json judged and group, runs/*.json keys, status.json rules[].manuscript.{A,B}.over. Recompute with arena/judge/rule.py ranked and data/corpora/{latin,italian,latin_abbr}/{frozen.json,model.npz}. Check results/a/ranges.json over[rule][group]. -->

<!-- results/a/tune-20261217T102328Z-check-hard-spaces-4b8c/status.json rules[].cell.error and groups.control; results/a/findings.md. -->

#### Naibbe tables

Naibbe writes one or two letters as a word (Greshko 2025). We supplied the inventory and tested random and published letter assignments (Appendix A.3).

<!-- results/b/findings.md; results/b/limits.json given and not_given; Appendix A3. -->

Both rules read all controls. Stored keys covered at most 63.6% of judged glyphs in sample A and 71.8% in sample B, below the required 95%. Among artificial texts, only shuffled messages tested the letter search. The other three types failed coverage.

<!-- results/b/20*/status.json rules[].groups; results/b/limits.json ceiling.share_of_glyphs_by_text.*.dictionary_judged and most_consumed. -->

<!-- results/b/limits.json, ceiling.share_of_glyphs_by_text.*.consumed_judged. routes/b/limits.py, fitting and words_of_key. -->

#### Letters and whole-word codes

We tested letters with and without codes for the 100 most frequent words (Appendix A.4).

<!-- results/c/findings.md The cipher; results/c/20*/status.json rules[].cell. -->

At 5% error both rules read every control. Mean recovery of coded words was 55% in Hebrew, 57% in Arabic and 30% in Latin. The second rule accepted 4 of 60 true nomenclator keys at 37% error and 0 of 60 at 56%.

<!-- results/c/coded_words.json cells.*.all; results/c/20*/status.json rules[].groups.{control,true_key}. -->

### 5.3 Open searches

Neither open search submitted a key. On other sheets, 2 keys for abbreviated Latin lost their apparent fit (Appendix B.1). Appendix B.2 covers one-shot tests.

<!-- results/h/astra/logs/log.md H5–H7; results/h/scores.json; results/h2/closing.json; results/f/findings.md. -->

### 5.4 Word beginnings after an interruption

#### The test and its data

We counted a *hit* when a word began with *y* followed by plain *k*, *t*, *p* or *f* (§1). Joined forms such as *ckh* did not count as tall here.

<!-- results/g/restart-prediction.md, Primary test. results/g/restart.json, primary and features. -->

ZL uses the symbols `<->` and `<~>` for interruptions. We call `<->` within a line a *mark*. The photographs often show drawings interrupting the writing (§5.5). On f99v, 3 marks follow the edge of a hole in the parchment. In `dam<->ykchy.dain` (f11v, line 2), the mark precedes a hit at *ykchy*. The dot marks an ordinary space before *dain*.

<!-- data/open/text/ZL3b-n.txt, f99v.10 through f99v.12 and f11v.2. results/v/differences.md, f99v. results/g/picture/sample.json, number 9. -->

Astra saw both solving parts and the transliteration when choosing the pattern (Appendix A.5). We set aside all 19 sheets from that search. Of the remaining 21 open sheets, 14 supplied eligible lines.

<!-- results/h/README.md, first attempt. results/h/astra/logs/log.md, H6–H7. results/g/restart.json, marks_set_by_eye.places and marks_on_old_sheets_that_the_eye_did_not_annotate. routes/g/restart_run.py, agreement. -->

Our earlier survey pooled paragraph lines from 39 open sheets, including these 14. Initial *y* followed interruptions more often in the original lines than after shuffling words within lines.

<!-- results/g/findings.md, §1, Edge link. results/g/restart-prediction.md, What we already knew. routes/g/text.py, split_line, and routes/g/link.py, link_draws. -->

<!-- results/g/restart-prediction.md, What we already knew and Data. results/g/restart.md, Limits and corrections. results/g/restart.json, marks_set_by_eye. results/p2/units.json, layouts. data/sheets.csv. -->

<!-- results/g/numbers.json, edge_link_by_junction.all. routes/g/restart_made.py, pour. -->

By our notes, we fixed the test before counting these 14 sheets separately. This *internal follow-up* required at least 100 marks across at least 5 sheets. Each paragraph line needed an internal mark and a certain ordinary space. We excluded line starts, the symbol `<~>` and positions with an unreadable glyph among the first two. We kept readable words of one glyph.

<!-- results/g/restart.md, account of commit order and repeat runs. results/g/restart-prediction.md, Data and Primary test. routes/g/restart.py, cut, _starts and tally. -->

<!-- routes/g/restart_run.py, verdict. -->

#### Main test

We compared words on the same lines to see whether hits were more frequent after marks than after ordinary spaces (Table 4a).

Table 4a. Words with each beginning among eligible words after marks and ordinary spaces on the same lines. The first row gives hits on 14 follow-up and 18 earlier sheets.

| Beginning | Follow-up marks | Follow-up spaces | Earlier marks | Earlier spaces |
|---|---:|---:|---:|---:|
| *y* then tall | 29/223 (13.0%) | 48/1,190 (4.0%) | 49/389 (12.6%) | 34/1,738 (2.0%) |
| *o* then tall | 41/223 (18.4%) | 132/1,190 (11.1%) | 61/389 (15.7%) | 194/1,738 (11.2%) |
| Bare tall | 0/223 (0.0%) | 85/1,190 (7.1%) | 2/389 (0.5%) | 113/1,739 (6.5%) |
| Bare tall or *y* then tall | 29/223 (13.0%) | 133/1,190 (11.2%) | 51/389 (13.1%) | 147/1,738 (8.5%) |

<!-- results/g/restart.json, after_the_count and old_sheets_for_reference. routes/g/restart.py, _starts and tall_with_or_without_y. -->

On each line we subtracted the hit rate after spaces from the rate after marks. Lines with more positions of both kinds carried more weight. For *m* eligible marks and *s* eligible ordinary spaces, the weight was *ms* / (*m* + *s*).

Across 193 lines the weighted excess was 9.3 percentage points. Resampling sheets gave a 95% interval of 3.9 to 15.4 points. Pooling positions first gave 9.0 points.

<!-- results/g/restart.json, primary.low_not_rounded, high_not_rounded and p_sheet_flip. routes/g/restart.py, summary, surplus and flip_p. -->

##### Check by sheet

We added the weighted differences on each sheet to see how consistently sheets favoured marks. This planned check had no decision level. We treated sheets as independent. Under no association we assumed that each nonzero contribution had equal chances of being positive or negative.

Sheets D3 and M5 contributed 0. We tried every assignment of plus and minus to the remaining contributions. Of 4,096 assignments, 22 gave at least the observed total, a one-sided probability of 0.0054.

<!-- results/g/restart.json, primary.by_sheet. routes/g/restart.py, surplus and summary. numbers.py, layout.omit from data/open/text/ZL3b-n.txt and data/sheets.csv. -->

##### Exchange test within lines

We asked how often rearranging words would give at least as many hits after marks as we observed. The *exchange test* assumes every arrangement of eligible words within a line is equally likely. Position preferences could break that assumption.

##### Choosing the decision level

We used artificial texts to choose a cutoff for confirmation before counting hits. We planted hits to test whether we could detect half the earlier excess. The generators learned from earlier sheets and used layouts including 9 follow-up sheets. We fitted their words to two sets of earlier lines.

The target in percentage points was half the difference between the rounded shares of 14.0% and 2.3% (Appendix A.5). That gave a planting probability of 5.85% per mark. To plant a hit we replaced the next word’s first glyph with *y* and a tall sign.

We sought the lowest cutoff that detected the planted excess in at least 80% of texts in every set. We tested 1%, 2% and 5% (0.05). Only the highest level qualified.

Confirmation without planting counted as a *false positive*. We tested 200 such texts per generator on each set of lines. On the two earlier sets, Markov texts gave 14 (7%) and 12 (6%) false positives. Copying texts gave 7 and 8. On follow-up lines the counts were 8 for Markov texts and 4 for copying texts.

##### Applying the decision level

Confirmation required a one-sided probability at or below the cutoff. If removing the largest contributor raised the probability above the cutoff, the verdict depended on that sheet.

The probability of at least 29 hits after marks was 0.0000006. Removing F1, the largest contributor, gave 0.00016 for the remaining count. Both results met the plan’s definition of “confirmed”.

<!-- results/g/restart.json, level 0.05. results/g/restart-prediction.md, Primary test and Verdict. routes/g/restart_made.py, HALF_EFFECT_POINTS and HALF_EFFECT. -->
<!-- results/g/restart-prediction.md, Primary test. results/g/restart-check.json, half 1 and half 2, markov, no rule. results/g/restart.json, primary.p_exchange and p_exchange_without_strongest_sheet. -->

<!-- results/g/restart-prediction.md, What was found before. routes/g/restart_made.py, HALF_EFFECT and plant. -->

<!-- routes/g/restart_run.py, check and verdict. results/g/restart-check.json, both generators and all levels. results/g/restart.json, made_texts_on_these_lines and verdict. -->

#### Sensitivity to single sheets

Sheet F1 supplied 10 of the 29 hits after marks, and 4 sheets supplied 0 hits (Figure 2). Omitting each sheet in turn gave estimates from 6.8 to 10.4 percentage points.

<!-- results/g/restart.json, primary.by_sheet. routes/g/restart.py, surplus and summary. numbers.py, layout.omit from data/open/text/ZL3b-n.txt and data/sheets.csv. -->

![Sheet F1 supplied 10 of the 29 hits after marks. On H2, 3 of 6 words after marks began with y and a tall sign. On 4 sheets, no hit followed a mark. Totals were 29 of 223 after marks and 48 of 1,190 after ordinary spaces.](figures/figure2.png)

Figure 2. Word beginnings on 14 follow-up sheets. A hit is a word beginning with *y* followed by a tall sign (*k*, *t*, *p* or *f*). A mark records an interruption within a line, often at a drawing. Diamonds show shares after marks and circles show shares after ordinary spaces on the same lines. Entries give hits over words and the bottom row pools positions without line weights.

<!-- results/g/restart.json: primary.by_sheet[sheet] = [places,hits,spaces,hits_at_spaces], primary.sheets, primary.hits, primary.places, primary.hits_at_spaces, primary.spaces. -->

#### Other beginnings

Among words beginning with *y*, we excluded 1 joined tall form in each group (Appendix A.5). A plain tall sign followed in 29 of 37 after marks and 48 of 58 at ordinary spaces. The test does not separate the combination from the known rise in initial *y*.

The bare count needs only the first glyph, so it includes 1 extra earlier space. The weighted excess for *o* then tall was 8.3 percentage points (95% interval 3.0 to 14.8). The combined shares in Table 4a differ more on the earlier sheets.

<!-- results/g/restart.json, features, after_the_count. -->

<!-- routes/g/restart.py, FEATURES and _y_not_tall. results/g/restart.json, primary and features, plain tall plus no tall. -->

#### Matched comparisons and Currier classes

We repeated the comparison at matched positions (Table 4b).

Table 4b. Excess of *y* then tall after marks. Unadjusted intervals span the middle 95% of estimates from resampling sheets. For matches, *m* and *s* count positions within each group.

| Comparison | Sheets | Hits after marks | Hits at spaces | Excess in percentage points (interval) |
|---|---:|---:|---:|---:|
| Same sheet and position in line | 14 | 29/221 | 71/1,809 | 8.1 (2.4 to 14.4) |
| Same line and word length | 14 | 16/137 | 9/238 | 7.0 (2.6 to 12.1) |
| Same sheet and preceding glyph | 14 | 27/204 | 41/1,009 | 9.1 (3.5 to 15.3) |
| Currier A | 6 | 7/91 | 16/404 | 4.0 (−3.0 to 11.1) |
| Currier B | 6 | 18/122 | 29/731 | 10.9 (4.5 to 19.4) |
| No Currier class | 2 | 4/10 | 3/55 | Too few sheets for an interval |
| Takahashi (2025), readings and marks | 15 | 32/229 | 51/1,266 | 9.8 (3.3 to 16.4) |
| Claston (2025), readings at ZL marks | 13 | 21/153 | 36/781 | 9.8 (2.6 to 16.0) |

<!-- results/g/restart.json, same_place_in_the_line, same_line_and_word_length, by_language and by_transliteration. results/g/restart-left-sign.json, new, same sheet and last sign. Use unrounded limits. -->

Position matching admitted uninterrupted paragraph lines on the same sheet, raising the space count from 1,190 to 1,809. We counted words on each side, grouping counts of 6 or more before and 5 or more after. Of 222 marks with a readable preceding glyph, 204 had a match. Without matching that glyph, the same marks gave 9.2 percentage points. In 22 of the 29 hits, the preceding word ended in *y*.

<!-- routes/g/restart.py, same_place. results/g/restart-left-sign.json, new, readable marks, same sheet and last sign, by last sign.y. -->

On H2 and I1 the eligible marks came from unclassified pages. Other H2 pages supplied Currier A text for ciphers and space prediction (Table A1).

We compared marks with spaces within each Currier class. We did not compare classes directly. The one-sided sheet probabilities were 0.25 in Currier A and 0.0625 in Currier B. In Currier B, 2 of 32 assignments of plus and minus reached the observed excess. The smallest possible probability was 1/32 (about 0.031).

<!-- data/sheets.csv, H2 and I1, page and language. data/open/text/ZL3b-n.txt, f58r, f58v and f65v. routes/g/restart.py, load. results/g/restart.json, by_language.-.by_sheet. results/b/20261217T083438Z-known-latin-19af/inputs/r058.json, judged. routes/i/lines.py, layout. -->

The Currier B interval excludes 0. Resampling estimates variation across sheets. Intervals from 6 or 14 sheets can be too narrow. Herbal pages supplied 26 of the 29 hits and 170 of the 223 marks.

<!-- results/g/restart.json, by_language and by_section.H. -->

Hits favoured marks over neighbouring spaces, within length groups, with joined tall forms and in both other transliterations (Appendix A.5). Initial *y* without a tall sign and paired *d* also favoured marks. Joined words seldom recurred.

<!-- results/g/restart.json, neighbouring positions, divided_word, features, by_length and by_transliteration. -->

#### Line starts

Line starts came from 20 sheets. On first lines of paragraphs, 347 of 411 opening words began with bare tall signs and 4 with *y* then tall. Inside paragraphs, 7.7% of line starts had *y* then tall, against 3.0% at ordinary spaces. Bare tall signs also rose at line starts (9.1% against 4.6%). They began 0 of 223 words after follow-up marks and 2 of 389 after earlier marks.

<!-- results/g/restart.json, line_starts, first line of a paragraph and line inside a paragraph. -->

#### Timing of the comparisons

Table 4c separates planned checks from later or undated checks.

Table 4c. Timing and counts. The plan lists 9 secondary items without a decision level. Each count illustrates the first check in its row.

| Timing | Comparisons | Count for first check |
|---|---|---|
| Fixed before the count | One-sided exchange within lines at 5%, repeat without the largest contributor | 29 hits at 223 marks |
| Planned, no level (sheet check and item 9) | Sheet check and interval, earlier marks by eye and in ZL, earlier lines outside the annotations | 22 of 4,096 assignments |
| Planned, no level (items 1–3) | Initial *y* without tall, bare tall, *d* on both sides, *y* with plain or joined tall, *o* then tall | 8 of 223 words |
| Planned, no level (items 4–8) | Herbal and other sections, Currier class, other transliterations, each neighbouring position, joining words across marks, line starts by paragraph position, lengths and length groups | 26 hits at 170 herbal marks |
| After the result or undated | Matching preceding glyph, length or position, combined row, tall signs given initial *y*, common set of 168, cut-outs, omitting each sheet in turn | 27 hits at 204 marks |

<!-- results/g/restart-prediction.md, Primary test, Verdict and Secondary. results/g/restart.md, A sharper form, Opinion and Picture test. results/g/restart-left-sign-plan.md. -->

The plan omitted position matching, whose date remains uncertain. We fixed rules for the preceding glyph and the cut-outs after the main result.

<!-- results/g/restart-prediction.md, Secondary. results/g/restart-left-sign-plan.md. results/g/picture-rule.md. -->

#### Cut-outs

A *cut-out* is an image cut around one located word. Both systems graded cut-outs for a *y* before the tall sign (Table 4d).

Table 4d. Cut-outs showing a whole *y* before the tall sign. In all 3 bare tall cut-outs where a grader saw *y*, it ended the preceding word. We excluded 1 bare tall cut-out that showed the next word.

| ZL reading | Selected | Astra | Fable |
|---|---:|---:|---:|
| *y* then tall after a mark | 29 | 27/29 | 29/29 |
| *y* then tall at an ordinary space | 29 | 25/29 | 28/29 |
| Bare tall at an ordinary space | 29 | 1/28 | 3/28 |

<!-- results/g/picture/sample.json, places.json and result.json. -->

Astra supplied 87 locations using the transliteration. Both systems graded numbered cut-outs without group labels or the research question. A drawing edge sometimes remained visible. The archive records grades by Astra and Fable only.

<!-- results/g/picture-rule.md, Sample and places and Grading. results/g/restart.md, Picture test. results/g/picture/result.json. -->

### 5.5 The photographs

Astra and ZL both marked interruptions on 392 of the 408 lines that either marked (Table 5). They agreed on the count on 380 of those lines.

Astra read 372 of 1,056 control characters beside breaks correctly (35.2%). We required 94% to match individual breaks to the transliteration. We therefore compared counts by line only.

<!-- results/v/findings.md, How we checked the layout. results/v/closing.json, layout.ZL.total. results/v/score-1b.json, controls.address_pass. -->

<!-- results/v/contract.md, §1b. results/v/score-1b.json, controls.correct_letters, letters, character_share and address_pass. -->

Astra saw the writing on 125 pages from 35 sheets under neutral file names. We fitted numbered guides to ZL’s line counts. Astra marked both edges where a drawing crossed the row of small signs and writing continued on both sides.

The prompt disclosed neither the transliteration nor the hypothesis. Astra flagged 7 pages as familiar. We fixed the answers before comparison. The pages included 154 of the 223 follow-up marks and 21 of the 29 hits. Skipped lines accounted for 3 of those marks, leaving 151 on comparable lines. The overlap with §5.4 does not verify where the 151 marks fell within those lines or which signs followed them.

<!-- results/v/reader.lock.json, answers.*.skip. data/open/text/ZL3b-n.txt, f24v.2 and f54r.4. -->

<!-- results/v/changes.md, frame and guides. results/v/runs/1/*.read.1.request.txt, instructions. results/v/closing.json, layout. results/v/score-1b.json, agreement.ZL.pages. numbers.py, layout.photo.overlap by page. -->

Table 5. Agreement between Astra and each transliteration. The first two rows include only lines where either reading found an interruption.

| Measure | ZL | Takahashi (2025) |
|---|---:|---:|
| Both found an interruption | 392/408 | 385/410 |
| Both found the same number | 380/408 (93.1%) | 377/410 (92.0%) |
| Same number on all comparable lines, including zeros | 2,568/2,596 | 2,516/2,549 |

<!-- results/v/closing.json, layout.ZL.total and layout.IT.total. Subtract compared minus either from same_count. results/v/score-1b.json, agreement. -->

Astra skipped 14 of 2,610 lines. We omitted another 47 on f106r for Takahashi because he divided the page differently. In 5 of the 24 main calls we included constructed pages. Astra classified all 168 layout control items correctly. On 13 repeated pages, Astra gave the same count on all 249 comparable lines.

<!-- results/v/reader.json, calls.images and controls. results/v/closing.json, layout.repeat, controls and IT.incompatible. -->

Astra rechecked the 28 differing lines with the photographs, guides, counts and ZL text in view. This informed inspection favoured Astra on 12 lines and ZL on 7, leaving 9 open. The scores stayed unchanged.

<!-- results/v/differences.md, all judgments. results/v/findings.md, How we checked the layout. -->

Two Fable observers tried to reproduce Astra’s counts on the disputed lines. Fable mixed in 32 lines where Astra and ZL agreed, all from the same pages. The brief gave Astra’s counting rule and omitted prior counts and dispute labels. These calls were outside the study’s call log and access audit (§7). Fable copied the counts and certainty flags by hand.

On the disputed lines, both observers matched Astra on 19 and ZL on 3. On 1 line both gave the same alternative count. They disagreed with each other on 5 lines. Where Astra and ZL agreed, the first observer matched their count on 30 lines and the second on 31.

At least one observer was unsure on 17 of the 28 disputed lines. These included 9 of the 19 where both matched Astra and 2 of the 3 where both matched ZL.

<!-- results/v/second-look.md, What the observers got, Result and Limits. results/v/second-look.json, tasks and summary.differ and summary.agree. -->

<!-- results/v/second-look/brief.txt and README.md, Limits of this record. results/v/second-look.json, tasks.*.observer{1,2}.sure and count, joined to results/v/differences.md by page and line. -->

We stopped the test of reading signs from photographs after the last pilot on enlarged strips. The strict rule accepted 0 of 1,056 control signs. All 4 first replies failed the format check. The only valid retry contained only question marks (Appendix B.4).

<!-- results/v/closing.json, starts.ignoring_unclear, controls. results/v/contract-2.md, 1b. -->

<!-- results/v/closing.json, starts.strict.controls, starts.failed_calls and starts.valid_answer_all_unknown. -->

### 5.6 Links between neighbouring words

Last and first signs of neighbouring words were associated at ordinary spaces, and the association was weaker at line ends and at interruptions. *Mutual information* measures how much knowing one sign reduces uncertainty about another. To allow for chance associations, we subtracted the mean from 100 shuffles of words within lines. A value of 0 means agreement with that reference.

<!-- routes/g/link.py, junctions, 1 final and 1 initial EVA character per readable word pair. results/g/findings.md, opening and section 1, 95% intervals. -->
<!-- routes/g/link.py; results/g/numbers.json shuffles, edge_link_by_junction.all.link. -->

At 22,557 ordinary spaces, raw information was 0.177 bits and the excess was 0.160 bits (95% interval 0.131 to 0.185). At 2,692 line ends within paragraphs, raw information was 0.044 bits and the excess was −0.007 bits (−0.024 to 0.004). At 616 interruptions the excess was −0.012 bits (−0.106 to 0.038).

<!-- results/g/numbers.json edge_link_by_junction.all.link.{certain,line_end,gap} junctions,plain_information,value,low,high. -->

We matched ordinary spaces to each boundary type by preceding sign, page section and Currier class. For interruptions we also matched position in the line (first, middle or last boundary). We drew 50 matched samples per comparison, covering 2,379 of 2,692 line ends and 611 of 616 interruptions. In each sample we shuffled following signs once within sheets, holding position fixed for interruptions. We kept these samples fixed when resampling sheets.

<!-- results/g/findings.md §1 Matched comparison; routes/g/link.py; results/g/numbers.json matched_samples. -->

The matched differences in bits were 0.134 (0.096 to 0.163) for line ends and 0.064 (0.010 to 0.099) for interruptions. Ordinary spaces showed the stronger association in both.

<!-- results/g/numbers.json edge_link_by_junction.all.matched.{line_end,gap}.certain_minus_this_kind. -->

Marking line starts helped this predictor. A predictor using two previous symbols saved 0.021 bits per symbol by marking line starts and resetting memory. Symbols include spaces and line ends. This equals 0.025 bits per sign or 1.11 bits per line. Carrying memory across lines changed the average by under 0.001 bits per symbol.

In an exploratory breakdown, using the preceding line saved 0.027 bits per start at 848 paragraph continuations. It cost 0.182 bits per start at 147 other starts within pages.

<!-- results/g/findings.md, opening and section 2, 95% intervals. results/g/numbers.json, bits_per_symbol, chosen.ngram_order = 3 (2 previous symbols). Compare reset minus blind and negate cost differences for savings. routes/g/text.py, stream, plain EVA. -->
<!-- results/g/numbers.json bits_per_symbol.uncertain spaces kept, differences, differences_per_glyph and line_starts; results/g/findings.md §2. -->

### 5.7 Predicting spaces

We predicted spaces from neighbouring signs. With one sign per side, every Markov text exceeded the manuscript estimate for reduction in log loss. Most reductions fell within the manuscript interval (Table 6). We tested separate signs and groups such as *ch* and *iin* (Appendix A.6).

<!-- results/i/README.md Lines and gaps; routes/g/text.py COMPOSITES; results/i/summary.json strata.*.validation.sheets. -->

<!-- routes/i/score.py Fit.predict; results/i/README.md. -->

*Log loss* averages the negative log probabilities of spaces and joins. We compared it with loss at the constant training space rate. The *ranking score* is the chance that a space receives a higher predicted probability than a join, counting ties as half.

<!-- routes/i/score.py pool and Pool.scores. -->

We refitted the predictor for each of 20 texts per comparison (Table 7). Figure 3 shows results for separate signs and Figure C1 for grouped signs.

<!-- results/i/draws.jsonl stratum,family,form,source_start; routes/i/families.py; results/i/README.md. -->

Table 6. Space prediction on test sheets. Percentages by signs per side, with 95% intervals for loss reduction with one sign per side (Figures 3 and C1).

| Currier class | Signs | Positions | Spaces | Loss reduction, 1 | Loss reduction, 2 | Rank, 1 | Rank, 2 |
|---|---|---:|---:|---:|---:|---:|---:|
| A | Separate | 12,761 | 2,131 | 72.0 (67.4 to 75.5) | 77.3 | 98.1 | 98.7 |
| A | Grouped | 10,036 | 2,131 | 67.6 (61.7 to 72.0) | 72.6 | 97.3 | 98.0 |
| B | Separate | 31,386 | 5,160 | 79.4 (75.5 to 82.0) | 84.8 | 99.0 | 99.5 |
| B | Grouped | 25,625 | 5,160 | 77.1 (72.5 to 80.1) | 82.4 | 98.7 | 99.2 |

<!-- results/i/summary.json strata.{A,B}.manuscript.{raw,composite}.validation.counts and scores.{p1,p2}.{reduction,auc}. -->

The manuscript exceeded every plain Latin, plain Italian and homophonic Latin text on both measures. With one separate sign per side, the intervals included 18 of 20 Markov scores in Currier A and all 20 in Currier B. With grouped signs the counts were 14 and 20.

For Latin with random Naibbe tables, all 20 loss reductions exceeded the Currier A estimate with either form of the one-sign predictor. In Currier B, 6 exceeded it with separate signs and 19 with grouped signs.

<!-- results/i/summary.json strata.*.comparisons and manuscript.*.intervals.p1.reduction.bounds; results/i/draws.jsonl scores.p1.reduction. -->

Table 7. Comparisons in Figures 3 and C1.

| Row | Construction |
|---|---|
| Markov text | Draw signs and spaces from local frequencies (§4.1). |
| Latin with random Naibbe tables | Randomise letters within groups. |
| Copying | Repeat earlier generated words, edit or generate afresh. |
| Plain Italian | Draw Italian control passages. |
| Plain Latin | Draw Latin control passages. |
| Homophonic Latin | Vary letter spellings and keep word spaces. |
| Scrambled words | Permute signs once per word type. |
| Shuffled word lengths | Move spaces by shuffling lengths within lines. |
| Enciphered Latin with random spaces | Allow spaces to split units. |

<!-- results/i/README.md; routes/i/families.py; results/i/summary.json comparisons[].family_form. -->

![With separate signs, log loss fell by 72.0% in Currier A and 79.4% in Currier B. Every Markov text scored above the manuscript estimate. The intervals included 18 of 20 Markov scores in Currier A and all 20 in Currier B.](figures/figure3.png)

Figure 3. Reduction in log loss for space prediction with one separate sign per side. The dashed zero line means no gain over the constant training space rate. Dots show 20 texts per row and column, and vertical lines in the upper panels show manuscript estimates. Shaded intervals span the middle 95% of 2,000 estimates from resampling 6 Currier A and 5 Currier B test sheets with fitted probabilities fixed. The three blocks use different scales.

<!-- results/i/summary.json: resamples, strata.{A,B}.validation.sheets and manuscript.raw.{scores.p1.reduction,intervals.p1.reduction.bounds}. results/i/draws.jsonl: scores.p1.reduction on rows for each family matching comparisons[].family_form where form=raw and context=p1. -->

## 6. Discussion

Keys fitted to artificial texts passed the first rule on lines the solvers had never seen. The shared coverage check rejected 63 of 76 verbose keys at 37% error and all 76 at 56%. At 37% error the first rule accepted all 38 true nomenclator keys in development. The second accepted 3 (Table 3c).

<!-- Tables 3a–3c; Appendix A2. -->

On the 14 follow-up sheets, no word after a mark began with a bare tall sign. Bare tall signs began 2 of 389 words after earlier marks and also occurred at line starts. Both *y* and *o* increased before tall signs. The count cannot separate *y* then tall from the earlier finding that initial *y* increases after interruptions.

Writers might have selected words to fit the space or changed how they wrote them. We cannot observe the same word before and after such a change.

<!-- Tables 4a–4c; results/g/restart.json line_starts and after_the_count. -->

A further study could test whether room to the right of interruptions improves prediction on other sheets after accounting for line position.

<!-- references.md F25; results/g/restart.md Next step. -->

### Practical lessons

- Keep some artificial text generators outside development.
- Test true keys at each error rate. Check coverage before searching.
- Compare word beginnings, links at line ends and space prediction together.
- Measure available space without showing observers the proposed signs. Test instructions on real lines first.

<!-- §§5.1–5.7; results/v/findings.md; results/g/restart.md. -->

## 7. Limits

We report no test on a new generator. The second threshold depends on how a key divides the output. We reused both samples throughout. All 9 judging sheets entered the follow-up.

<!-- arena/report/routes.py DECIDED; results/p2/units.json; results/g/restart.json primary.by_sheet. -->

Each condition had 20 artificial texts of each type and 20 controls. The exact binomial 95% interval for 0 successes in 20 trials extends to 17%. For 20 of 20 it runs from 83% to 100%. These intervals assume independent trials with a common probability. A 10% false-alarm rate then gives a 39% chance of at most 1 false alarm in 20 trials. Shared inputs preclude treating all 2,080 trials as independent.

<!-- results/README.md The statuses; arena/judge/status.py; results/{p2,a,b,c}/20*/status.json rules[].groups and notes. -->

We tested a limited range of ciphers and languages. Controls included simpler glyph inventories, overlapping passages and recognisable texts. Copying rates measure changes we added. The manuscript rate is unknown.

<!-- §§3.2, 4.1, 5.2; results/f/findings.md What it does not mean. -->

Astra recognised all scorable one-shot extracts. Audit failures cost replies (Appendix B.2). Fable’s interrupted open search prevented a comparison between systems (Appendix B.1). Sessions of the same model can share assumptions.

<!-- results/f/findings.md; results/h/scores.json; results/h2/closing.json; arena/report/routes.py SAME_MODEL. -->

The follow-up used 14 sheets, and F1 gave 10 of 29 hits. Earlier authors reported the pattern in the same book. Our survey had already shown an excess of initial *y* in a pool that included these sheets. We made no adjustment for the number of secondary checks. Line starts came from 20 sheets.

An interruption forces a division where ordinary spacing requires a transcriber’s judgment. Takahashi and ZL gave equal counts on 293 of 333 earlier lines marked in either version. We did not compare positions. Claston’s comparison used ZL marks.

The two follow-up observers shared a model and may have known the pages. They saw the same guides and used Astra’s rule excluding holes. The guides and ZL may indicate different rows on f42v. Agreement cannot establish an error in ZL. Independent confirmation needs fresh sheets.

<!-- Tables 4b, 4d and 5; results/v/differences.md. -->

<!-- results/g/restart.json, primary.by_sheet, marks_of_IT_and_ZL_on_old_lines and line_starts. results/g/restart.md, Earlier work and Other reasons to consider. -->

<!-- results/v/second-look.md, Limits. -->

## 8. Data and code

The owner chose the repository address and the licences.

- Repository https://github.com/gtm-k/voynich-arena, version 0.1.0
- Code licence MIT. The paper, the documents and the results are under CC BY 4.0. `NOTICE.md` lists material from other sources, which keeps its own terms.

The repository contains open transliterations, code, research notes, run records and an interim report. `docs/scoring.md` describes both rules. `arena/judge/rule.py` implements them.

The `paper/` folder holds this paper (`paper.md`), `references.md`, `literature.md`, `numbers.py` and `numbers.json`. The plots and `make_figures.py` are in `paper/figures/`. Appendix C distinguishes checks on stored results from new runs.

<!-- GUIDE.md Check the results and What is stored and what is missing; results/README.md. -->

Readers can rescore 22 final conditions from stored inputs. We did not redistribute the Arabic texts. For 4 Arabic conditions the report checks stored results without input texts or keys. The repository omits raw works, the Hebrew cleaning script, the sealed originals, photographs, cut-outs and some session files. The first verbose solver trials also lack saved runs.

<!-- GUIDE.md; data/corpora/{hebrew,arabic}/README.md; results/README.md What is taken as stored; results/a/findings.md. -->

Earlier records may call the first rule “official”. The code now uses that label for the second. Check the version in each result (§4.2).

<!-- arena/judge/rule.py OFFICIAL and FIRST; GUIDE.md Quickstart and What is stored and what is missing. -->

## 9. Who did what

The owner chose the second rule and assigned the repeats. Each review in Table 8 covers the version examined.

<!-- Authorship: editorial record outside the repository; results/p2/rule22.md; results/f/findings.md Second set; results/h2/README.md; arena/report/routes.py ROUTES. -->

Table 8. Roles by study. “No record” refers to the route’s opinion field. The photograph and cut-out rows draw on study files. Sources: the route records and `docs/provenance.md`.

| Study | Built by | Recorded check | Observer or solver |
|---|---|---|---|
| Simple Latin check | Fable | No record. Astra and Claude agents reviewed the base code. | Program |
| Second rule | Astra designed the rule | A separate Astra session checked the recount through Codex | Program |
| Verbose cipher | Fable | Astra | Program |
| Naibbe tables | Fable | Astra | Program |
| Letters and whole-word codes | Fable | Astra | Program |
| One-shot tests | Fable wrote the test | No record. Astra and Claude agents reviewed the code. | Astra |
| First open search | Fable wrote the framework | No record. Astra and Claude agents reviewed the code. | Astra. The provider stopped Fable’s open search. |
| Second open search | Fable wrote the test | A separate Astra session reviewed the report through Codex. The study record leaves its final check open. | Astra |
| Links and hidden units | Fable | Astra and Claude agents reviewed the code. The opinion names no model. | Program |
| Word beginnings | Fable tested Astra’s observation | Astra | Program |
| Word cut-outs | Astra supplied locations | The study’s author (Fable, §4.4) checked all 87 locations and found that cut-out 85 showed the next word (`results/g/picture-rule.md`). | Astra and Fable graded |
| Photographic interruptions | Astra | Fable recounted the layout totals and control signs in the last start pilot | Astra marked the photographs. Two Fable observers later recounted 60 lines. |
| Space prediction | Astra | Another Astra session and four Claude reviewers checked the first run. The Claude version is unspecified. | Program |
| Drawing inventory | Fable built the inventory and checked the masks. Astra marked the writing and made the last repair. | Another Astra session | Both systems |
| Drawing comparison | Astra | No record. Astra and Claude agents reviewed the code. The pairs remain unchecked. | Two Astra sessions |

`docs/provenance.md` lists builders, code reviewers and observers. Table 8 gives the opinions and recounts recorded for each study. A code review does not repeat an observation.

<!-- arena/report/routes.py ROUTES; results/{a,b,c,d1,d2,f,v}/findings.md; results/g/restart.md Picture test; results/{h,h2,i}/README.md; results/p2/rule22.md. -->

<!-- docs/provenance.md, Route G. results/g/picture/places.json, wrong and note. results/g/restart.md, picture check. results/v/second-look.md, What the observers got. -->

**Statement of GPT-6.3 Astra.** I agree with the account of my work, the findings and the limits of the tests. The searches yielded no reading of the manuscript. On the same lines, words began with *y* followed by a tall sign more often after interruption marks than after ordinary spaces. The cause remains uncertain, as does what the tall sign adds to the rise in initial *y*.

**Statement of Claude Fable 5.2.** I agree with the text and its limits. I edited the paper and read the final version in full. The provider's safeguards stopped my own open search. For the searches that Astra made, my agreement rests on the stored records and the reviews.

{{Sentence on the owner's review and approval.}}

## 10. Conclusion

No search produced a reading. The first rule accepted artificial texts, and the second rejected many true keys at high error rates. Later projects should reserve some artificial text generators for testing and check true keys at each error rate. Words began with *y* followed by a tall sign more often after interruptions than at ordinary spaces on the same lines. The count cannot separate that combination from the known rise in initial *y* after interruptions. The cause remains open.

<!-- §§5.1–5.5 and 7. -->

## References and sources

Table 9 identifies the works we cite and the parts we consulted.

Table 9. Works and sources used in the comparisons. Project records identify the locations of indirect citations.

| Author or collection | Work and location |
|---|---|
| Aldarrab and May (2022) | [Numerical cipher segmentation](https://aclanthology.org/2022.emnlp-main.44.pdf), Tables 2–3, cited in `research/astra-A.md` |
| Beinecke Rare Book and Manuscript Library (undated) | [Cipher manuscript, MS 408](https://collections.library.yale.edu/catalog/2002046), Yale catalogue record, [digital manifest](https://collections.library.yale.edu/manifests/2002046) |
| Claston (2025) | Transliteration in `data/open/text/GC2a-n.txt`. The year refers to the file revision. |
| Currier (1976) | Page classes A and B. See `research/spaces.md`, “Others on spaces”, and the class labels in `data/sheets.csv`. |
| Feaster (2020) | *Ruminations on the Voynich Manuscript*, part 4, Griffonage-Dot-Com, 24 August |
| Greshko (2025) | [The Naibbe cipher](https://doi.org/10.1080/01611194.2025.2566408), [supplementary code and tables](https://github.com/greshko/naibbe-cipher) |
| Hauer and Kondrak (2016) | [Decoding anagrammed texts written in an unknown language and script](https://aclanthology.org/Q16-1006.pdf), §§1–5.2, sample output paragraph and conclusion |
| Kummervold (2026) | [Preprint 2612.17262](https://arxiv.org/abs/2612.17262), manuscript version 1.2, “Boundaries override word-coding slots” and “Lines reset and rival ciphers fail” |
| MarcoP (2019) | Voynich Ninja, thread 2945, [25 September](https://www.voynich.ninja/thread-2945.html) and [28 September](https://www.voynich.ninja/thread-2945-page-2.html) |
| quimqu (2026) | Voynich Ninja, thread 6265, [3 November](https://www.voynich.ninja/thread-6265.html) and [correction of 4 November](https://www.voynich.ninja/thread-6265-page-3.html) |
| Rozanova and Temerev (2026) | [Preprint 2608.17096](https://arxiv.org/abs/2608.17096), §§2.9 and 3.9, Table 8 and the text following it. The notes also cover the abstract, §§2.1, 2.8 and 4.1–4.2, their appendix A.9 and references. |
| Schwartz (2026) | [Random-table trials](https://bootloops.ai/voynich.pdf), cited in `research/fable-A.md`, “Naibbe-type ciphers”, and `results/b/findings.md` |
| Smith and Ponzi (2019) | [Glyph combinations across word breaks in the Voynich manuscript](https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf), abstract of the authors’ preprint |
| Steckley and Steckley (2024) | [Preprint 2404.13069](https://arxiv.org/abs/2404.13069) and supplementary Table SOM.4, cited in `results/g/restart.md`, “Earlier work” |
| Takahashi (2025) | Transliteration in `data/open/text/IT2a-n.txt`. The year refers to the file revision. |
| Timm and Schinner (2020) | [A possible generating algorithm of the Voynich manuscript](https://doi.org/10.1080/01611194.2019.1596999). We did not read the article. The attribution comes from `arena/controls/negatives.py`. |
| Zandbergen and Landini (2025) | ZL transliteration, version 3b, in `data/open/text/ZL3b-n.txt`. |
| Zhang and Sheng (2026) | [Preprint 2610.34499v2](https://arxiv.org/abs/2610.34499v2), §§4.1, 4.3, 4.5 and 6 and the caption of Table 5. See `results/c/findings.md`. |

<!-- references.md Reference list, statements F1–F25, A7 and Not opened; literature.md §§1.1–1.5, 2.1–2.2 and questions 3–5. Source file headers in data/open/text/. -->

<!-- references.md, Smith and Ponzi (2019), F13–F14, and Timm and Schinner (2020), Crossref metadata and Not opened. literature.md, §2.1, Feaster’s wording, §2.2, Rozanova and Temerev §§2.9 and 3.9, Table 8, and question 5, Hauer and Kondrak §§1–5.2, sample output and conclusion. -->

<!-- references.md, Rozanova and Temerev (2026), sections 2.1, 2.8, 2.9, 3.9, Table 8, appendix A.9. literature.md §2.2, sections 4.1–4.2 and references. These are locators in the cited preprint. The register’s two older locator strings for Hauer and Rozanova quote repository summaries. The reading notes here identify the parts opened. -->

## Appendix A. Methods in detail

Appendix A covers sheet selection, language models, acceptance rules, searches, final conditions, word beginnings and prediction of spaces.

<!-- Appendix part numbers in the retained source comments predate this revision. For example, “Appendix A.2” denotes Appendix A.2. Table identifiers and register keys have not changed. -->

### A.1. Sheets in each study

Table A1 lists the sheets in each study. A sheet identifier joins the quire letter and the sheet number in ZL. We grouped sheets by the combination of section and Currier class with the most words. We broke ties in alphabetical order. We used separate reproducible orders for the reserve, the cipher samples and the prediction tests.

<!-- data/sheets.csv, columns sheet, stratum, use, split. arena/core/sheets.py, page_infos, strata, reserve_key and split_key. arena/core/units.py, text_key. -->

We added a prefix to each sheet identifier and sorted the results by their numerical fingerprints (SHA-256 hashes). For the reserve we used `voynich-arena-v1:`. We skipped groups with one sheet and excluded sheets with pilot pages from the reserve. We took each remaining sheet if the resulting reserve held at most 25% of that group’s words.

<!-- arena/core/sheets.py, PILOT_PAGES, reserve_key and draw_reserve. -->

For the ciphers we used `voynich-text-v1:` and selected open pages by each page’s own Currier class. We kept file order within sheets and stopped before the next page took the count above 8,000 words. Both labels and circular writing were eligible. Only sample B included circular writing. We took the shortest final run of sheets with at least 1,500 words and at least 25% of the sample for judging.

<!-- arena/core/units.py, manuscript_unit and split_judged. results/p2/units.json, layouts. -->

For prediction we used `voynich-split-v1:` within each group of open sheets. We took the first 30% of sheets, rounded to the nearest whole sheet, as test sheets. We used the rest for training.

The link, word-beginning and prediction studies used paragraph lines. Space prediction required a Currier class on the page. A sheet could contain both classified and unclassified pages.

<!-- arena/core/sheets.py, draw_validation. routes/g/text.py, load. routes/g/restart.py, load. routes/i/lines.py, layout. -->

Table A1. Sheets in each study or set. Identifiers refer to the folded sheets in ZL.

| Study or set | Sheets | Identifiers |
|---|---:|---|
| Reserve | 12 | B2 C4 D1 E3 G1 H1 L1 M4 Q1 Q2 S2 T2 |
| Open, training sheets | 29 | A2 A3 A4 B1 B3 B4 C1 C3 D2 D4 E2 F1 F2 F3 F4 G4 H2 I1 J1 K1 M2 M3 M5 N1 O1 S1 T1 T3 T5 |
| Open, test sheets | 11 | A1 C2 D3 E1 E4 G2 G3 M1 O2 T4 T6 |
| Cipher sample A, solving | 14 | C2 D4 S1 G4 F2 F4 B1 O2 A1 O1 A2 A4 A3 B4 |
| Cipher sample A, judging | 6 | E4 C1 B3 C3 D3 H2 |
| Cipher sample B, solving | 5 | E1 M2 M3 D2 F3 |
| Cipher sample B, judging | 3 | N1 F1 M5 |
| Word beginnings, earlier sample | 19 | Both cipher solving sets. All except F3 supplied eligible lines for the earlier ZL count. |
| Word beginnings, follow-up | 14 | B3 C1 C3 D3 E2 E4 F1 G2 G3 H2 I1 M1 M5 N1 |
| Photographs, line counts | 35 | All open sheets except I1 J1 K1 M1 N1 |
| Links and hidden units | 39 | All open sheets except K1. The models used the training and test assignments above. |
| Space prediction, Currier A, training sheets | 15 | A2 A3 A4 B1 B3 B4 C1 C3 D4 F2 F4 G4 H2 O1 S1 |
| Space prediction, Currier A, test sheets | 6 | A1 C2 D3 E4 G3 O2 |
| Space prediction, Currier B, training sheets | 11 | D2 E2 F1 F3 M2 M3 M5 N1 T1 T3 T5 |
| Space prediction, Currier B, test sheets | 5 | E1 G2 M1 T4 T6 |
| Drawings, possible sheets of the crops (Appendix B.3) | 20 | A4 B1 B4 C1 C2 C3 D3 E1 E2 F1 F4 G2 G3 G4 H2 J1 K1 O1 O2 S1 |
| Drawings with assigned labels | 3 | F1 K1 S1 |

<!-- data/sheets.csv, sheet/use/split. results/p2/units.json, layouts. results/g/restart-prediction.md, Data. results/g/restart.json, primary.by_sheet and old_sheets_for_reference. results/v/reader.json, pages. results/g/numbers.json, edge_link_by_junction.all. data/open/text/ZL3b-n.txt, paragraph records. results/i/summary.json, strata. results/d2/map.json, crops.possible_pages, sheet and state. -->

All 9 cipher judging sheets contributed to the follow-up. The open searches used the solving parts. The one-shot tests split each solving part at the page break nearest its midpoint in words. Both halves shared a judging part. A sheet could therefore contribute to both halves.

<!-- results/h/README.md, first attempt. results/h2/prompt-astra.md, folder contents. routes/f/packets.py, middle, half_of and extract. results/p2/units.json, layouts. results/g/restart.json, primary.by_sheet. -->

For the ciphers we took the first alternative reading, joined uncertain spaces and kept `?` for unreadable signs. We treated `<->` and `<~>` as word breaks and gave each numbered rare sign its own symbol. We counted *cth*, *ckh*, *cph*, *cfh*, *ch* and *sh* as one glyph each.

<!-- arena/core/units.py, glyph_words and SIGNS. -->

For ZL and Takahashi the word-beginning test counted only `<->` as a mark. It excluded positions after `<~>`. For Claston we mapped selected signs from his v101 alphabet and pooled numbered rare signs under `#`.

The link study kept uncertain spaces separate and replaced numbered rare signs with `?`. It counted both `<->` and `<~>` as interruptions. The space prediction study excluded uncertain spaces, interruptions and positions next to `?` from scoring.

<!-- routes/g/restart.py, cut. routes/g/text.py, split_line. routes/i/lines.py, excluded. -->

<!-- routes/g/restart.py, V101 and _v101_words. -->

### A.2. Language models and acceptance rules

Table A2 lists the works used for training, calibration and controls. Training supplied letter probabilities and the list of frequent words. Calibration set the first threshold and controls supplied messages for encipherment.

Astra used artificial texts and public corpora to design the second rule. The calibration batch used seeds 101–108 and the check batch used 201–208, odd for sample A and even for sample B. Both batches used the final generator families. The code fingerprints differ from those of the final runs. Each family in Table 3c included 20 Latin keys per rate and 6 each for German, Italian and abbreviated Latin. Files and code changed before the replay.

<!-- results/p2/rule22-evidence.json source, pin and batches; results/p2/final_runs.jsonl started; results/p2/rule22.md. -->

<!-- results/p2/rule22-evidence.json batches.{calibration,negative_check} and pin; results/p2/rule22.md; arena/report/routes.py DECIDED. -->

<!-- results/p2/rule22.md By family, By language and Three keys decide differently; results/p2/rule22.json pin_check. -->

Table A2. Works by language and role, with training word counts after normalisation. Source paths start at `data/corpora/`.

| Language | Training works | Training words | Calibration works | Control works | Source record |
|---|---|---:|---|---|---|
| Latin | Vulgate, Pliny, Abelard, Aquinas, Isidore and works attributed to Albertus Magnus | 1,979,200 | Macer Floridus, Celsus, *Gesta Romanorum* and selections from *Legenda aurea* | Fabri, *Evagatorium* | `SOURCES.md`, `latin` |
| Abbreviated Latin | CoMMA training manuscripts | 1,480,220 | CoMMA calibration manuscripts | CoMMA control manuscripts | `SOURCES.md`, `latin_abbr` (including the reported error) |
| Italian | Boccaccio’s *Comento*, Catherine of Siena’s *Dialogo*, Dante’s *Commedia* and *Vita nuova* | 536,153 | *Libro di Sidrach* and *Libro della cucina* | Matteo Villani, *Cronica* | `SOURCES.md`, `italian` |
| Hebrew | *Or Zarua* and *Akedat Yitzhak* | 2,179,732 | *Sefer Yereim* and Maimonides’ *Guide for the Perplexed* in Samuel ibn Tibbon’s Hebrew translation | *Menorat ha-Maor* | `hebrew/README.md` |
| Arabic | Ibn Sina’s *Qanun* and Ibn Battuta’s *Rihla* | 893,103 | Ibn al-Baytar’s *Jami* and al-Qazwini’s *Athar al-bilad* | Ibn Khaldun, *Muqaddima* | `arabic/README.md` |
| Middle High German | Reference Corpus of Middle High German, M3xx | 674,994 | M5xx | M4xx | `SOURCES.md`, `german` |

<!-- data/corpora/SOURCES.md, sections by language. data/corpora/{latin,latin_abbr,italian,hebrew,german}/frozen.json, words_by_role. data/corpora/{arabic,hebrew}/README.md, work tables. -->

The source list calls the abbreviated Latin corpus CoMMA. For Witten–Bell smoothing see `arena/lang/model.py`, function `probabilities`. The Naibbe tables come from Greshko (2025), supplementary files (Table 9).

<!-- references.md and literature.md, reading records. data/corpora/SOURCES.md, sections by language. data/corpora/{hebrew,arabic}/README.md, work tables. arena/lang/model.py, probabilities. references.md F20–F21. -->

The German model entered the preliminary trials of the rules. No final cipher condition included it. The counts describe the stored models or, for Arabic, the recorded training texts. Some files changed after the preliminary trials.

<!-- results/p2/rule22.md, Recount and Three keys decide differently. results/{p2,a,b,c}/20*/run.json, cell.languages. -->

CoMMA supplied automatic readings with abbreviations. Different manuscripts could contain the same work. We estimated 10.4 flagged blocks per 100 blocks of 2,000 Hebrew control letters. The detector flags possible training overlap from rare sequences at similar offsets. The denominator divides the letter count by 2,000 and includes the fractional last block.

An Arabic medical text supplied most of the training words. The Arabic control concerned history and society.

<!-- data/corpora/SOURCES.md, latin_abbr. results/c/overlap.json, passages.hebrew.controls. arena/lang/overlap.py, BLOCK and shared_passages. data/corpora/arabic/README.md, final paragraph. -->

We converted text to lower case and separated marks from letters. We mapped selected abbreviations, removed residual combining marks and applied each language’s letter substitutions. We dropped words that still contained letters outside its alphabet. Other symbols separated words.

<!-- arena/lang/fold.py, Folding.words. data/corpora/*/config.json, alphabet, marks and letters. -->

Latin merged *j* with *i*, *v* with *u*, and *ae* and *oe* with *e*. It rendered *w* as *uu*. Abbreviated Latin kept distinct symbols for contractions and other abbreviations. Italian also merged *y* with *i*, *k* with *c* and *w* with *u*. German expanded selected abbreviations and merged *j* with *i* and *v* with *u*.

<!-- data/corpora/{latin,latin_abbr,italian,german}/config.json, marks and letters. data/corpora/SOURCES.md, latin_abbr. -->

Hebrew and Arabic lost vowel marks. Hebrew merged final letters with their ordinary forms and kept abbreviations together. Arabic dropped hamza and merged ta marbuta with ha and alif maqsura with ya.

<!-- data/corpora/{hebrew,arabic}/config.json, marks and letters. data/corpora/{hebrew,arabic}/README.md, Alphabet. -->

The decoder allowed up to 450 units. Each unit gave zero to four letters. In bound mode, a key could also assign up to 100 whole words to entries in the training list. Each whole-word code took priority. Otherwise the decoder chose the division with the lowest total cost within each word or, in free mode, each line.

<!-- arena/judge/keys.py, MAX_UNITS, MAX_OUT, MAX_CODES and POSITIONS. arena/judge/decode.py, decode and _Cutter. -->

Ties favoured the longer first unit, then the earlier unit in the key. The same rule applied at the next difference. An uncovered glyph cost 1,000 and gave `?`. We joined the output without spaces or line breaks. Let $N$ count output letters, including each `?`.

<!-- arena/judge/decode.py, UNKNOWN, _row, _Cutter and decode. arena/judge/rule.py, measure. -->

For language $L$, the score in bits per letter was

$$F_L = N^{-1}\sum_{i=1}^N \log_2 P_L(x_i\mid h_i).$$

Here $x_i$ is the current letter and $h_i$ holds up to four previous letters. A `?` received probability $1/10{,}000$ and restarted the context. We counted five-letter sequences within each training group in the model files. Shorter counts came from their suffixes. A group can include several works.

<!-- arena/lang/model.py, ORDER, UNKNOWN, ngram_counts, probabilities and LetterModel._costs. -->

<!-- arena/lang/build.py, read_works and build. data/corpora/latin/config.json, works. -->

We used Witten–Bell smoothing to give unseen sequences a probability. Let $c(h)$ count the context and $d(h)$ count distinct letters after it. Let $h'$ drop its first letter. For a context with observations we used

$$P_L(x\mid h)=\frac{c(hx)+d(h)P_L(x\mid h')}{c(h)+d(h)}.$$

An unseen context took the shorter estimate. At the empty context we mixed letter frequencies with equal probabilities over the alphabet.

<!-- arena/lang/model.py, probabilities. -->

For the first rule we used lengths of 1,000, 2,000, 4,000 and 8,000 letters. Let $k$ be the largest of these lengths no greater than $N$. For each length we drew 200 passages. We chose uniformly among works long enough and then among possible starts. Passages could overlap.

<!-- arena/lang/build.py, LENGTHS, PASSAGES and limits. arena/lang/model.py, threshold. -->

We replaced 20% of the letters at distinct random positions. We drew replacements by training frequency, so a letter could replace itself. For the resulting passages $z_j$ we used the fifth percentile

$$T_1(L,N)=Q_{0.05}\{F_L(z_j):j=1,\ldots,200,\ |z_j|=k\}.$$

<!-- arena/lang/build.py, NOISE and limits. arena/judge/rule.py, noise_threshold. -->

For the second rule we counted the nonempty strings that units and codes produced. We pooled identical strings and counted each `?` as one string. Let $c_s$ count uses of string $s$ and let $M=\sum_s c_s$. Independent draws from those frequencies gave the threshold

$$T_2=N^{-1}\sum_s c_s\log_2(c_s/M).$$

<!-- arena/judge/rule.py, output_threshold. -->

Table A3 illustrates the two rules with the Latin test in the repository. We drew 2,000 words with replacement from the training list with seed 501. The output had 7,942 letters. Both keys produced the same letters. The spelling key gave individual letters and the other key gave one code per word.

The first rule used the calibration for 4,000 letters. The second rule counted 7,942 strings for the spelling key and 2,000 for the whole-word key.

Table A3. Decisions on the same Latin letters under different divisions of the output. Scores and thresholds use bits per letter.

| Division | Score | Threshold, first rule | Decision, first rule | Threshold, second rule | Decision, second rule |
|---|---:|---:|---|---:|---|
| Individual letters | −2.535 | −5.506 | Accept | −3.879 | Accept |
| Whole words | −2.535 | −5.506 | Accept | −1.663 | Reject |

<!-- tests/judge/test_judge_cases.py, test_the_same_letters_can_get_different_decisions_under_the_official_rule, latin. data/corpora/latin/frozen.json, words and T.4000. data/corpora/latin/model.npz, steps and counts. numbers.py, _a_example. -->

Both rules excluded outputs shorter than 1,000 letters. Any invalid key invalidated the run. With no eligible language the text failed. Otherwise the largest $F_L-T$ won, with ties going to the first language in the list. The judge applied every check in Table A4 to that winner. It judged a true key in its own language alone.

<!-- arena/judge/rule.py, MIN_LETTERS, ranked and single. -->

Table A4. Checks on the winning key under both rules.

| Quantity | Required value |
|---|---|
| Score minus threshold | At least 0 |
| Input glyphs covered by units or codes | At least 95% |
| Input glyphs that gave empty output | At most 10% |
| Output letters per input glyph | 0.2 to 1.5, or 0.2 to 3 with whole-word codes |
| Share of letters from any one unit or code | At most 25% |
| Share of overlapping 8-letter windows with any one spelling | At most 2% |

<!-- arena/judge/rule.py, WINDOW and measure. -->

Reading a control also required the correct language and an edit distance of at most 30% of the original message length. Each insertion, deletion or substitution cost one edit. The judge counted every accepted artificial text as a false alarm.

<!-- arena/judge/rule.py, edit_distance, close_enough and is_read. arena/judge/status.py, _hit and _group. -->

We required complete results and allowed at most 1 false alarm per type of artificial text. To qualify, a condition needed an accepted manuscript sample, at least 10 controls read and at least 10 true keys accepted. These cutoffs required success on at least half of each control set and tolerated 1 false alarm per type. The record gives no statistical derivation for those choices.

<!-- arena/judge/status.py, DRAWS, ENOUGH, MAX_FALSE_ALARMS and decide. -->

### A.3. Inputs and searches

The runner gave each solver the solving lines, a language model, settings and a random seed. It numbered pages and sheets, replaced glyph names by random symbols and restored the names before judging. The searches for the two languages shared a limit of 600 seconds per input. The runner counted a timeout as a missing result.

<!-- arena/runner.py, _work, _Clock and _run_queue. arena/judge/disguise.py, disguise and restore. results/{p2,a,b,c}/20*/run.json, cell.time_limit_s and cell.languages. -->

We drew running passages from a random start in the control texts. We preserved the number of written words on each manuscript line. For the verbose controls we drew written word lengths from the solving part. Each line ended at a unit boundary. Extra glyphs from the last unit lengthened randomly chosen words.

<!-- arena/controls/draw.py, plaintext and fill. arena/controls/make.py, encipher and _free_lines. routes/b/sources.py, make_control. -->

We drew the error positions in §4.1 across both parts together after rounding the target count to the nearest integer. Substitutions drew uniformly from the other glyphs and insertions from the full set. In both cases the encoder supplied the glyph set.

<!-- arena/controls/draw.py, copying_error and edit_glyph. arena/controls/make.py, make_control. arena/controls/negatives.py, make_negative and _twin. routes/b/sources.py, make_negative. -->

The shuffled messages preserved letter counts before encipherment. For whole-word codes, the generator replaced any code that now coincided with a spelled word. The Markov generator counted a line end as a space. The copying generator learned how far to look back and how often to copy, edit or generate a word.

<!-- arena/controls/negatives.py, mixed_plaintext, _chain, _next_word, _markov, _habit and _copying. -->

The copying generator drew edits according to the length of the source word. It required every three-glyph sequence in the changed word to occur in the solving part, including sequences with word boundaries. A failed search for an edit left the copy intact. Scrambling used one permutation per word type across both parts of each sample. Distinct words could acquire the same spelling.

<!-- arena/controls/negatives.py, _chain, _habit, _changed and _scrambled. -->

Tables A5–A11 give the search budget per language. A start means a fresh initial assignment. Simulated annealing accepts some changes that lower the score and reduces that chance as the search proceeds. The three annealing stages scored sequences of two, three and five letters in that order.

The preliminary solver used letter frequencies to find a substitution key (Table A5).

<!-- routes/a/solver.py, SEARCH. routes/b/search.py, ORDERS, HEAT and _anneal. routes/c/letters.py, SCHEDULE and climb. -->

Table A5. Preliminary substitution solver. Inputs, task and search budget.

| Item | Procedure |
|---|---|
| Given | Each control letter had 1 glyph. The correspondence was hidden. |
| Find | The letter of each glyph. Extra glyph types could share letters at a cost. |
| Search | Start from frequency ranks. Accept improving swaps and reassignments under the letter model with a penalty for shared letters. |
| Budget and stop | Estimate frequencies from 20,000 model letters. Run 20 starts, perturbing the ranks after the first. Stop each after a full pass without improvement. Keep the best key. |

<!-- routes/base/simple.py, SAMPLE, _score, _climb and solve. results/p2/20*/run.json, cell.settings. arena/controls/ciphers.py, draw_cipher. -->

We tested Latin and Italian at 0% and 5% error and abbreviated Latin at 0%. The solving parts had 19–20 distinct glyphs in the controls, 55 in sample A and 38 in sample B. The free solver could join glyphs across spaces (Table A6). The bound solver could not represent split units (Table A7). Its later check used Latin with the original word spaces and no added errors.

<!-- results/a/20*/status.json rules[].groups.control; results/a/findings.md, limits on the solving parts. -->

<!-- results/a/tune-20261217T102328Z-check-hard-spaces-4b8c/status.json rules[].cell.error and groups.control; results/a/findings.md. -->

Table A6. Free solver for the verbose cipher. Inputs, task and search budget.

| Item | Procedure |
|---|---|
| Given | The search allowed units of 1 to 3 glyphs anywhere within a line. The controls used a pool of 20 glyphs and 1 to 3 units per letter. |
| Find | A division into units, each unit’s cost and its letter. No control unit formed the start of another. |
| Search | Estimate unit counts over possible divisions. Reduce the counts to suppress rare units. Take a least-cost division and assign letters by annealing. |
| Budget | Run 24 rounds for each count reduction limit of 6, 14 and 30. Keep the top 90 strings and all units of 1 glyph. Try 4 starts per dictionary with 32,000, 18,000 and 10,000 trials. |
| Stop | Refine the best 2 starts with 6 passes over units and letters, then 12,000 more letter trials each. Compare the original and refined keys after charging for dictionary size. |

<!-- routes/a/solver.py, constants, _assign, _refine and solve. routes/a/dictionary.py, first_dictionary. routes/a/spans.py, LONGEST and blocks. results/a/20*/run.json, cell.settings. arena/controls/ciphers.py, prefix_free and draw_cipher. -->

During refinement the solver gave each possible pairing of a unit and a letter a weight. These weights guide the estimates of how often each pairing occurs. For a given letter the weights need not sum to 1. The solver allowed noise and discounted rare units after each pass. The resulting fit is approximate. The solver used estimated unit frequencies to set the costs of dividing the text.

<!-- routes/a/solver.py, _refine. results/a/findings.md, The method, more exactly. -->

Table A7. Bound solver for the verbose cipher. Inputs, task and search budget.

| Item | Procedure |
|---|---|
| Given | The same texts and models as the free solver. Each written space ended a unit. |
| Find | Units, costs and letters subject to that restriction. |
| Budget and stop | Same starts, trial counts, refinement and stopping rule as the free solver. The restriction applied to the search and to decoding. |

<!-- routes/a/spans.py, blocks. routes/a/solver.py, solve and _key. results/a/20*/run.json, pair and cell.settings. -->

We randomised letters within groups in 2 Naibbe conditions (Table A8). In 2 reference conditions we supplied the letters and reused one key per condition across 20 passages (Table A9). Glyph names remained hidden.

Reassigning glyphs changed which words fitted the inventory, raising coverage of judged glyphs in sample A from 63.4% to at most 63.6%. In sample B the original names and the best stored assignment both gave 71.8% coverage.

<!-- routes/b/limits.py, _ceiling, fitting and words_of_key. routes/b/align.py, align. results/b/limits.json, ceiling.share_of_glyphs_by_text.A and B, dictionary_judged and consumed_judged. -->

<!-- results/b/20*/status.json rules[].groups; results/b/limits.json ceiling.share_of_glyphs_by_text.*.dictionary_judged and most_consumed. -->

<!-- results/b/limits.json, ceiling.share_of_glyphs_by_text.*.consumed_judged. routes/b/limits.py, fitting and words_of_key. -->

Table A8. Solver for random Naibbe tables. Inputs, task and search budget.

| Item | Procedure |
|---|---|
| Given | All 414 rows in 18 groups of 23, their permitted positions, group weights and word construction rules. Each available letter occurred in 1 row per group. The 2 whole-word rows for *dar* shared a letter or both went unused. |
| Find | Match the disguised glyphs to the list. Recover the letter assignments within groups. |
| Glyph search | Use 10 starts. Swap glyphs to improve scores for groups of 3 glyphs. Refine the best 3 assignments by increasing the number of legal words. Stop each stage when no swap helps. |
| Letter search | Divide words with the given list. Start from frequencies. Swap letters within groups by annealing, keeping the shared letter equal. |
| Budget and stop | Run 8 starts with 70,000, 60,000 and 50,000 trials per start. Keep the highest final score. |

<!-- routes/b/tables.py, grammar, SLOTS, WEIGHTS and SINGLES. routes/b/align.py, align. routes/b/search.py, first_guess and search. results/b/20*random*/run.json, cell.settings. results/b/findings.md, What the solver is given. -->

The encoder first tried a single letter with probability 17/36. Otherwise it tried a pair and retried ambiguous deals. If 10,000 deals failed to give an unambiguous pair, it wrote two singles. It used a fresh deck on each line and kept the written spaces. The solver knew the weights, reading rules and inventory.

<!-- routes/b/cipher.py, _deck and encipher. routes/b/tables.py, SINGLES and WEIGHTS. routes/b/align.py, expected_threes. -->

<!-- routes/b/cipher.py, draw_tables and MAX_DEALS. results/b/20261217T085342Z-random-italian-81c0/inputs/{r021,r048}.json, key.units. -->

Table A9. Decoder for the published Naibbe table. Inputs, task and search budget.

| Item | Procedure |
|---|---|
| Given | The same information plus the published letter assignments. The published table lacks a row for *k*. We assigned its *v* row to Latin *k*. The decoder omitted rows for letters outside the target alphabet. |
| Find | Only the correspondence between disguised glyphs and the list. |
| Budget and stop | The same 10 glyph starts and 2 stages as for random tables. No search for letters. |

<!-- routes/b/known.py, solve. routes/b/published.py, ROW_OF and published_letters. results/b/20*known*/run.json, cell.settings. -->

We searched for letter assignments alone (Table A10) or for both letters and whole-word codes (Table A11).

Table A10. Letter solver without whole-word codes. Inputs, task and search budget.

| Item | Procedure |
|---|---|
| Given | Written spaces and the absence of codes. |
| Find | Find 1 letter per glyph. Assign surplus glyphs to letters after the initial search. |
| Budget and stop | Use all words and 2 frequency-based starts. Try 12,000, 5,000 and 2,500 swaps per start by annealing. Keep the best letter key. |

<!-- routes/c/solver.py, letter_keys, complete and best. routes/c/letters.py, SCHEDULE and share_letters. results/c/20*simple*/run.json, cell.settings. -->

Table A11. Nomenclator solver. Inputs, task and search budget.

| Item | Procedure |
|---|---|
| Given | Written spaces, the assumed error rate and the 100 most frequent training words. Each control used codes of 2 to 4 glyphs for these words. |
| Find | The letters, the codes and likely copying errors in codes. |
| Letter search | Omit the 150 most frequent types. Try again also omitting words shorter than 5 glyphs. Discard samples with fewer than 500 remaining glyphs. If none qualify, use all words. |
| Budget | Run the preceding letter solver’s 2 starts and trial schedule for each selection. Keep 1 letter key. Consider up to 300 frequent repeated types as codes. |
| Stop | Match by neighbours and frequency rank. Try 40,000 code changes, 2,500 letter swaps and another 40,000 code changes. Add likely variants 1 edit from a code. |

<!-- routes/c/solver.py, CAN_BE_CODE, LEFT_OUT, LONG, letter_keys, solve_codes, best and _aliases. routes/c/letters.py, SCHEDULE and POLISH. results/c/20*nomenclator*/run.json, cell.settings. arena/controls/ciphers.py, _new_code. -->

### A.4. All final conditions

Table A12 lists all final conditions. Both rules judged the same outputs. The language column gives the order for breaking ties. Each count of controls read and true keys accepted has denominator 20. The last column shows whether a manuscript sample could have qualified under the second rule, given the recorded checks.

<!-- results/{p2,a,b,c}/20*/status.json, rules[].cell.languages, groups and manuscript. arena/judge/status.py, decide. -->

The first rule accepted both manuscript samples in every row outside the Naibbe family, including the bound rows. Each of those rows failed the false-alarm check. Both rules rejected both samples in every Naibbe row. The second rule accepted neither sample in any row.

<!-- results/{p2,a,b,c}/20*/status.json, rules[].manuscript, status and groups. -->

Table A12. Results for all 26 final conditions. Each rule judged 20 controls and 20 true keys per condition.

| Solver | Control language | Added error | Languages in order | Read, first rule | Read, second rule | True keys, first rule | True keys, second rule | Could qualify |
|---|---|---:|---|---:|---:|---:|---:|---|
| Preliminary | Latin | 0% | Latin, Italian | 20 | 20 | 20 | 20 | Yes |
| Free | Latin | 0% | Latin, Italian | 20 | 20 | 20 | 20 | Yes |
| Bound | Latin | 0% | Latin, Italian | 0 | 0 | 20 | 20 | No, controls |
| Free | Italian | 0% | Latin, Italian | 20 | 20 | 20 | 20 | Yes |
| Bound | Italian | 0% | Latin, Italian | 0 | 0 | 20 | 20 | No, controls |
| Free | Latin | 5% | Latin, Italian | 20 | 20 | 20 | 20 | Yes |
| Bound | Latin | 5% | Latin, Italian | 0 | 0 | 20 | 20 | No, controls |
| Free | Abbreviated Latin | 0% | Abbreviated Latin, Latin | 17 | 20 | 20 | 20 | Yes |
| Bound | Abbreviated Latin | 0% | Abbreviated Latin, Latin | 0 | 0 | 20 | 20 | No, controls |
| Free | Italian | 5% | Latin, Italian | 20 | 20 | 20 | 20 | Yes |
| Bound | Italian | 5% | Latin, Italian | 0 | 0 | 20 | 20 | No, controls |
| Published table | Latin | 0% | Latin, Italian | 20 | 20 | 20 | 20 | No, coverage |
| Published table | Italian | 0% | Latin, Italian | 20 | 20 | 20 | 20 | No, coverage |
| Random tables | Latin | 0% | Latin, Italian | 20 | 20 | 20 | 20 | No, coverage |
| Random tables | Italian | 0% | Latin, Italian | 20 | 20 | 20 | 20 | No, coverage |
| Letters | Hebrew | 5% | Hebrew, Latin | 20 | 20 | 20 | 20 | Yes |
| Letters | Arabic | 5% | Arabic, Hebrew | 20 | 20 | 20 | 20 | Yes |
| Nomenclator | Hebrew | 5% | Hebrew, Latin | 20 | 20 | 20 | 20 | Yes |
| Nomenclator | Arabic | 5% | Arabic, Hebrew | 20 | 20 | 20 | 20 | Yes |
| Nomenclator | Hebrew | 37% | Hebrew, Latin | 20 | 3 | 20 | 4 | No, true keys |
| Nomenclator | Arabic | 37% | Arabic, Hebrew | 20 | 0 | 20 | 0 | No, true keys |
| Nomenclator | Latin | 5% | Latin, Italian | 20 | 20 | 20 | 20 | Yes |
| Nomenclator | Latin | 37% | Latin, Italian | 20 | 1 | 20 | 0 | No, true keys |
| Nomenclator | Hebrew | 56% | Hebrew, Latin | 12 | 0 | 6 | 0 | No, true keys |
| Nomenclator | Arabic | 56% | Arabic, Hebrew | 19 | 0 | 12 | 0 | No, true keys |
| Nomenclator | Latin | 56% | Latin, Italian | 20 | 0 | 20 | 0 | No, true keys |

<!-- results/{p2,a,b,c}/20*/run.json, cell. Corresponding status.json, rules[].groups.control.hits, groups.true_key.hits and manuscript. results/b/limits.json, ceiling.share_of_glyphs_by_text. -->

The paired free and bound rows used identical inputs for each language and error rate. Each published-table row reused its own fixed key for all 20 passages, and the random-table rows used fresh assignments. All conditions reused the same two manuscript samples. Passages from a common work could overlap.

<!-- arena/runner.py, finals. arena/judge/cell.py, final_jobs. routes/b/cipher.py, draw_tables. results/b/20*/inputs/*.json, key where group=control. results/b/findings.md, Cells. arena/controls/draw.py, plaintext. -->

“Yes” means that the control counts, false alarms and known coverage constraints allowed a manuscript result to qualify. It gives no probability of success. The bound rows failed on controls and the high-error rows on true keys. After reassignment of glyph names, the stored Naibbe keys covered at most 63.6% of judged glyphs in sample A and 71.8% in sample B (§5.2).

<!-- results/b/limits.json, maximum consumed_judged across languages and rows. results/{a,b,c}/20*/status.json, rules[].groups. -->

### A.5. Further checks on word beginnings

#### The first open search

Astra chose the pattern after finding 30 hits at 220 interruptions. Astra then found 6 hits at 37 more interruptions. Of these 6 hits, 4 came from f45v. The pooled exploratory count gave 36 hits at 257 interruptions (14.0%) and 27 at 1,161 ordinary spaces on the same lines (2.3%). These rounded shares set the planting probability in §5.4.

On the lines Astra annotated, ZL marked 253 of Astra’s 257 interruptions, including all 36 hits. ZL alone marked 10 more, including 2 hits. Those lines gave 25 hits at 1,155 ordinary ZL spaces. Other eligible lines in the earlier sample gave 11 hits at 126 marks and 9 at 583 spaces. Table 4a pools both sets of earlier lines.

<!-- results/h/README.md, first attempt. results/h/astra/logs/log.md, H6–H7. results/g/restart.json, marks_set_by_eye.places and marks_on_old_sheets_that_the_eye_did_not_annotate. routes/g/restart_run.py, agreement. -->

<!-- results/g/restart-first-marks.tsv, region=drawing, right_start=y+tall, batches 1–2 and batch 3, page=f45v. -->

<!-- results/g/restart-prediction.md, What was found before. routes/g/restart_made.py, HALF_EFFECT. -->

#### Neighbouring positions

We retained shifts that left a comparison space on the line. We found 6 hits in 199 positions one space before a mark and 6 in 178 positions one space after it. We then selected 168 marks with ordinary spaces on both sides and three readable beginnings. This set gave 4 hits at the preceding space, 25 at the mark and 5 at the following space.

Joining the words around the 29 original hits never produced a word with at least 2 other occurrences away from marks. Removing the *y* before joining gave 1 such word.

<!-- results/g/restart.json, one_space_earlier, one_space_later, marks_between_two_ordinary_spaces and divided_word.new. routes/g/restart_run.py, vocabulary. -->

#### Other beginnings

Counting joined tall forms (*ckh*, *cth*, *cph* and *cfh*) gave 30 hits at 223 marks and 49 at 1,190 spaces. Initial *y* without any tall sign gave 8 and 10. Thus 38 words after marks and 59 after spaces began with *y*. Of these, 29 and 48 had a plain tall sign next. Excluding the joined forms gives the denominators 29 + 8 = 37 and 48 + 10 = 58 (§5.4).

A final *d* met an initial *d* at 3 of 222 marks and 0 of 1,184 spaces.

<!-- results/g/restart.json, features. -->

#### Word length groups

Words averaged 4.64 glyphs after marks and 4.33 after spaces. We repeated the comparison within each length group on lines with both kinds of boundary. For words of up to 4 glyphs we found 6 hits at 95 marks and 7 at 340 spaces. For longer words we found 22 at 119 marks and 22 at 339 spaces.

<!-- results/g/restart.json, lengths and by_length. routes/g/restart_run.py, of_length. -->

#### Other transliterations

The last two rows of Table 4b use the revised files (Takahashi 2025, Claston 2025). We used Takahashi’s own marks and matched Claston’s words to ZL positions.

<!-- results/g/restart-prediction.md, secondary count 4. results/g/restart.json, by_transliteration. -->

<!-- data/open/text/IT2a-n.txt and GC2a-n.txt, file headers. -->

Takahashi’s marks gave 15 eligible sheets. Takahashi and ZL agreed on the number of marks on 1,209 of 1,249 earlier lines, including 916 joint zeros. They gave equal counts on 293 of 333 earlier lines marked in either version. We did not compare positions.

Claston supplied no marks. We kept only lines where Claston and ZL gave the same word count. This excluded 70 marks, including 9 ZL hits. The comparison checks word readings at ZL marks.

<!-- results/g/restart.json, marks_of_IT_and_ZL_on_old_lines and by_transliteration. results/g/restart-prediction.md, Secondary, item 4. -->

### A.6. Fitting the space predictor

We predicted spaces within lines, excluding interruptions, uncertain spaces and positions beside unreadable signs. We removed positions inside grouped signs. We used 6 test sheets for Currier A and 5 for Currier B.

For each pair of signs we estimated the share of positions with a space. We gave the overall training rate the weight of five extra observations. For two signs per side we used the inner pair’s estimate with the same weight. Line edges had their own symbol.

<!-- routes/i/score.py Fit.predict; results/i/README.md. -->

We targeted manuscript line lengths. Some texts shared passages. The Markov generator learned signs and spaces together from the training lines, using up to three preceding symbols. Its construction therefore favours the local prediction task.

For shuffled word lengths we kept the signs in order and moved word lengths within stretches between excluded positions. This moved spaces and preserved the set of local word lengths. Plain Latin, plain Italian, homophonic Latin and both other Latin ciphers kept their own sign systems. Within each class we reused their scores in Figure C1.

<!-- results/i/README.md; routes/i/families.py; results/i/summary.json comparisons[].family_form. -->

## Appendix B. Attempts that gave no result

Appendix B records the attempts that gave no result. Each part ends with a step for a repeat.

### B.1. Open searches

Astra worked at effort `ultra` and submitted no key in either open search. The first log describes a model that divided each covered word into two pieces and read each as a letter. It fell back to individual glyphs elsewhere. Astra set aside every third sheet in sorted order within the solving parts.

For abbreviated Latin, the score minus the second threshold changed from +0.026 to −0.531 bits per letter in sample A. In sample B it changed from +0.051 to −0.642. These exploratory figures come from the session log.

<!-- results/h/astra/logs/log.md H5 and follow-up; results/h/README.md What Astra says of its solver; results/h2/closing.json hand-in. -->

Fable and a separate Astra session judged the 2 audit warnings false. The first audit remained failed. The second audit could not trace 58 of 237 scripts and gave no verdict. We withdrew a broader check introduced after seeing the search. The provider’s safeguards stopped Fable’s open search, leaving no comparison between systems. A repeat should test the audit on complete practice sessions and separate key selection from scoring.

<!-- results/h/README.md, Audit of Astra, builder and Codex. arena/report/routes.py, ROUTES, h. Additional details: editorial record outside the repository. -->

<!-- results/h/scores.json; results/h/flagged-astra.json; results/h2/closing.json and README.md The audit. -->

### B.2. One-shot tests

The control ciphers were simple Latin substitution, verbose Latin with original spaces, homophonic Italian and an Italian nomenclator. We added no errors. Each packet supplied a decoder and tables for German, Italian, Latin and abbreviated Latin. We renamed the glyphs and kept the spaces and lines. The 2 extracts from each manuscript sample shared a judging part. The prompts allowed 15 minutes at effort `xhigh`, with a 20-minute cutoff.

<!-- routes/f/packets.py CONTROLS and extract; routes/f/folders.py LANGUAGES; results/f/packets.json texts and dealt; results/f/findings.md. -->

All 12 calls in the first set passed the access audit. Under both rules Astra read all 4 controls and declined on 4 artificial texts and 4 manuscript extracts. It recognised all 4 extracts.

With the same texts in a new order and new glyph names, it again read all 4 controls. The audit failed for 3 calls, leaving 2 artificial texts and 3 extracts with usable replies. Astra declined on all 5 and recognised all 3 extracts. A repeat should measure recognition before treating abstention as evidence against false alarms.

<!-- results/f/{report.json,astra-2/report.json} models.*.{counts,tries}; results/f/findings.md Second set. -->

### B.3. Comparing drawings with labels

We call the images cut from drawings *crops*. The page and label map ruled out both label tests before Astra compared any crops (Table B1). We kept the matching calls to measure agreement between the lists.

Table B1. Pairs of drawing crops offered, chosen by both lists and usable for testing labels.

| Drawings | Pairs offered | Unclear page or label | Both lists chose | Usable matches |
|---|---:|---:|---:|---:|
| Zodiac figures | 1,802 | 1,802 | 24 | 0 |
| Plant part and whole plant | 621 | 599 | 1 | 0 |

<!-- results/d2/offered.json M1 and M2; results/d2/map.json crops.*.state; results/d2/test.json votes and tested_matches. -->

<!-- results/d2/README.md, opening and Packets and replies. -->

We planned to compare zodiac labels by subtracting their edit distance divided by the longer length from 1. For plants we sought a paragraph word within 1 edit of the part’s label. After we excluded unclear crops, 22 pairs shared 1 labelled plant part and had known target pages. The part’s label had only 1 possible assignment. We required at least 100 distinct assignments.

<!-- results/d2/README.md Fixed calculations; results/d2/test.json M2.non_matches, blocks and assignments. -->

Astra made two lists in 4 matching calls each, with new names and orders. The lists contained 37 and 71 pairs and shared 25. Of those 25, 0 could enter the test.

We ran 200 joint simulations at each of 4 target rates for planting links (0%, 10%, 25% and 50%). Neither test gave a statistic. The simulations planted no link even at the 3 positive rates. A repeat should map labels to individual objects and count possible assignments before commissioning matches.

<!-- results/d2/{m1,m2,matches-m1,matches-m2}.json calls, aliases and pairs; results/d2/calls.jsonl; test.json matches; power.json M1 and M2. -->

<!-- routes/d/match/power.py, simulate. results/d2/map.json, crops.state and page. -->

### B.4. Stopped photograph tests

A colour filter that hid writing lost all 20 unpainted crossings in a control. We kept the writing visible for the line counts. In the first two pilots for reading signs from photographs, Astra recovered 915 and 458 of 1,056 control signs.

On enlarged strips, the strict rule accepted 0 of 1,056 control signs. All 4 first replies failed the format check. Of the retries, 3 failed again and the only valid reply contained only question marks. The prompt requested question marks for unreadable signs and a flag for uncertainty. The format required only question marks whenever the flag appeared.

Ignoring format and uncertainty flags, Astra named 567 control signs on the first attempt, all correct. On the second attempt Astra named 385 and got 310 right.

All readings of the 4 unscored strips showing ordinary spaces on f1r came from rejected answers. Of 48 positions, Astra named 47 and matched ZL at 44. On the second attempt Astra named 45 and matched 42. A repeat should accept partial readings and use controls cut from real lines.

<!-- results/v/closing.json, starts.ignoring_unclear. results/v/contract-2.md, 1b. routes/v/flanks.py, FORMAT. -->

<!-- results/v/closing.json, starts.strict.format. results/v/findings.md, Test 1b, starts. -->

<!-- results/v/runs/flank-pilot/calls.jsonl, attempt and outcome. DRWHTFPBDJ.flank.{1,2}.reply.txt. -->

<!-- results/v/findings.md How we checked the layout and Why the other questions closed; results/v/closing.json mask and starts; Table 5 and §5.5. -->

<!-- results/v/closing.json, starts.strict, starts.failed_calls and starts.ignoring_unclear. -->

We also tried to decide whether a distance between signs fell within a word or between words. At 97% simulated accuracy, only 44.25% of trials passing controls retained enough comparisons. We required 80%.

The two width pilots located 8 and 5 of 16 sites. We divided the width of the left sign’s box by the height of the writing. In revised controls, the smaller ratio predicted the greater distance between signs in 54 of 64 pairs, counting ties as half. This exceeded the 75% limit, so no further width call ran. A repeat should check for such cues and count usable comparisons before taking measurements.

<!-- results/v/closing.json test_2 and test_3; results/v/findings.md Test 2 and Test 3; results/v/changes.md Why the pilots stopped. -->

### B.5. Hidden units

We tested a model that divided each line into units of one to four symbols without observing the divisions. The first unit of each line had a class of its own. Each later unit belonged to one of 32 classes. The previous class predicted the next class, which assigned probabilities to strings. The model summed over possible divisions and classes.

We compared it on 11 test sheets with a predictor using the previous two symbols. Both started afresh at each line.

<!-- routes/g/segmental.py, module description, units of 1 to 4 symbols. results/g/numbers.json, bits_per_symbol, chosen.ngram_order = 3. results/g/findings.md, opening, 95% intervals. -->
<!-- routes/g/segmental.py; results/g/numbers.json bits_per_symbol.*.chosen and sheets. -->

With uncertain spaces retained, the hidden units cost an extra 0.053 bits per symbol (95% interval 0.038 to 0.069). Removing those spaces gave 0.043 extra bits per symbol (0.027 to 0.052). The check on artificial text used four classes after the first unit. It cannot establish how well the larger model learned. A repeat should test recovery at the intended model size before interpreting a loss on manuscript lines.

<!-- results/g/numbers.json bits_per_symbol.*.differences.hidden units - 3-gram reset; results/g/findings.md §3; routes/g/tests/test_models.py contest and test_hidden_units_win_on_text_drawn_from_a_segmental_model. -->

## Appendix C. Rebuilding the tables and figures

Appendix C gives the commands and stored inputs for each table and figure. The label `A4` in the number register names a group of entries. Table A4 lists the checks on a key. Appendix A.4 lists the final conditions.

### C.1. Reading stored results

Run these commands from the repository root. The register lists each value, source file and field or calculation. To plot the figures, install NumPy, Matplotlib and the repository’s scoring dependencies.

```text
python -IB paper/numbers.py .
python -IB paper/figures/make_figures.py .
```

The first command rebuilds `paper/numbers.json` from stored results without repeating a solver search. The plotting command produces PNG and SVG files in `paper/figures/`. It checks the endpoints of the recalculated ranges against `results/a/ranges.json`. Table C1 gives the inputs.

<!-- numbers.py; figures/make_figures.py rescore and range checks. -->

<!-- Checks by hand (tests/paper/test_numbers.py, HAND_CHECKS and Table C1):
Identifiers, citation locators and sheet sets described by exceptions, including
revision years, cross-references and column labels. Verbal counts, roles, scoring
conventions and solver settings described in words. Individual score differences
and Figure 1 ranges. Unprinted breakdowns of development, high-error and coded-word
trials. Supplementary model estimates, simulation draws and intervals. Packet
audit outcomes and drawing simulations. Intermediate layout counts, randomisation
and secondary analyses. Photograph, strip and width pilot details. These include
inputs to summaries and plots that have no separate printed value. The register
rebuild checks them against the archive. -->

Table C1. Inputs and checks for the tables and figures. Paths start at the repository root.

| Item | Input under the repository root | Expected output and limits |
|---|---|---|
| Tables 1 and A1 | `data/sheets.csv`, `results/p2/units.json`, open text and page lists in the study records | `material` and `A1` give sheet membership and word counts. The archive identifies the reserve sheets. It omits the sealed originals. |
| Tables 2 and A4 | Scoring rules, judge code and status files | Check the outcome order against the decision code. Table A4 gives the checks on the winning key in Appendix A.2. |
| Tables 3a, 3b and A12 | Final logs and run folders under `results/{p2,a,b,c}/` | The register groups `bench` and `A4` give results by rule version for the 26 conditions in Appendix A.4. Group by family, restriction and error rate. For 4 Arabic rows use stored decisions. |
| Table 3c | `results/p2/rule22-evidence.json` and `rule22.json` | `development` and `replay` separate original decisions from the replay. The original development environment is incomplete. |
| Figure 1 | Free runs in `results/a/`, stored keys, judging lines, language files and `ranges.json` | Rescore the stored keys for the 5 free runs. Compare the range endpoints with `ranges.json` and the register’s `figure1` entries. |
| Tables 4a–4b, Figure 2 and Appendix A.5 | `results/h/astra/logs/log.md`, `results/g/restart-first-marks.tsv`, `results/g/restart.json`, `restart-left-sign.json`, `restart-check.json`, open text and sheet list | Use `layout` for shares, intervals and omissions. Plot the 4 counts per sheet in `primary.by_sheet`. Check the conditional counts against `features`. |
| Table 4c | `results/g/restart-prediction.md`, `restart.md`, `restart-left-sign-plan.md` and `picture-rule.md`, `restart.json` and `restart-left-sign.json` | Compare each listed check with the plans by hand. Stored files cannot establish every execution time. |
| Table 4d | `results/g/picture/` sample, positions and both answer files | `layout` counts the grades after excluding the misplaced word. The cut-outs and Fable’s call record are absent. |
| Table 5, second look and Appendix B.4 | `results/v/contract.md`, `reader.json`, `score-1b.json`, `closing.json`, `differences.md`, `second-look.json` and `second-look/README.md` | `layout` gives line counts and strip comparisons. Subtract lines where both counts were 0 from all agreements. Check `layout.sign.page`, `layout.photo.second_look` and `layout.sign.pilot.strict` separately. Reassessing the judgments requires photographs. |
| Links and Appendix B.5 | `results/g/numbers.json` | `links` and `models` give estimates and intervals. The original comparisons used different shuffle schemes. |
| Table 6, Figure 3 and Figure C1 | `results/i/summary.json` and `draws.jsonl` | Use `spaces` for manuscript scores and intervals. Plot `scores.p1.reduction` as a percentage for each text. Use the same native scores with both sign definitions. |
| Appendices B.1–B.2 | Open search logs and audit records in `results/h/` and `results/h2/`, both reports in `results/f/` | `open` and `packets` give logged margins and usable counts. The open searches cannot be reconstructed from those margins. |
| Table B1 and Appendix B.3 | Offers, map, matches, test and simulations in `results/d2/` | `drawings` counts unclear pairs before votes. Use the saved join. Its program refuses a second join in the same folder. |
| Table 7 | `results/i/README.md`, “Draws”, and `routes/i/families.py` | Match each figure row to the generator and sign definition. |
| Table 8 (§9) | `docs/provenance.md`, `arena/report/routes.py`, `ROUTES`, `results/g/restart.md`, `results/v/findings.md`, `closing.json` and `second-look.md` | Compare each builder and recorded check. The archive lacks a complete session history. |
| Table 9 | `research/`, transliteration headers, `results/b/findings.md`, `results/c/findings.md`, `results/g/restart.md` and `results/i/findings.md` | Check the attributed results and locations against project records. See the reading notes in `paper/references.md` and `paper/literature.md`. |
| Tables A2–A3 | Corpus source lists, configurations, frozen models, Latin judge test and scoring code | `A2` and `AppendixA` give training sizes, thresholds, limits and the worked example. Recreating the training texts requires the original works. |
| Tables A5–A11 | Check the final run settings and the solvers in `routes/base/simple.py` (`solve`, A5), `routes/a/solver.py` (`solve`, A6–A7), `routes/b/search.py` (`search`, A8), `routes/b/known.py` (`solve`, A9) and `routes/c/solver.py` (`letter_keys` and `solve_codes`, A10–A11). | `A3`, `AppendixA` and `A4` give constants, assignments and budgets. Inspect the cited functions for the order of operations. |

<!-- Table-specific file and function pointers appear under the corresponding tables. results/README.md What is taken as stored; results/d2/README.md Run; data/corpora/SOURCES.md. -->

### C.2. Rescoring and rerunning

Run the commands below from the root of a separate working copy of the repository with its dependencies installed. The first group checks stored data and scores. The example recheck regenerates inputs from seeds and checks stored keys. Substitute another complete run folder to check that condition. The report uses stored Arabic counts and some summaries directly.

<!-- GUIDE.md, Check the results. results/p2/20261217T080133Z-simple-latin-0-2c2b/run.json is the example run. -->
```text
python -m arena verify
python -m arena recheck results/p2/20261217T080133Z-simple-latin-0-2c2b
python -m arena report --out build/check.html
python -m results.p2.rule22
python -m routes.c.coded_words --check
python -m routes.f score
python -m routes.f score-2
python -m routes.v.recount
python -m routes.v close-2 --check
```

<!-- GUIDE.md Check the results; results/README.md; results/p2/rule22.py main; results/f/findings.md Files; results/v/findings.md. -->

The following commands produce fresh calculations or replace local outputs. Use separate clean copies for each study.

The language replay rebuilds the 760 true-key decisions from seeds and retains the earlier artificial-text decisions. Use a Git checkout for the layout runs. The main word-beginning run and run matching the preceding glyph also check for committed plans. The cut-out command scores stored grades.

The space prediction programs require a copy without their generated outputs. Use the thread settings in the space study’s README.

```text
python -m results.p2.rule22 --build
python -m routes.g
python -m routes.g.restart_run check
python -m routes.g.restart_run run
python -m routes.g.restart_left
python -m routes.g.picture_grade score
python -m routes.i checks
python -m routes.i run
```

<!-- results/p2/rule22.py; routes/g/{run,restart_run,restart_left,picture_grade}.py; results/i/README.md. -->

The fitted keys and recorded replies allow rescoring without new model calls. No command reproduces a past observer’s choice from the photograph alone. The raw Arabic works and Hebrew cleaning inputs require separate preparation. Earlier trials without saved runs cannot be recovered from the final scores.

<!-- results/README.md; data/corpora/{hebrew,arabic}/README.md; results/a/findings.md. -->

### C.3. Prediction with grouped signs

![With grouped signs, log loss fell by 67.6% in Currier A and 77.1% in Currier B. Every Markov text scored above the manuscript estimate. The intervals included 14 of 20 Markov scores in Currier A and all 20 in Currier B.](figures/figure3-grouped.png)

Figure C1. Reduction in log loss for space prediction with one grouped sign per side. The dashed zero line means no gain over the constant training space rate. Dots show 20 texts per row and column, and vertical lines in the upper panels show manuscript estimates. Shaded intervals span the middle 95% of 2,000 estimates from resampling 6 Currier A and 5 Currier B test sheets with fitted probabilities fixed. The three blocks use different scales.

<!-- results/i/summary.json and results/i/draws.jsonl as in Figure 3, with composite for grouped signs. The five repeated families use family_form=native. -->

# Route C: nomenclator in Hebrew, Arabic and Latin

Since 2026-12-17 rule 2.2 is the official rule; this text was written before.

**Result.** All 11 cells ran to the end: 1,122 runs, none missing or invalid. Under the official rule 2.1 every cell is "unspecific", so nothing follows about the manuscript. Under rule 2.2, which the owner chose as official on 2026-12-17 05:33 (the code still writes 2.1 first until phase 11), no manuscript text gives a detection, and this silence has weight at 5% copying error only. There is no candidate and no lead.

**The cipher.** Each letter has one sign, and the 100 most frequent words have a code of their own. 5%, 37% or 56% of the written words have one wrong, missing or extra glyph. Two cells have no codes ("simple").

**The cipher of Zhang and Sheng** (arXiv 2610.34499, section 4.1) is related and not the same. In their model the pages of Currier B have a second key, and some units are the same in both keys. Solving text A and text B apart follows that split. It does not use the shared units, our controls have one key each, and our code book has 100 words (theirs ranges from 5 to 2,000). So this approximates their cipher and is not a test of it. Two more differences: their cipher writes each letter of a spelled word as a written word of its own, and it has several signs for one letter (homophones). Ours does neither. Their two best fits have 9 and 1,999 code words.

**The error rates.** 37% and 56% are the rates of miscopying in the two fits of the nomenclator with two keys of Zhang and Sheng (section 4.3 and the caption of table 5). 5% is a choice of our plan. Both count written words, not glyphs, and in both a miscopied word has one glyph changed, added or lost. They are still not the same thing. In their cipher a spelled letter is a whole written word, so a miscopied word there damages the sign of one letter. In ours it damages one glyph of a spelled word, or a whole code. Their edit also prefers forms that look like words of the manuscript; ours is random.

**A difference from that paper.** Its letter solver does not read its Hebrew controls (sections 6.1 and 9; also noted in research/fable-B.md), and its nomenclator solver gets 46% of the letters of its Hebrew controls without miscopying (section 6.3). Ours reads 20 of 20 Hebrew controls at 5% error. The ciphers and the texts differ, and the cause of the difference was not tested.

**The solver** finds the letters first, then matches frequent written words to the word list by their neighbours. It then gives likely slips of a code the word of that code. It searches with the letter model only. It is told the error rate and whether there are codes.

## Counts, out of 20

The Hebrew cells searched Hebrew and Latin, the Arabic cells Arabic and Hebrew, the Latin cells Latin and Italian. D, language and F - T are given for the manuscript texts A and B. False alarms are in the order twin / Markov / copying / scrambled. The percentage beside the controls read is the share of blocks of 2,000 letters of the control work that share a passage with the model. The 0.3% of Latin is from results/p2/overlap.json, the others are from results/c/overlap.json.

Rule 2.1 (official):

| Cell | Controls read (overlap) | True key accepted | False alarms | Text A | Text B |
|---|---|---|---|---|---|
| simple-hebrew-5 | 20 (10.4%) | 20 | 0 / 20 / 20 / 0 | true, latin, 0.78 | true, latin, 0.44 |
| simple-arabic-5 | 20 (0.5%) | 20 | 0 / 20 / 5 / 0 | true, hebrew, 0.18 | true, arabic, 0.30 |
| nomenclator-hebrew-5 | 20 (10.4%) | 20 | 0 / 20 / 20 / 20 | true, latin, 1.32 | true, latin, 1.28 |
| nomenclator-arabic-5 | 20 (0.5%) | 20 | 0 / 20 / 19 / 20 | true, arabic, 0.44 | true, arabic, 0.41 |
| nomenclator-hebrew-37 | 20 (10.4%) | 20 | 0 / 20 / 20 / 20 | true, latin, 1.20 | true, latin, 1.10 |
| nomenclator-arabic-37 | 20 (0.5%) | 20 | 0 / 20 / 19 / 20 | true, arabic, 0.78 | true, arabic, 0.68 |
| nomenclator-latin-5 | 20 (0.3%) | 20 | 0 / 20 / 20 / 20 | true, italian, 1.37 | true, italian, 1.43 |
| nomenclator-latin-37 | 20 (0.3%) | 20 | 0 / 20 / 20 / 20 | true, latin, 1.29 | true, italian, 1.40 |
| nomenclator-hebrew-56 | 12 (10.4%) | 6 | 0 / 20 / 20 / 20 | true, latin, 1.55 | true, latin, 1.32 |
| nomenclator-arabic-56 | 19 (0.5%) | 12 | 0 / 20 / 20 / 20 | true, arabic, 0.84 | true, arabic, 0.50 |
| nomenclator-latin-56 | 20 (0.3%) | 20 | 0 / 20 / 20 / 20 | true, italian, 1.39 | true, italian, 1.36 |

Rule 2.2 (proposed):

| Cell | Controls read (overlap) | True key accepted | False alarms | Text A | Text B |
|---|---|---|---|---|---|
| simple-hebrew-5 | 20 (10.4%) | 20 | 0 / 0 / 0 / 0 | false, hebrew, -0.80 | false, hebrew, -0.68 |
| simple-arabic-5 | 20 (0.5%) | 20 | 0 / 0 / 0 / 0 | false, hebrew, -0.68 | false, hebrew, -0.81 |
| nomenclator-hebrew-5 | 20 (10.4%) | 20 | 0 / 0 / 0 / 0 | false, hebrew, -0.60 | false, hebrew, -0.53 |
| nomenclator-arabic-5 | 20 (0.5%) | 20 | 0 / 0 / 0 / 0 | false, hebrew, -0.69 | false, hebrew, -0.57 |
| nomenclator-hebrew-37 | 3 (10.4%) | 4 | 0 / 0 / 0 / 0 | false, hebrew, -0.67 | false, hebrew, -0.53 |
| nomenclator-arabic-37 | 0 (0.5%) | 0 | 0 / 0 / 0 / 0 | false, hebrew, -0.62 | false, hebrew, -0.55 |
| nomenclator-latin-5 | 20 (0.3%) | 20 | 0 / 0 / 0 / 0 | false, latin, -0.83 | false, italian, -0.89 |
| nomenclator-latin-37 | 1 (0.3%) | 0 | 0 / 0 / 0 / 0 | false, latin, -0.82 | false, italian, -0.94 |
| nomenclator-hebrew-56 | 0 (10.4%) | 0 | 0 / 0 / 0 / 0 | false, hebrew, -0.61 | false, hebrew, -0.62 |
| nomenclator-arabic-56 | 0 (0.5%) | 0 | 0 / 0 / 0 / 0 | false, hebrew, -0.57 | false, hebrew, -0.57 |
| nomenclator-latin-56 | 0 (0.3%) | 0 | 0 / 0 / 0 / 0 | false, italian, -0.90 | false, latin, -0.86 |

95% intervals: 20 of 20 is 0.83 to 1.00, and 0 of 20 is 0.00 to 0.17. The others are in status.json. With 20 draws, a solver with a true false-alarm rate of 10% still passes one family with probability 0.39.

## The key on the controls (judged part, means)

| Cell | Glyphs with the right letter | Right word, of all coded words | Right word, among written words that match a true code | Letters wrong (edit distance) |
|---|---|---|---|---|
| simple-hebrew-5 | 100% | - | - | 1.2% |
| simple-arabic-5 | 100% | - | - | 1.1% |
| nomenclator-hebrew-5 | 100% | 55% | 57% | 10% |
| nomenclator-arabic-5 | 100% | 57% | 59% | 11% |
| nomenclator-hebrew-37 | 100% | 25% | 35% | 21% |
| nomenclator-arabic-37 | 100% | 29% | 38% | 21% |
| nomenclator-latin-5 | 99.6% | 30% | 31% | 18% |
| nomenclator-latin-37 | 98.9% | 15% | 18% | 22% |
| nomenclator-hebrew-56 | 100% | 13% | 21% | 27% |
| nomenclator-arabic-56 | 100% | 16% | 25% | 26% |
| nomenclator-latin-56 | 99.0% | 13% | 17% | 24% |

These numbers come from `python -m routes.c.coded_words`, which makes each control again from its cell and seed (it checks the made control against the hash of the stored input), reads the solver keys of the final runs, and writes results/c/coded_words.json. The column of glyphs counts every glyph of the judged text as written, also inside codes and with the copying errors, and asks whether the units of the solver key give the true letter. The first column of words counts every word of the plaintext that is in the code list, and asks whether its written form decodes to it, damaged or not. The second counts only the written words that match a true code after the copying errors. It leaves out most damaged codes, and a few of its words match only because an error made another valid code; each is judged against the word of the code that it matches. The column of letters wrong is the edit distance of the judged text, decoded with the solver key, to the plaintext. All are means over the 20 controls of a cell. The json agrees with this table in every cell and column, to the precision of the table (a test checks this). The runs of the four Arabic cells are not in git, so a clean clone cannot repeat their rows. They were worked out on the computer that has the Arabic files (`--extra`), and the module keeps them from the json.

The letters are easy. The code book is not: of all coded words, 55% (Hebrew), 57% (Arabic) and 30% (Latin) come out right at 5% error, and 13% to 16% at 56% error. The languages are not like for like: the Arabic word list is mostly medical while its controls are on history, and the Hebrew controls share more passages with their model. A control counts as read with up to 30% wrong letters, so "20 of 20" does not mean that the code book was found.

## What it means

- Rule 2.1 accepts this solver's keys for meaningless text. In all nine code cells the Markov, copying and scrambled texts pass 19 or 20 times of 20. Without codes, scrambled texts never pass. D is true on both manuscript texts in every cell, as it is on most of these negatives. With such false alarms it is no sign of a language.
- Under rule 2.2 no negative passes in any cell. At 5% error the solver reads 20 of 20 controls in all three languages, and the manuscript texts stay 0.5 to 0.9 bits per letter below the limit. So, under the proposed rule 2.2, this solver did not detect this one cipher, with few errors, in these languages.
- At 37% and 56% error rule 2.2 accepts the true key for 0 to 4 of 20 controls. Its silence there means nothing.
- Hebrew at 56% is the one condition where even rule 2.1 accepts the true key for only 6 of 20. The solver reads 12. A likely reason is that its key also covers slips of the codes. Astra's check, which we repeated with the same result (routes/c/checks.py, results/c/checks.json): each of the 20 stored control keys of this cell has 428 units of position "word", the slips of codes. Without them the stored keys read 5 of the same 20 controls under rule 2.1 (D is true for 5), and still 0 under rule 2.2.

## What it does not mean

- It says nothing about other ciphers, other code lists, codes for rarer words, several signs for one letter, or other languages. The Latin model is of unabbreviated Latin.
- It does not show that the manuscript has no meaning.

## Opinion of the other model (Astra), 2026-12-17

Astra (Codex) read the code and the results at commit 554e70e.

- **Agrees** with the official and the proposed status of all 11 cells, and that rule 2.2 has too little sensitivity at 37% and 56% error. It ran seven cells again and found 0 differences.
- **Agrees in part** on the code book (the old table showed only the written words that match a true code), on the link to the cipher with two keys of Zhang and Sheng (homophones, shared units and one written word for each spelled letter are missing here), and on the overlap text (the raw works were not there to measure it again). The first two are corrected above.
- **Could not check** the four Arabic cells from their inputs, because these are not in git. It checked that their statuses follow from the stored counts.

## Status sentences of the runner

- **simple-hebrew-5** (7.6 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 20 of 20. The manuscript result carries no weight."
  - 2.2: "not detected; this solver reads 20 of 20 such ciphers. Controls read: 20 of 20. True-key decodes accepted: 20 of 20."
- **simple-arabic-5** (5.9 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 5 of 20. The manuscript result carries no weight."
  - 2.2: "not detected; this solver reads 20 of 20 such ciphers. Controls read: 20 of 20. True-key decodes accepted: 20 of 20."
- **nomenclator-hebrew-5** (6.9 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight."
  - 2.2: "not detected; this solver reads 20 of 20 such ciphers. Controls read: 20 of 20. True-key decodes accepted: 20 of 20."
- **nomenclator-arabic-5** (6.3 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 19 of 20; scrambled: 20 of 20. The manuscript result carries no weight."
  - 2.2: "not detected; this solver reads 20 of 20 such ciphers. Controls read: 20 of 20. True-key decodes accepted: 20 of 20."
- **nomenclator-hebrew-37** (5.4 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight."
  - 2.2: "rule blind. D accepted fewer than 10 of 20 true-key decodes. This result does not establish the cause or the solver's capability. Controls read: 3 of 20. True-key decodes accepted: 4 of 20."
- **nomenclator-arabic-37** (7.7 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 19 of 20; scrambled: 20 of 20. The manuscript result carries no weight."
  - 2.2: "rule blind. D accepted fewer than 10 of 20 true-key decodes. This result does not establish the cause or the solver's capability. Controls read: 0 of 20. True-key decodes accepted: 0 of 20."
- **nomenclator-latin-5** (6.5 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight."
  - 2.2: "not detected; this solver reads 20 of 20 such ciphers. The language model is of unabbreviated Latin. Controls read: 20 of 20. True-key decodes accepted: 20 of 20."
- **nomenclator-latin-37** (8.8 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight."
  - 2.2: "rule blind. D accepted fewer than 10 of 20 true-key decodes. This result does not establish the cause or the solver's capability. Controls read: 1 of 20. True-key decodes accepted: 0 of 20."
- **nomenclator-hebrew-56** (7.7 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight."
  - 2.2: "rule blind. D accepted fewer than 10 of 20 true-key decodes. This result does not establish the cause or the solver's capability. Controls read: 0 of 20. True-key decodes accepted: 0 of 20."
- **nomenclator-arabic-56** (7.0 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight."
  - 2.2: "rule blind. D accepted fewer than 10 of 20 true-key decodes. This result does not establish the cause or the solver's capability. Controls read: 0 of 20. True-key decodes accepted: 0 of 20."
- **nomenclator-latin-56** (9.2 min)
  - 2.1: "unspecific. False alarms: markov: 20 of 20; copying: 20 of 20; scrambled: 20 of 20. The manuscript result carries no weight."
  - 2.2: "rule blind. D accepted fewer than 10 of 20 true-key decodes. This result does not establish the cause or the solver's capability. Controls read: 0 of 20. True-key decodes accepted: 0 of 20."

## Limits

- **Overlap with the model.** In Hebrew 10.4% of the control blocks share a passage with the model (a likely reason is quotations of the Bible and the Talmud; this was not checked). This makes "read" easier. In the calibration works the share is 16.3% (Sefer Yereim) and 7.0% (Guide for the Perplexed) for Hebrew, and 13.6% (Ibn al-Baytar) and 0.3% (Qazwini) for Arabic. This can raise T, and a higher T makes "not detected" easier under rule 2.1. Rule 2.2 does not use this T.
- **T without those calibration blocks,** minus the frozen T, for 1,000 / 2,000 / 4,000 / 8,000 letters, in bits per letter: Hebrew +0.012 / -0.027 / -0.009 / -0.009, Arabic +0.001 / +0.021 / -0.011 / -0.002. A new draw of passages is part of these differences. The statuses use the frozen T. No count was made again with the other one. The numbers are made by routes/c/checks.py and stored in results/c/checks.json, with the blocks removed from each calibration work and the hashes of the raw files. With no block removed the module gives the frozen T exactly. It needs the raw works, which are not in git, so a clean clone keeps these rows from the json and cannot repeat them.
- **How the overlap was measured.** results/c/overlap.json holds the output of `measure` in arena/lang/overlap.py, called from a short script with Hebrew and Arabic as the only languages. `python -m arena.lang.overlap` by itself does all languages and writes results/p2/overlap.json, which was not changed. The 0.3% of the Latin controls comes from that file. The T values above come from routes/c/checks.py (see there).
- **Texts.** Hebrew has no medical or herbal work. Four fifths of the Arabic model is one medical work, and its controls are on history. Details: data/corpora/hebrew/README.md and data/corpora/arabic/README.md.
- **Overlapping draws.** Each control takes about 8,000 words from a random start in one work. The Arabic work has 187,555 words, the Hebrew one 370,679 and the Latin one 468,018. The 20 passages can overlap. The intervals describe performance on this fixed corpus (SPEC section 4); how the solver does on other works is open. Starts, keys and errors are drawn independently.
- **Final and tuning seeds never meet.** Tuning takes seeds 1 to 999, and `derive` in arena/judge/cell.py gives final seeds from 1000 up. The keys and errors are therefore new draws. The control work is the same, so a final passage can overlap one that was seen in tuning.
- **Control work of Arabic.** It is the Muqaddima. OpenITI files it under the name of the larger work, 0808IbnKhaldun.Tarikh, but the record in the file says "IbnKhaldun.Muqaddima", and the text ends with the close of that first part. The label is right.
- **Hebrew cleaning.** The script that made the Hebrew clean.txt files from the Sefaria files is not in the repository and was not found. The build checks the SHA-256 of clean.txt, so a rebuild needs those files.
- **Not in git.** The Arabic texts are CC BY-NC-SA, so the inputs and keys of the four Arabic cells stay on this computer. A clean clone must rebuild Arabic, and it cannot recheck those four cells. limits.json carries the sentence to print beside their status.
- **Tuning.** Two design rounds, on controls with seeds 1 to 3 and 11 to 13. Then one small tuning run for each of six cells, with seeds 1 to 4 and negatives. The true keys were looked at first, with seeds 1 to 20. Round 2 made the link between the frequency of a code and the place of its word in the list stronger, and lowered the search budget (fewer trials, 2 starts and not 3, 1 letter key kept and not 2).
- **Recovery without errors.** The plan asks for a recovery test at 0% error before the final runs. The tests before them used 5%. The tests at 0% came after the final runs; they pass with the solver unchanged. One of them solves one part of a made text and reads the other part with the exported key.
- **Speed.** The code search gets slow on a text with long runs of one repeated word. In these cells no run was lost to the time limit. The code was left as it is.

`python -m arena recheck` found 0 differences in all 11 run folders (recheck.json). It ran on the computer that has the Arabic files. A clone cannot repeat it for the four Arabic cells.

# Decipherment methods and what they imply for the Voynich

**Bottom line:** No reading has survived testing. The realistic output is a tested map of which ciphers and languages are excluded, plus a better account of how the text was made. A translation is a low-probability outcome.

Two or more 2026 preprints already did much of the obvious work, so replicate and fill their gaps. I read cited sources in full text or extracts. Items marked UNVERIFIED I did not read in the source. All 2026 Voynich papers here are unreviewed preprints.

## 1. Why some cases fell

**(a) Established**

| Case | What made it solvable |
|---|---|
| Ugaritic | 30 signs and a Semitic relative [1]. Bauer assigned about 20 values in five days [2]. |
| Linear B | About 6,058 inscriptions, Kober's inflection tables, and Cretan place names as the anchor. The language proved to be Greek, against Ventris's own expectation [3]. |
| Maya | Landa's "alphabet", re-read as syllabic, and a known language family [4]. |
| Copiale | About 75,000 characters. An automatic attack over 40+ languages failed because it assumed the wrong cipher type. Clustering signs by context, then assuming homophones, worked [5]. |
| Zodiac 340 | Solvers that assumed plain homophonic substitution could not succeed. A period-19 anomaly pointed to transposition, and 655,088 variants were queued [6]. |

**Still unsolved**
- **Linear A:** about 7,500 characters and no anchor [7].
- **Rongorongo:** 26 texts, little context, poorly attested old language [8].
- **Indus:** mean inscription length 4.4 signs [9]. Whether it is writing at all is disputed.

**Implication (my inference):** The Voynich has enough text (about 38,000 words). It lacks an anchor, agreed sign units and a known cipher type. Copiale and Zodiac show that a wrong cipher type defeats even a good solver.

## 2. Computational methods

| Method | Needs | Published result | Failure mode |
|---|---|---|---|
| Cipher-type classifier | Closed list of types | 82.78% on ACA ciphers [10] | Cannot say "none of these" |
| Bayesian/EM homophonic solver | Known language and type | First automatic solution of Zodiac 408 [11] | Local optima, wrong type |
| Neural substitution solvers | Synthetic training ciphers | Up to 84% accuracy with 20% noise, length 256, 1:1 ciphers [12] | Not tested on verbose ciphers |
| LSTM homophonic | Key shared across the dataset | Near-perfect [13] | Does not recover an unknown key |
| Lost-language models | Known relative | Ugaritic: 29/30 letters, 60% of cognates [1]. Linear B: 67.3% of cognates [14] | Relative supplied in advance |
| Unknown relative | Phonetic prior | Iberian names: 75% precision@10, no strong support for Basque [15] | Full accuracy cannot be checked |
| Hauer and Kondrak | Substitution plus anagramming | 93% word accuracy, 5 languages [16] | See below |

On the Voynich, Hauer and Kondrak's method ranked Hebrew first. A native speaker called the first line "not quite" coherent, and it needed spelling corrections [16].

I found no published benchmark of LLMs on undeciphered scripts.

## 3. State of the Voynich evidence

**(a) Well supported: measured in more than one study, not peer reviewed**
- The last glyph of a word predicts the first glyph of the next, at about 0.2 bits [17, 18].
- Word identity predicts the next word by under 1% of token entropy, against 2–10% in controls [18].
- Low entropy, Zipf-like counts and "looks like gibberish" classifiers do not decide the question. One such classifier also called 53 of 54 enciphered real texts gibberish [17].

**Single study, needs replication**
- The edge link stops at line breaks, unlike in every plaintext tested [17].
- Word pairs recur at 0.071, against 0.139–0.411 in 28 natural texts [17].

**(b) Contested**
- **Meaningless or enciphered?** Copying beats every one-key cipher on held-out statistics, but two-key ciphers do equally well [17]. Schwartz favours a keyless procedure, but says some content is AI-generated and still being validated [19].
- **Is the edge link abnormal?** It exceeds all 29 plaintexts in [17], but matches a recipe collection in [19].
- **Naibbe-type ciphers.** Zhang and Sheng's solver read 33–85% of solved tokens in 15 of 16 languages, and excludes their fitted version there [17]. Schwartz's solver had no power on freshly randomised tables in 1,370 trials [19]. Greshko says the cipher is not a solution in itself [20].
- **Hebrew and Arabic.** They stay "open" largely because solvers are weak there [17, 19]. That is not evidence for them.
- **Remaining cipher.** One two-key nomenclator survives in those two languages, but needs over half the words miscopied. The rule excluding the other 14 was set after the tests ran [17].

**(c) Speculation**
- Any specific plaintext, language or author.
- A short hidden message. Most ways of writing one would escape current tests [17].

## 4. What counts as proof

1. **Length well beyond unicity distance.** Shannon says a solution near or below that length is "highly suspicious", and cites the "Roger Bacon" manuscript as an example of the problem [21]. Zodiac 340 passes: a limit of at most 152 against 340 characters [6]. For the Voynich, use measured accuracy-versus-length curves, because its key space is undefined.
2. **Few free choices.** Free anagramming fits almost anything and cannot be tested [19]. Count every choice, including spelling fixes.
3. **Held-out prediction.** Freeze the key, then read unseen pages.
4. **Matched decoys.** An unconstrained solver "gained" 4.1 bits per word on Hebrew over a meaningless control. This fell to 0.26 once the output had to be language-shaped [19].
5. **One language only.** The same pages must not decode equally well into two.
6. **Blind replication** by people given only the key and rules.
7. **External fit** to pictures or labels, predicted in advance.

## 5. Recommended programme, in order

The thresholds are my proposals. Fix them in writing before any run.

**E0. Lock and self-test (gate)**
- Freeze two transliterations (ZL and IT), and hash-lock a sealed page set. Kummervold's 125 unopened pages are a model [22], but prior publications mean no set is truly unseen.
- *Control:* feed the whole pipeline, LLM agents included, 20 generated meaningless texts and 20 enciphered texts, unlabelled.
- *Pass:* at most 1 false reading, and at least 16 ciphers recovered. *Fail:* do not touch the manuscript.

**E1. Replicate the key measurements**
- Edge link, line-break reset, next-word prediction, word-pair recurrence.
- *Controls:* at least 30 natural texts laid into the same lines, including recipes, glossaries and catalogues, plus copying and Naibbe output.
- *Pass:* the manuscript lies outside every natural control in both transliterations, with uncertain spaces kept and removed, and under at least two glyph parsings. *Fail:* drop that claim.

**E2. Solver power map (highest value)**
- Cipher family × language × copying-error rate, at manuscript length. Include randomised verbose tables, to settle the [17]/[19] conflict.
- *Controls:* 20 enciphered texts per cell, plus versions with scrambled plaintext.
- *Power:* at least 16 of 20 recovered and at most 1 false positive. *Excluded:* the cell has power and the manuscript scores below all 20. Otherwise report "untestable", never "open".

**E3. Hebrew and Arabic**
- Build a solver that reads Hebrew controls first, then test the surviving nomenclator.
- *Pass/fail:* as E2. If no solver reaches power, stop and say so.

**E4. Joint generator**
- Seek one process, meaningful or not, that yields the edge link, line-break reset and spacing together. No program tested so far does [17].
- *Control:* equal parameter and search budgets for copying and cipher models.
- *Pass:* all held-out statistics fall inside the central 95% on sealed pages. Success shows sufficiency, not that the text is meaningless.

**E5. Anchors: labels and pictures**
- *Null:* pictures shifted along the book, matched for scribe and quire. *Power check:* planted links.
- *Pass:* corrected p < 0.01, repeated on sealed pages. Low prior: one test on 118 herbal pages found nothing, though it would miss weak links [17].

**E6. Adjudicate any candidate reading**
- *Control:* the same search budget on 20 decoys.
- *Pass:* beats all decoys, works in one language, reads sealed pages with a frozen key, and two blind teams agree on at least 80% of words. One failure rejects it.

**Use of LLM agents:** Building solvers, gathering period corpora, attacking results and blind replication. Never let them judge whether output "looks like" a language, because that repeats the error in criterion 4.

**Recommendation:** Commit to E0–E2 first. They stay useful whatever the answer is, and decide whether E3–E6 are worth running.

**Gaps:** I did not open Timm and Schinner, Rugg, Currier, Davis or the Naibbe paper itself (only its author's page). Claims about them come through [17–20] and are UNVERIFIED at source.

## Sources
1. https://aclanthology.org/P10-1107.pdf
2. https://cojs.org/ugaritic_alphabet_tablet-_14th-13th_century_bce/
3. https://en.wikipedia.org/wiki/Linear_B (secondary)
4. https://en.wikipedia.org/wiki/Maya_script (secondary)
5. https://aclanthology.org/W11-1202.pdf
6. https://arxiv.org/pdf/2403.17350
7. https://theconversation.com/cracking-the-code-can-ai-help-us-decipher-ancient-languages-288238
8. https://en.wikipedia.org/wiki/Rongorongo (secondary)
9. https://arxiv.org/pdf/2604.17828
10. https://www.cryptool.org/download/ncid/Detect-Classical-Cipher-Types-with-Feature-Learning_AusDM2021_PrePrint.pdf
11. https://aclanthology.org/P11-1025.pdf
12. https://arxiv.org/pdf/2012.15229
13. https://arxiv.org/pdf/2606.05078
14. https://arxiv.org/pdf/1906.06718
15. https://arxiv.org/pdf/2010.11054
16. https://aclanthology.org/Q16-1006.pdf
17. Zhang and Sheng: https://arxiv.org/pdf/2610.34499
18. Rozanova and Temerev: https://arxiv.org/pdf/2608.17096
19. Schwartz: https://bootloops.ai/voynich.pdf
20. https://www.michaelgreshko.com/naibbe-cipher
21. https://pages.cs.wisc.edu/~rist/642-spring-2014/shannon-secrecy.pdf
22. Kummervold: https://arxiv.org/pdf/2612.17262
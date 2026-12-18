# Voynich Manuscript — methods for a defensible decipherment

*Research status, 16 December 2026*

**Recommendation — make the first objective the elimination of explanations, followed by the recovery of reproducible readings.** A programme that establishes which encodings remain plausible would advance knowledge even if it never produces a translation.

[Yale’s catalogue](https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript) still describes MS 408 as undeciphered. Whether it is encrypted remains an open question.

## A. Established findings

### 1. What successful decipherments had in common

| Case | What enabled the breakthrough |
|---|---|
| **Linear B** | Alice Kober identified grammatical inflections. Michael Ventris constructed a syllabic grid and tested Cretan place names. A newly examined tablet subsequently yielded *ti-ri-po-de*, Greek for two tripods, alongside a tripod drawing and the numeral two. [Cambridge, pp. 2–5](https://www.classics.cam.ac.uk/sites/default/files/process.pdf) · [Chadwick, ch. 6](https://www.cambridge.org/core/books/abs/decipherment-of-linear-b/decipherment-and-the-critics/02E5F5DE5204E1DBC5D591D9CD13D1F7) |
| **Ugaritic** | A small alphabet, geographical evidence, Semitic grammatical patterns and Hebrew cognates constrained possible readings. A surviving alphabet tablet also pairs Ugaritic consonants with Akkadian syllabic signs. [Snyder et al., §3](https://people.csail.mit.edu/bsnyder/papers/bsnyder_acl2010.pdf) · [Mnamon, formal characteristics](https://mnamon.sns.it/index.php?cont=315&id=30&lang=en&page=Scrittura) |
| **Maya** | Recognising that writing combined syllables and whole-word signs allowed phonetic readings across inscriptions. Chemical analysis independently identified cacao in a vessel bearing proposed cacao glyphs. [Dresden Library](https://www.slub-dresden.de/en/explore/manuscripts/the-dresden-maya-codex/deciphering) · [Hall et al., 1990](https://www.cambridge.org/core/journals/american-antiquity/article/abs/cacao-residues-in-ancient-maya-vessels-from-rio-azul-guatemala/941ABB5996FA30C84EAED017E010B738) |
| **Copiale** | Context clustering, German letter sequences and repeated testing revealed that ordinary Roman letters represented spaces. Multiple symbols represented the same letter, while others encoded letter groups. Eight large symbols remained unresolved in the initial publication. [Knight et al., 2011, §§4–7](https://aclanthology.org/W11-1202.pdf) |
| **Zodiac 340** | The breakthrough combined rearrangement of character positions with homophonic substitution. Three initially recovered phrases constrained 27 of 63 symbol types. The emerging key extended to the remaining sections. Some corrections remained interpretative. [Oranchak et al., 2024, §§5.4–5.5](https://arxiv.org/html/2403.17350v1) |
| **Mary Stuart’s correspondence** | Researchers recovered letter substitutions first, then words, names and abbreviations through repeated contexts and surviving plaintext copies. Almost all 219 symbol types were identified. [Lasry et al., 2023, §§4.4–4.6](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2160677) |

**The transferable lesson:** constrain the interpretation through independent evidence, then demonstrate that the same rules explain additional material.

### Why other scripts remain unresolved

- **Linear A:** Some sign values and place names can be inferred through Linear B. Short, formulaic inscriptions provide little syntax, and the underlying language remains poorly understood. [Salgarella, summary and pp. 10–12](https://api.repository.cam.ac.uk/server/api/core/bitstreams/f6fd5b2a-3c52-4edd-856e-def4e71eb8db/content)
- **Rongorongo:** The surviving corpus is small. Researchers lack an agreed sign inventory and have yet to establish whether it represents spoken language. [Lastilla et al., §1](https://iris.uniroma1.it/retrieve/e383532e-0cfa-15e8-e053-a505fe0a3de9/Lastilla_Modelling-the-Rongorongo_2021.pdf) · [Valério et al., 2022](https://iris.uniroma1.it/handle/11573/1696647)
- **Indus:** Inscriptions are generally short, no bilingual inscription is known, and both the underlying language and the linguistic status of the signs remain disputed. [Antiquity, 2025, Frontispiece 2](https://www.cambridge.org/core/journals/antiquity/article/editorial/8146F73CE1FBA7CD962C9026341D78C4)

Voynich has a substantial surviving text. Its fundamental measurement problem is that even its transcription units remain uncertain. The commonly used EVA alphabet explicitly represents visible shapes without determining their linguistic units. [Zandbergen, EVA and transliterations](https://www.voynich.nu/transcr.html)

### 2. What computational methods actually achieve

The following are published benchmark results. Their accuracy measures are different and should be interpreted separately.

| Method | Requirements, results and limitations |
|---|---|
| **Cipher classification** | Leierzopf et al. report **80.24%** classification accuracy across 56 classes, including plaintext, using English samples of 100 characters. An unfamiliar system can fall outside every trained class. [2021, Tables 2 and 6](https://ecp.ep.liu.se/index.php/histocrypt/article/download/164/120/63) |
| **Homophonic substitution** | Multiple symbols can encode one plaintext letter. Ravi and Knight recovered **97.8%** of Zodiac 408 positions using Bayesian inference with English word and three-letter models, versus **23%** with three-letter models alone. [2011, Fig. 2](https://aclanthology.org/P11-1025.pdf) |
| **Hidden Markov models and expectation maximisation (HMM/EM)** | Fix the likely plaintext letter transitions and learn the probabilities of emitting each cipher symbol. On Zodiac 408, average accuracy rose from **18% to 90%** with 100 random starts instead of one. The language model included Zodiac writings. Incorrect reading order defeated the approach on Z340. [Berg-Kirkpatrick and Klein, 2013, §§2–3](https://nlp.cs.berkeley.edu/pubs/BergKirkpatrick-Klein_2013_Decipherment_paper.pdf) |
| **Neural substitution solving** | A Transformer trained on synthetic ciphers using symbol recurrence achieved **1.9% symbol error** on Zodiac 408. A historical Charles I cipher produced **18% error**. Short texts and unfamiliar conventions remain difficult. [Kambhatla et al., 2023, §§5.2–5.3](https://aclanthology.org/2023.findings-eacl.160.pdf) |
| **Unknown-language identification** | Hauer and Kondrak achieved **97.1%** identification across 380 languages on substituted human-rights declarations. A separate anagram experiment recovered **93.8%** of words across five languages, assuming the correct language was supplied. [2016, Tables 1–2](https://aclanthology.org/Q16-1006.pdf) |
| **Related-language decipherment** | Snyder’s Bayesian model used annotated Hebrew and recovered **29/30** Ugaritic letter correspondences and **60.42%** of distinct words having Hebrew cognates. It needs a suitable related language. [2010, §§7–8](https://people.csail.mit.edu/bsnyder/papers/bsnyder_acl2010.pdf) |
| **Neural cognate matching** | Luo, Cao and Barzilay obtained **84.7%** on curated Linear B–Greek word pairs and **67.3%** with the Greek vocabulary restricted to names. A modified replication removing unavailable benchmark information averaged **75.8%** on the full pairing task. [2019, Table 3](https://aclanthology.org/P19-1303.pdf) · [Tamburini, 2025, Table 3](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2025.1581129/full) |
| **Verbose ciphers** | One plaintext unit expands into several written symbols. Discovering the boundaries is a separate problem. Automatic segmentation of numerical ciphers produced about **2% error** on synthetic samples and **27%** on three historical homophonic examples. These measure segmentation alone. [Aldarrab and May, 2022, Tables 2–3](https://aclanthology.org/2022.emnlp-main.44.pdf) |
| **Nomenclators** | These mix letter substitutions with codes for entire words. Recover common letters, then infer codewords through context, repeated occurrences and external documents. On simulated Voynich-like nomenclators, one recent word solver recovered at most **8%** of codewords at the fitted copying-error rate. [Zhang and Sheng, 2026, §6.3, preprint](https://arxiv.org/html/2610.34499v2#S6.SS3) |

## B. Contested interpretations and standards of proof

### What recent Voynich research changes

**Hebrew remains unproven.** Hauer and Kondrak explicitly report that their attempted Voynich decipherments lacked grammatical and semantic consistency. Their language rankings also varied by method. [Original paper, §§5.2–5.4](https://aclanthology.org/Q16-1006.pdf) · [Bowern and Lindemann, §5.2](https://www.info-quest.org/documents/PDF/Bowern-2021-The-linguistics-of-the-voynich-manu.pdf)

**Meaningful encryption remains possible.** Greshko’s Naibbe cipher demonstrates that Latin and Italian can produce several Voynich-like statistical properties. It supplies a useful experimental control. [Author’s account, 2025](https://www.michaelgreshko.com/naibbe-cipher)

Three particularly relevant **2026 preprints** deserve replication:

- [Rozanova and Temerev, Table 7](https://arxiv.org/pdf/2608.17096#page=18) found similar conditional glyph entropy in Voynich, Naibbe ciphertext and generated pseudo-text. Dependence between adjacent word-edge glyphs was **0.197 bits** in Voynich versus **0.006–0.009** in the two imitation methods.
- [Zhang and Sheng, §5.3](https://arxiv.org/pdf/2610.34499v2#page=19) found that a gibberish classifier misclassified **53 of 54** meaningful word-code ciphertexts. Their calibrated attacks also failed to recover readable Voynich plaintext.
- [Chunaev, December 2026, Table 12](https://arxiv.org/pdf/2612.21159#page=32) found substantial statistical evidence of edited repetition in both Voynich and a meaningful Naibbe ciphertext. This weakens arguments that repetition alone establishes meaningless copying.

### What would constitute proof?

Shannon’s approximate **unicity distance** is

\[
U \approx \frac{H(K)}{D}
\]

where \(H(K)\) measures key uncertainty and \(D\) measures plaintext redundancy per character. It estimates how much ciphertext may distinguish competing solutions under specified assumptions. Neither quantity is established for Voynich. [Shannon, 1949, p. 660](https://www.cs.virginia.edu/~evans/greatworks/shannon1949.pdf#page=5)

A convincing decipherment should therefore satisfy five requirements:

1. Explicit, reproducible rules covering the claimed material.
2. An accounting of every adjustable parameter, exception, deletion and alternative reading.
3. Successful prediction on previously withheld material.
4. Better performance than equally optimised false explanations.
5. Independent blind replication, including grammatical and semantic interpretation.

The danger is measurable. [Raghavendra, 2026, §6.3, preprint](https://arxiv.org/pdf/2608.02999#page=8) constructed a nonphonetic emblem system on which six inferred Sanskrit keys each parsed over **93.5%** of the corpus, while agreeing on only **9.3%** of sign values.

## C. Proposed experiments, ranked

These thresholds are **my proposed preregistration criteria**. They are hypotheses to test, with no claim that they have already passed.

First, reserve approximately 20% of whole quires for final testing. Freeze the transcription versions, candidate languages, search budgets and scoring rules. Use separate development material. Follow [preregistration principles](https://www.cos.io/initiatives/prereg) and correct for multiple searches using the [maximum-statistic approach](https://www.uwo.ca/bmi/cbs/img/Nichols_HBM_2002.pdf#page=7).

| Rank | Experiment and control | Pass criterion |
|---|---|---|
| **1** | Build a blind benchmark of historical-language texts encrypted through substitution, homophonic, verbose and nomenclator systems. Include copying generators and unseen cipher families. | For each tested family, recover at least 80% of plaintext characters in 18/20 positive controls. Accept at most 5/100 negative controls. Otherwise declare that attack inconclusive. |
| **2** | Reproduce word-edge dependence using EVA and v101. Compare with 999 shuffles preserving word lengths, line positions and section frequencies. | Exceed the corrected 99th percentile in both transcriptions and independently in Currier A and B. |
| **3** | Compare explicit copying generators against cipher models with equal search budgets. Predict withheld glyphs, charging for model complexity. | Win by at least 0.05 bits per glyph, with a quire-bootstrap 99% confidence interval excluding zero across both transcriptions. |
| **4** | Run calibrated language identification, homophonic EM and variable-length segmentation. Compare against scrambled texts and unrelated language models. | The same language wins across five independent runs, beats 99% of matched controls and retains 90% agreement on frequent sign mappings. |
| **5** | Freeze the strongest key. Have an independent agent implement it without seeing proposed translations. Test 24 withheld illustration labels against four matched image choices each. | Identical mechanical decoding and at least 14/24 correct image matches, with a corrected permutation probability below 0.01. Require independent linguistic examination of connected prose before claiming decipherment. |

Use LLM agents to implement competing models, construct adversarial controls and audit exceptions. Keep final scoring deterministic wherever possible.

**The most valuable first result would be a reliable boundary between recoverable and unrecoverable systems.** That would establish what subsequent failures actually tell us about MS 408.

All empirical figures above come from the linked source texts. I have not independently rerun the published experiments. The proposed programme remains untested.
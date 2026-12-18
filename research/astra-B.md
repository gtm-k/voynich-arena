# Voynich Manuscript — state of knowledge

**Research cutoff: 16 December 2026**

**Bottom line.** The manuscript is a genuine historical object with exceptionally structured writing. No published decipherment has established a reproducible, linguistically coherent reading. Recent controlled experiments have considerably weakened the argument that its statistical complexity alone demonstrates meaningful language. [Yale](https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript) · [Zhang & Sheng, November 2026](https://arxiv.org/abs/2610.34499v2)

Sources are linked alongside findings. **UNVERIFIED** indicates that I could consult secondary evidence only. Recent preprints warrant independent replication.

## 1. Physical evidence

### Established

- **Radiocarbon dating.** Arizona tested parchment from folios 8, 26, 47 and 68. The combined calibrated interval was **1404–1438 CE at 95.4% probability**, assuming a common production period. The measurement dates the animal skins. The writing could be later. [Hodgins, 2009, Figure 7](https://www.voynich.nu/papers/Carbon_GH_2009.pdf#page=8)
- **Materials.** McCrone found iron-gall ink in text and drawings, probably the same formulation. Numbering and the Latin alphabet on f1r probably used different inks. Blue is ground azurite, red-brown is red ochre, and green contains copper compounds consistent with copper resinate and atacamite-like materials. [Original laboratory report, pp. 5–6](https://library.yale.edu/sites/default/files/2026-06/voynich_analysis.pdf#page=5)
- **Codicology.** Yale catalogues 102 parchment leaves, including unusual foldouts. Missing leaves, surviving stubs, quire numbering and rebinding complicate reconstruction. [Yale catalogue](https://pre1600ms.beinecke.library.yale.edu/docs/pre1600.ms408.HTM) · [Davis, 2025](https://manuscriptroadtrip.wordpress.com/2025/01/19/voynich-codicology/)
- **Multispectral imaging.** Ten pages photographed in 2014 became publicly available in 2024. Imaging confirmed the Tepenecz inscription and three parallel alphabet columns on f1r. No evidence of earlier erased writing appeared in the sampled pages. [Davis, 2024](https://manuscriptroadtrip.wordpress.com/2024/09/08/multispectral-imaging-and-the-voynich-manuscript/)
- **Provenance.** Georg Baresch described the mysterious illustrated manuscript in 1639. Johannes Marcus Marci subsequently sent it to Athanasius Kircher around 1665–66. Wilfrid Voynich acquired it in 1912. Hans Kraus donated it to Yale in 1969. [Correspondence](https://www.voynich.nu/letters.html) · [Yale](https://pre1600ms.beinecke.library.yale.edu/docs/pre1600.ms408.HTM)

### Contested

Rudolf II's supposed purchase for 600 ducats rests on Marci reporting another person's account. Roger Bacon's authorship remains speculative. [Original letter transcription](https://pre1600ms.beinecke.library.yale.edu/docs/pre1600.ms408.HTM)

Lisa Fagin Davis distinguishes **five scribal hands** using handwriting differences. Timm's 2026 critique argues that diagnostic glyph variants overlap extensively and may reflect evolving handwriting. [Davis](https://manuscriptroadtrip.wordpress.com/2025/01/19/voynich-codicology/) · [Timm](https://www.academia.edu/164902241/One_Hand_Five_Labels_A_Critical_Examination_of_the_Five_Scribe_Hypothesis_for_the_Voynich_Manuscript)

Layfield and Davis (2026) found unusually strong textual similarity within folded sheets and proposed reading them as independent four-page units. Timm argues that Currier differences confound this inference. **Original reading order remains unresolved.** [Study, §§55–58](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/2026-layfield-davis-2331.pdf#page=21) · [Critique](https://www.academia.edu/170072857/The_Singulion_and_the_Sequence_A_Methodological_Review_of_Layfield_and_Davis_on_the_Voynich_Manuscript)

## 2. Text statistics

| Established observation | Evidence and implications |
|---|---|
| Currier A/B | Two statistical varieties occur even within herbal pages. EVA `dy` strongly favours B, while `or` and `ol` favour A. Their linguistic interpretation remains open. [Currier](https://www.voynich.nu/extra/curr_main.html) · [Reanalysis](https://www.voynich.nu/extra/curabcd.html) |
| Conditional entropy | Next-character uncertainty is **2.114 bits** under maximal transcription and **2.475** under minimal transcription. Across 311 Wikipedia language samples, the reported range was 2.77–6.14. Glyph segmentation matters substantially. [Lindemann & Bowern, §§4.3–4.4, Appendix A](https://alumniacademy.yale.edu/sites/default/files/2021-07/Character%20Entropy%20in%20Modern%20and%20Historical%20Texts%20Comparison%20Metrics%20for%20an%20Undeciphered%20Manuscript.pdf) |
| Zipf distribution | Word frequencies approximately follow Zipf's law. Meaningless generators can reproduce this property. [Reddy & Knight, §4.1](https://aclanthology.org/W11-1511.pdf) · [Rugg & Taylor](https://www.academia.edu/79938726/Hoaxing_statistical_features_of_the_Voynich_Manuscript) |
| Word structure | Zattera's twelve optional glyph positions accommodate 86.6% of readable occurrences but only 51.3% of distinct forms in his filtered sample. [Zattera](https://mzattera.github.io/v4j/005/) · [Stolfi's alternative grammar](https://www.ic.unicamp.br/~stolfi/EXPORT/voynich/00-06-07-word-grammar/) |
| Layout | EVA `p` often opens paragraphs. `p/f` favour first lines, `m/g` favour line endings. Position effects extend inside lines. [Feaster, §§1–2](https://ceur-ws.org/Vol-3313/paper12.pdf) |
| Labels | Over half of 1,159 label tokens begin with `o`. Own-page recurrence was 14.4%, against 12.3–14.6% after random reassignment, p=.09. [Zhang & Sheng, §7, preprint](https://arxiv.org/pdf/2610.34499#page=31) |
| Topics | Herbal and pharmaceutical sections show particularly strong vocabulary similarity. Computational clusters also track combinations of illustration subject and attributed scribe. [Montemurro & Zanette](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0066344) · [Sterneck et al.](https://arxiv.org/pdf/2107.02858) |

**Important recent challenge.** Rozanova and Temerev (2026) find weak predictability between successive whole tokens alongside strong dependencies between neighbouring boundary glyphs. Uncertain spaces behave differently from definite ones. [Preprint](https://arxiv.org/abs/2608.17096)

## 3. Major proposed solutions

The following covers the principal historical and widely discussed modern claims. An exhaustive catalogue of private and online proposals is impractical. [Bibliography](https://www.voynich.nu/refs.html)

| Proponent | Claim and assessment |
|---|---|
| [Newbold, 1928](https://oncle-dom.fr/biblio/1928-Newbold-The%20Cipher%20of%20Roger%20Bacon.pdf#page=94) | Bacon's microscopic shorthand and anagrams. Manly exposed unreliable ink-edge readings and unconstrained rearrangement. [Critique](https://www.voynich.nu/solvers.html) |
| Feely, 1943 | Abbreviated Latin substitution. Inauthentic abbreviations and unacceptable Latin. |
| Strong, 1945 | Polyalphabetic medieval English by Anthony Askham. Incomplete rules and implausible English. |
| Brumbaugh, 1974–76 | Numerical cipher yielding plant and astronomical names. Multiple plaintext choices per symbol make readings underdetermined. |
| [Child, 1976](https://documents.theblackvault.com/documents/nsa/voynichmanuscript-nsa1.pdf#page=50) | Germanic plaintext. Tentative Scandinavian word reconstructions depend on speculative letter assignments. |
| Stojko, 1978 | Vowelless Ukrainian correspondence. Arbitrary vowel restoration and word boundaries. |
| Levitov, 1987 | Flemish-based creole describing Cathar rites. Linguistic objections and contradictory historical evidence. [Stallings](https://www.bibliotecapleyades.net/ciencia/esp_ciencia_manuscrito04.htm) |
| [Tucker, Talbert and Janick](https://umb.herbalgram.org/media/3jojkmox/issue100.pdf#page=74) | Colonial Mexican plants and Nahuatl. Chronology, uncertain botanical matches and missing grammatical evidence undermine the proposal. |
| [Bax, 2014](https://stephenbax.net/wp-content/uploads/2014/01/Voynich-a-provisional-partial-decoding-BAX.pdf) | Partial phonetic readings including Taurus and juniper. Assumed plant identities and label locations remain uncertain. |
| [Hauer & Kondrak, 2016](https://aclanthology.org/Q16-1006.pdf#page=10) | Anagrammed Hebrew substitution. Statistical preference produced incoherent text requiring spelling corrections before machine translation. |
| [Herrmann, 2017](https://arxiv.org/abs/1709.01634) | Inverted Pahlavi characters. Proposed correspondences without continuous translation. |
| [Gibbs, 2017](https://bibliotecapleyades.net/ciencia2/esp_ciencia_manuscrito11.htm) | Latin medical shorthand. Published readings contain grammatical and abbreviation errors. |
| [Ardıç and Asgarov](https://dergipark.anas.az/index.php/turkology/article/view/1625) | Old Turkic. Their f33v paper explicitly allows alphabet changes during reading, weakening independent validation. |
| [Cheshire, 2019](https://research-information.bris.ac.uk/ws/files/201563069/Full_text_PDF_accepted_author_manuscript_.pdf) | Ischian proto-Romance. Circular image interpretation and selective multilingual dictionary matching. [Davis's rebuttal](https://arstechnica.com/science/2019/05/no-someone-hasnt-cracked-the-code-of-the-mysterious-voynich-manuscript/) |
| [Crowe, 2022](https://www.academia.edu/123888667/The_Voynich_Manuscript_Decoded) | Arabic Cathar account. A 2026 exploratory retest found no advantage over chance on twelve claimed zodiac words. [Retest, §5](https://www.academia.edu/180128705/Statistical_structure_of_the_Voynich_Manuscript_Beinecke_MS_408_an_exploratory_analysis_Version_2_corrects_and_supersedes_the_February_2026_report) |
| [Greshko, 2025](https://github.com/greshko/naibbe-cipher) | Naibbe demonstrates reversible Latin/Italian encryption resembling Voynichese. Its author explicitly disclaims decipherment. |
| [Andalusian Arabic, 2026](https://www.academia.edu/164851156/WITHDRAWN_Voynich_FINAL_report) | Pharmaceutical interpretation withdrawn by its author after methodological failures. |

**UNVERIFIED originals:** Feely, Strong, Brumbaugh, Stojko and Levitov. I checked [D'Imperio, §§5.2–5.4](https://www.govinfo.gov/content/pkg/GOVPUB-D-PURL-gpo58694/pdf/GOVPUB-D-PURL-gpo58694.pdf#page=41) and [Zandbergen's historical review](https://www.voynich.nu/solvers.html). For modern linguistic critiques, see [Bowern & Lindemann, §5](https://alumniacademy.yale.edu/sites/default/files/2021-07/The%20Linguistics%20of%20the%20Voynich%20Manuscript.pdf).

## 4. Live hypotheses — contested

| Hypothesis | Strongest support | Strongest difficulty |
|---|---|---|
| Verbose cipher | [Naibbe](https://www.michaelgreshko.com/naibbe-cipher) reproduces many properties using historically feasible materials. | Vocabulary, A/B differences and layout remain problematic. [Tests](https://arxiv.org/html/2610.34499v2) |
| Natural language in an unfamiliar script | [Section vocabulary and discourse structure](https://alumniacademy.yale.edu/sites/default/files/2021-07/The%20Linguistics%20of%20the%20Voynich%20Manuscript.pdf) resemble language. | Exceptionally predictable glyphs and weak recurring word-pair relationships. [2026 tests](https://arxiv.org/abs/2610.34499v2) |
| Constructed language | [Systematic word grammar](https://www.ic.unicamp.br/~stolfi/EXPORT/voynich/00-06-07-word-grammar/) suits a deliberately organised vocabulary. | No independently recovered semantic system or productive grammar. |
| Meaningless self-copying | [Timm & Schinner](https://www.academia.edu/39257842/A_possible_generating_algorithm_of_the_Voynich_manuscript) reproduce repetition and frequency patterns. | Simulations exaggerate keyword clustering. [Chunaev, December 2026](https://arxiv.org/abs/2612.21159) |
| Table-and-grille generation | [Rugg & Taylor](https://www.academia.edu/79938726/Hoaxing_statistical_features_of_the_Voynich_Manuscript) reproduce Zipf-like frequencies and word lengths. | Tested implementations overproduce nearby repetitions. [Comparison](https://arxiv.org/html/2610.34499v2) |

**Most consequential recent result:** Zhang and Sheng's November 2026 preprint found self-copying outperformed tested single-key ciphers on withheld statistics, while two-key and word-class models performed comparably. Their results leave the underlying question unresolved. [Paper](https://arxiv.org/abs/2610.34499v2)

## 5. Machine-readable research materials

I opened and checked these direct downloads. All are distributed under **CC0** according to the [maintainer's explicit licence statement](https://www.voynich.nu/roadmap.html).

| Dataset | Direct download | Recommended use |
|---|---|---|
| Zandbergen–Landini | [ZL3b-n.txt](https://www.voynich.nu/data/ZL3b-n.txt) | Primary analysis |
| Takahashi | [IT2a-n.txt](https://www.voynich.nu/data/IT2a-n.txt) | Transcription robustness |
| Claston v101 | [GC2a-n.txt](https://www.voynich.nu/data/GC2a-n.txt) | Alternative glyph distinctions |
| Currier–D'Imperio | [CD2a-n.txt](https://www.voynich.nu/data/CD2a-n.txt) | Historical replication |
| Combined reference | [RF1b-e.txt](https://www.voynich.nu/data/RF1b-e.txt) | Cross-check ambiguous readings |

[IVTFF documentation and version differences](https://www.voynich.nu/transcr.html). Preserve uncertain spaces, alternative readings, line breaks and paragraph markers.

**Images:** [Yale high-resolution collection](https://collections.library.yale.edu/catalog/2002046) · [Verified IIIF manifest](https://collections.library.yale.edu/manifests/2002046) · [Multispectral TIFFs](https://drive.google.com/drive/folders/1mNQGKQDSCR4M_c2M2JrsU5soghvYwMig?usp=sharing). Image rights are separate from transcription licensing.

## 6. Illustrations and marginalia

- **Plants:** f9v is a strong pansy/violet candidate, supported by Ethel Voynich, Petersen and Sherwood. Species remain disputed. Sherwood's water lily at f2v competes with Petersen's taro. No secure plant-to-word correspondence follows. [Identification database](https://thevoynichgarden.cryptobotany.org/proposals_table) · [Yale f9v](https://collections.library.yale.edu/iiif/2/1006093/full/1000,/0/default.jpg).
- **Zodiac:** Pisces through Sagittarius are recognisable. Aries and Taurus appear twice. Zandbergen transcribes later Romance month annotations corresponding to March–December, including *mars, aberil, may, jong, iollet, augst*. Precise dialect remains contested. [Folio-by-folio table](https://www.voynich.nu/writing.html).
- **f116v:** Apparent Latin, German and Voynich writing. [Albus](https://voynich.nu/mon2012/mon07.html) proposes a medical recipe mentioning goat's milk. Tentative.
- **f17r:** [Pelling](https://ciphermysteries.com/2026/01/22/finally-i-can-read-the-voynich-manuscript) identified Voynich characters under ultraviolet light. His 2026 Occitan *balsamina* reading remains conjectural.
- **f66r:** Salomon's *der Mussdel* and Zandbergen's *Musmel* compete. Neither is secure. [Source](https://www.voynich.nu/writing.html).

## Recommendation

Start with ZL3b, replicate against Takahashi and v101, and reserve entire bifolia for blind testing. Require every proposed decipherment to predict unseen text using frozen rules, outperform matched meaningless generators, explain positional effects and produce independently assessable grammar. Treat botanical guesses as hypotheses throughout.

**The strongest achievable intermediate result may be identifying the generation mechanism before recovering any meaning.**
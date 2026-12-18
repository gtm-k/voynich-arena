**Bottom line (December 2026).** No published reading of the main text survives testing. The object is securely early 15th century (parchment). A one-to-one letter cipher of a normal European language is effectively excluded. More complex ciphers, abbreviated text and meaningless text all remain open. The strongest recent evidence is in unreviewed preprints.

**Tags.** [n] = I read that source, in full or in part. [n*] = claim taken from a secondary page. UNVERIFIED = seen only in a search summary or not confirmed.

## 1. Physical evidence

**(a) Established**
- Four leaves were radiocarbon dated. The published 95% range is 1404–1438 [1]. Zandbergen's recalculation gives 1404–1435 [2]. This dates the parchment, not the writing [2].
- The book has 102 surviving folios of probably 116, in 18 quires of probably 20. The parchment is calfskin [3].
- McCrone report: one iron-gall ink "in all probability" for text and drawings; different inks for folio numbers, quire numbers and the f1r Latin alphabet; blue is azurite [4*]. I could not open the report.
- Ten pages were imaged multispectrally in 2014; Davis released the images in 2024. f1r shows three columns: Roman alphabet, Voynich characters, shifted Roman alphabet [5].
- Tepenec's ex libris puts the book in Prague in the early 17th century [6].

**(b) Contested**
- Five scribes (Davis) [7,8]. Earlier experts, including Panofsky, saw one uniform hand [7]. A machine-learning test reportedly cannot separate Scribes 2 and 3: UNVERIFIED.
- Layfield and Davis (October 2026) argue the sheets were meant as single folded sheets, later misbound [9*]. Reported support: 50 of 52 bifolia are each in one hand, and drawings continue from f78v to f81r [10*].
- The f1r columns are probably Marci's decipherment attempt [1].
- Rudolf II's purchase rests on Marci's letter. Guzy found a 1599 payment of 600 florins to Carl Widemann for alchemical manuscripts, a possible route but not proof [11].

**(c) Speculation**
- Origin: northern Italy (swallow-tail battlements) or southern Germany (closest zodiac parallels) [12,13].

## 2. Text statistics

**(a) Established**
- Second-order entropy is abnormally low. Bennett: 2.22 bits, against 3.01–3.37 for normal languages [14]. A 2026 study with a different alphabet: 2.69, against about 3.5 for Latin, Italian and English [15]. Do not mix the two scales. Changing the alphabet does not remove the effect [16].
- Currier A and B differ statistically and largely follow the hands [7].
- Words follow a rigid template: 12 "slots" describe 86.6% of tokens [17].
- Position matters. Paragraphs tend to start with gallows glyphs; [m] and [g] prefer line ends [18].
- Labels often recur in running text, but rarely near the label [7].
- Vocabulary varies by section [19,20]. The cause is disputed: Zattera attributes it to word structure, not topic [17].

**(b) Contested (2026 preprints)**
- One word barely predicts the next (under 1% of token entropy), below all matched controls [15].
- Adjacent words are linked at their edge glyphs: 0.197 bits, against 0.006–0.009 for the Naibbe cipher and the self-citation generator [15]. Two other preprints also report a link that tested generators miss [21,22]. **This is the best discriminating test I found.**
- Many uncertain spaces may not be word breaks [15].

## 3. Solution claims

None is accepted.

| Claim | Problem |
|---|---|
| Newbold 1921: Bacon, microscopic shorthand | Manly 1931: the marks are not writing; anagramming is too free [1,23] |
| Feely 1943: abbreviated Latin | Unmethodical; unacceptable Latin [1] |
| Strong 1947: polyalphabetic, Ascham | Method undisclosed; implausible plaintext [1,23] |
| Brumbaugh 1970s: digits, Latin | Many-to-many mapping; unconvincing text [1] |
| Stojko 1978: vowelless Ukrainian | Arbitrary vowels and spaces; does not fit the pictures or history [1] |
| Levitov: Flemish-based creole, Cathars | Linguistics and history both contested [1] |
| Rugg 2003: grille hoax | Reproduces no real section; the grille is too late [1] |
| Bax 2014: ten names, 14 letters | Partial; never extended [23*] |
| Hauer–Kondrak 2016: Hebrew anagrams | Tested 43 pages; Esperanto also ranked high [24]. Experts unconvinced [23*] |
| Gibbs 2017: abbreviated Latin | Davis: the Latin does not make sense [23*] |
| Ardıç 2018: Old Turkic | Journal rejected it; linguistic criticism [23*] |
| Cheshire 2019: proto-Romance | Bristol withdrew its press release; Davis: circular [25,23] |
| Hannig 2020: Hebrew; Matarrese: Carnian German | No acceptance found [23*] |
| Brewer–Lewis 2024: Rosettes show conception | Interprets a picture; not a decipherment [26] |
| Greshko 2025: Naibbe cipher | Explicitly not a solution [27*] |
| Best 2026: "Decoded" | Withdrawn by its owner; a companion paper remains online [28] |
| Gropper 2026: meaningless | UNVERIFIED preprint |

**Common failure:** too much freedom in the method, and no test on held-back pages.

## 4. Live hypotheses

**Verbose or homophonic cipher**
- *For:* writing letters as glyph pairs brings enciphered Latin down to Voynich-level entropy [29]. Naibbe does this by hand and can be decrypted [27*,30].
- *Against:* Naibbe misses the edge link and the rare-word vocabulary (41–42% single-use word types, against 70%) [15]. Its reported failure on line effects is UNVERIFIED in the paper itself.
- Zhang and Sheng find that one-key ciphers fit worse than copying, while two-key ciphers fit equally well. Their remaining candidate needs a scribe who miscopies over half the words. It stays open only for Arabic and Hebrew [21]. Their letter solver cannot read Hebrew controls, so this is **not** support for Hebrew.

**Natural language in an unknown script**
- *For:* section vocabulary and long-range word distribution [19].
- *Against:* entropy, weak word order and rigid word shapes [15,16]. Word pairs recur at half the strength of the weakest of 28 real texts [21]. This is the weakest of the four unless the text is heavily abbreviated or transformed.

**Constructed language**
- *For:* the rigid word structure; Friedman favoured it [1].
- *Against:* Tiltman did not confirm it [1]. I found no modern quantitative test, so it is under-tested, not refuted.

**Meaningless or self-citation text**
- *For:* the Timm–Schinner copying process predicts held-out statistics better than any one-key cipher [21]. Human gibberish resembles Voynichese on most measures [31].
- *Against:* it also misses the edge link and vocabulary [15]. Parisel's tests of a grille and a slot generator failed jointly [22]. The gibberish samples were too short to test page-level structure [31].
- Schwartz (2026) favours keyless generation but reports weak traces of content in labels and subject vocabulary [32*].

## 5. Data

Base URL: `http://www.voynich.nu/data/`

| File | Content |
|---|---|
| `ZL3b-n.txt` | Zandbergen–Landini, EVA. Best default; marks uncertain spaces and Davis hands |
| `RF1b-e.txt` | Reference merge of ZL and v101 |
| `IT2a-n.txt` | Takahashi |
| `GC2a-n.txt`, `voyn_101.txt` | v101 (IVTFF and original) |
| `FG2a-n.txt`, `CD2a-n.txt` | Friedman group; Currier–D'Imperio (both incomplete) |

- **Licence:** I found no explicit licence, only a site copyright notice [33]. Ask before redistributing.
- **Version trap:** the README still names older files; use the directory listing.
- **Sensitivity check:** ZL has 36,278 words and v101 has 38,242, not counting uncertain spaces [33]. Run every result on at least two files.
- **Images:** Yale manifest `https://collections.library.yale.edu/manifests/2002046`; PDF `https://collections.library.yale.edu/pdfs/2002046.pdf`. Yale's rights note puts copyright responsibility on the user [34]. Multispectral files are linked from [5].

## 6. Illustrations and marginalia

**(a) Secure**
- Ten zodiac signs, Pisces to Sagittarius. Aries and Taurus appear twice. Capricorn and Aquarius are missing, probably on a lost leaf [3].
- Month names are in a later hand and a Romance language: mars, aberil, may, jong, iollet, augst, septembr, octembre, novembre, decebre [7].

**(b) Contested**
- Month-name dialect: Zandbergen favours Northern French; Occitan and Spanish are also proposed [7].
- f68r3 as the Pleiades: Zandbergen treats it as recognisable [13].
- f66r: Salomon read "der Mussdel"; Zandbergen proposes "Musmel". Neither is generally accepted [7].
- f116v: mixed German and pseudo-Latin, plus two Voynich words. Salomon read "so nimm geiss milch" [1,7]. There is no agreed full reading.
- f17r: largely unreadable. Pelling first noted one or two Voynich words, clear under UV [7].
- Plants: **I found no identification secure enough to use as a crib.** The f35v drawing closely parallels Paris BN Lat. 6823 f60r [13]. O'Neill's sunflower and pepper are no longer generally accepted [13]. Viola on f9v: UNVERIFIED.

**(c) Speculation**
- Using any plant name or marginal note to fix the language of the main text.

## Implications for the project

1. Fix the method before looking, and score it on held-back pages.
2. Run the same solver on enciphered controls and on meaningless text.
3. Require any model to reproduce the edge-glyph link, line effects, vocabulary growth and A/B split together.
4. Do not assume the current page order.

## Sources

voynich.nu pages: 1 `/solvers.html`; 2 `/extra/carbon.html`; 3 `/descr.html`; 6 `/history.html`; 7 `/writing.html`; 12 `/origin.html`; 13 `/illustr.html`; 14 `/a2_char.html`; 33 `/transcr.html`

ceur-ws.org/Vol-3313: 8 `/keynote2.pdf`; 11 `/paper16.pdf`; 17 `/paper10.pdf`; 18 `/paper12.pdf`; 29 `/paper6.pdf`; 31 `/paper4.pdf`

arxiv.org/abs: 15 `/2608.17096`; 16 `/2010.14697`; 21 `/2610.34499`; 22 `/2604.19762`

Others:
- 4 https://ciphermysteries.com/2011/06/01/voynich-the-mccrone-report-now-online
- 5 https://manuscriptroadtrip.wordpress.com/2024/09/08/multispectral-imaging-and-the-voynich-manuscript/
- 9 https://www.livescience.com/archaeology/undeciphered-voynich-manuscript-may-have-been-bound-out-of-order-study-finds (paper: doi.org/10.4000/16k0a, blocked)
- 10 https://elenigmavoynich.com/en/blog/voynich-manuscript-singulions-page-order-layfield-davis
- 19 https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0066344
- 20 https://dhq.digitalhumanities.org/vol/20/1/000857/000857.html
- 23 https://en.wikipedia.org/wiki/Voynich_manuscript
- 24 https://aclanthology.org/Q16-1006.pdf
- 25 https://arstechnica.com/science/2019/05/no-someone-hasnt-cracked-the-code-of-the-mysterious-voynich-manuscript/
- 26 https://academic.oup.com/shm/advance-article/doi/10.1093/shm/hkad099/7633883 (abstract)
- 27 https://wildhunt.org/2026/01/reading-the-unreadable-a-new-study-proposes-cipher-and-tarot-connection.html (paper: doi.org/10.1080/01611194.2025.2566408, blocked)
- 28 https://zenodo.org/records/23576789; https://zenodo.org/records/23604976
- 30 https://github.com/greshko/naibbe-cipher
- 32 https://www.voynich.ninja/thread-6147.html (quoted abstract)
- 34 Yale manifest, above
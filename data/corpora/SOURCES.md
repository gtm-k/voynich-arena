# Sources of the language files

The raw works are in data/corpora/raw, which git ignores. Each folder of a language holds config.json (alphabet, folding, works), model.npz (counts of letter 5-grams), frozen.json (100-word list, T, hashes) and controls.npz (the folded words of the control works, so that a clean clone can make controls). To rebuild: `python -m arena.lang.build latin italian german latin_abbr`. The build refuses a raw file whose SHA-256 is not the one below. Compare a rebuild by content (the arrays in the npz files, and T and the words in frozen.json), not by the bytes of the npz files: another version of numpy or zlib can pack the same numbers in other bytes.

**The control texts are public.** They are in this repository and on the web, and the word lengths of a simple or homophonic control are enough to find its passage. A solver could look the plaintext up in place of reading the cipher. Results count only for solvers that do not read data/corpora/raw or controls.npz; the review of each route checks that.

**Separate roles.** No configured work, no file and no listed text or manuscript number is in two roles. This separates names and files, not all text: two works can quote each other, and two manuscripts can hold the same work. ids.json records what went into the build of German and abbreviated Latin; nothing checks it against clean.txt. results/p2/overlap.json (`python -m arena.lang.overlap`) measures what calibration and control texts still share with the model: "windows" is the share of runs of 40 letters that are equal, "passages" the share of blocks of 2,000 letters that share a passage when spelling or reading errors differ. The second one is needed for German and abbreviated Latin, where the first is nearly blind.

| Language | Windows, calibration | Windows, controls | Passages, calibration | Passages, controls |
|---|---|---|---|---|
| latin | 0.08% | 0.13% | 0.84% | 0.30% |
| italian | 0.00% | 0.00% | 0.00% | 0.00% |
| german | 0.00% | 0.00% | 0.00% | 0.00% |
| latin_abbr | 0.00% | 0.01% | 0.00% | 0.00% |

The largest single value is the Legenda aurea, with 5.3% of its blocks (4 of 75). It is a calibration work, and a likely reason is its quotations of the Bible; this was not checked.

**Licences.** Each line gives the licence as its source states it. Files derived from CC BY-SA works (latin, german) fall under CC BY-SA, and files from CoMMA (latin_abbr) under CC BY, with these sources as credit. Project Gutenberg states the public domain for the USA only.

- **hebrew:** five works from the Sefaria export, each marked "Public Domain" in its file. Works, URLs and hashes: data/corpora/hebrew/README.md.
- **arabic:** five works from OpenITI, CC BY-NC-SA 4.0. Only config.json and the cleaning script are in git; the model, word list, T and control texts are not. Works, URLs, hashes and the rebuild: data/corpora/arabic/README.md.

## latin

Model: the Vulgate, Pliny and medieval prose (Abelard, Aquinas, Albertus), with Isidore on nature. Together they cover the Bible, natural history and scholastic prose. Calibration: the herbal of Macer, the medical work of Celsus, and two medieval story collections. Controls: Felix Fabri, about 1484 to 1488, medieval and near the date of the manuscript. His three volumes are one work, so they are used for nothing else.

**No medieval medical or herbal work was found for the Latin model.** The only one at hand is Macer, and it is in the calibration. The model has medicine and plants from Pliny only, who is classical. Medieval works quote the Vulgate, so the model knows some sentences of the calibration and control texts.

| Role | Work | Folded words |
|---|---|---|
| model | Vulgate | 634,603 |
| model | Pliny, Naturalis historia | 368,425 |
| model | Abelard, 18 works | 829,645 |
| model | Aquinas, 6 short works | 114,685 |
| model | Albertus Magnus, 3 short works | 20,899 |
| model | Isidore, De rerum natura | 10,943 |
| calibration | Macer Floridus, De viribus herbarum | 13,967 |
| calibration | Celsus, De medicina | 101,686 |
| calibration | Gesta Romanorum | 114,933 |
| calibration | Legenda aurea, 19 chapters | 26,473 |
| controls | Fabri, Evagatorium | 468,018 |

| Role | Folder | Title | URL | Licence as stated | Bytes of clean.txt | SHA-256 of clean.txt |
|---|---|---|---|---|---|---|
| model | latin/vulgata_clementina_wikisource | Biblia Sacra Vulgata, Clementine edition (Latin Wikisource transcription of The Clementine Vulgate Project text) | https://la.wikisource.org/wiki/Vulgata_Clementina (95 book pages via API, action=query prop=revisions) | Creative Commons Attribution-ShareAlike License (Latin Wikisource page footer: "hunc textum tractare licet secundum Creative Commons Attribution-ShareAlike License"; version not stated) | 4220909 | 4f35be85bd00b21f13544dcff8fb2d58b2d23b582cb7239bbc6d923be7becedb |
| model | latin/pliny_naturalis_historia | Naturalis Historia (Mayhoff, Teubner 1906) | https://raw.githubusercontent.com/PerseusDL/canonical-latinLit/master/data/phi0978/phi001/phi0978.phi001.perseus-lat2.xml | CC BY-SA 4.0 (README of the repository: "Unless otherwise indicated, all contents of this repository are licensed under a Creative Commons Attribution-ShareAlike 4.0") | 2635526 | 2e8e0774844baa54c2c1fab206b39bc49e6479dffed11d3126cd0b7128853124 |
| model | latin/abaelardus_wikisource | Petrus Abaelardus, 18 works (Dialectica, Sic et non, Sermones, Epistolae, Commentaria in Romanos, Introductiones parvulorum, Theologia christiana, Theologia summi boni, Dialogus, Logica nostrorum, Hexaemeron, Problemata Heloissae, Ethica, Historia calamitatum, Tractatus de intellectibus, Expositiones theologicae, Sententiae, Soliloquium) | https://la.wikisource.org/wiki/Categoria:Opera_quae_Petrus_Abaelardus_scripsit (API, 18 pages) | Creative Commons Attribution-ShareAlike License (Latin Wikisource page footer: "hunc textum tractare licet secundum Creative Commons Attribution-ShareAlike License"; version not stated) | 5711971 | e8b22f2f94497c100f7fc3995232a0b79d5184b4a9d38e628368e2965957cf75 |
| model | latin/aquinas_wikisource | Thomas Aquinas, short works (Compendium theologiae, De unitate intellectus, De regno, In Boethii De hebdomadibus, De ente et essentia, De principiis naturae) | https://la.wikisource.org/wiki/Categoria:Opera_quae_Thomas_Aquinas_scripsit (API, 6 works) | Creative Commons Attribution-ShareAlike License (Latin Wikisource page footer: "hunc textum tractare licet secundum Creative Commons Attribution-ShareAlike License"; version not stated) | 786622 | 7d2c029ec827820b33c7842106c04ff2570e4574a21966be7c53693e60c79563 |
| model | latin/albertus_magnus_wikisource | Albertus Magnus (attributed), De adhaerendo Deo, De quindecim problematibus, De fato | https://la.wikisource.org/wiki/Categoria:Opera_quae_Albertus_Magnus_scripsit (API, 3 works) | Creative Commons Attribution-ShareAlike License (Latin Wikisource page footer: "hunc textum tractare licet secundum Creative Commons Attribution-ShareAlike License"; version not stated) | 143440 | 64f1ca7772f7527cc9fb3f966b28c364d00f8818759ec8621d9d751aab7df2f9 |
| model | latin/isidorus_de_rerum_natura_wikisource | Isidorus Hispalensis, De rerum natura | https://la.wikisource.org/wiki/De_rerum_natura_(Isidorus_Hispalensis) (API) | Creative Commons Attribution-ShareAlike License (Latin Wikisource page footer: "hunc textum tractare licet secundum Creative Commons Attribution-ShareAlike License"; version not stated) | 76903 | 48be751215d7ee3d984d625bbfe252a1f076924b3a64a7446c02cf519698a12e |
| calibration | latin/macer_floridus_wikisource | De viribus herbarum (Macer Floridus), Latin Wikisource transcription of the Panckoucke edition | https://la.wikisource.org/w/index.php?title=De_viribus_herbarum&action=raw | Creative Commons Attribution-ShareAlike License (page footer of la.wikisource: "hunc textum tractare licet secundum Creative Commons Attribution-ShareAlike License"; version not stated; the underlying 19th-c. edition text is separate) | 98047 | 6303a1144a556fec26a642a6af413a17ec01716b6615060d6fa4823cb0467d96 |
| calibration | latin/celsus_de_medicina | De Medicina (Daremberg, Teubner 1891) | https://raw.githubusercontent.com/PerseusDL/canonical-latinLit/master/data/phi0836/phi002/phi0836.phi002.perseus-lat5.xml | CC BY-SA 4.0 (README of the repository: "Unless otherwise indicated, all contents of this repository are licensed under a Creative Commons Attribution-ShareAlike 4.0") | 704708 | a6c319e1489e87ae7e131d0436f96166597d5aa97247ff169e4e9158c3f93be6 |
| calibration | latin/gesta_romanorum_oesterley_wikisource | Gesta Romanorum (Oesterley 1872 edition, 181 chapters, Latin Wikisource) | https://la.wikisource.org/wiki/Gesta_Romanorum_(Oesterley) (API action=parse on /1../181) | Creative Commons Attribution-ShareAlike License (Latin Wikisource page footer: "hunc textum tractare licet secundum Creative Commons Attribution-ShareAlike License"; version not stated) | 758224 | 3242d27854af2481585569cd2315f4fc8b7aef05bf3ef9c5dfa6b10514347524 |
| calibration | latin/legenda_aurea_wikisource | Legenda aurea (19 of the chapters on Latin Wikisource) | https://la.wikisource.org/wiki/Legenda_aurea (prefix pages, API) | Creative Commons Attribution-ShareAlike License (Latin Wikisource page footer: "hunc textum tractare licet secundum Creative Commons Attribution-ShareAlike License"; version not stated) | 183768 | 9defa6e0497f0b58ee3e7c1a304ba00d41c178b6a7f711ac46fe54d4ab718093 |
| controls | latin/fabri_evagatorium_58528 | Evagatorium in Terrae Sanctae, Arabiae et Egypti peregrinationem, vol. 1 | https://www.gutenberg.org/cache/epub/58528/pg58528.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 1005315 | a960b017e95d75fc34b9e1e73b6fe88102d05f7487a4c8ec595aeb3a731db6c1 |
| controls | latin/fabri_evagatorium_60772 | Evagatorium ... vol. 2 | https://www.gutenberg.org/cache/epub/60772/pg60772.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 1157722 | 601183ed67f651bc8a34fa69f31d57ed1b0bfc4a5059cc7bc695fee9f6db8af9 |
| controls | latin/fabri_evagatorium_63139 | Evagatorium ... vol. 3 | https://www.gutenberg.org/cache/epub/63139/pg63139.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 1075855 | 2a1813362c588bc7746bd908b7fd6e1d6e85ddd433484c78a3ffbcc94a8b0bba |

## italian

Model: Boccaccio, Catherine of Siena and Dante, 14th century prose and verse. Calibration: the Libro di Sidrach, an encyclopedia with medicine and plants, and the Libro della cucina, recipes. Controls: the chronicle of Matteo Villani, whose five volumes are one work. Marco Polo was left out: the edition reads as a modern retelling. v is folded to u and j and y to i, as a scribe of the time wrote them; SPEC names this rule for Latin only. Other differences from the Latin folding: w becomes one u and not two, k becomes c, the written letter pairs ae and oe stay as they are, and an apostrophe is a word break, so l'anima is two words.

| Role | Work | Folded words |
|---|---|---|
| model | Boccaccio, Comento | 274,346 |
| model | Catherine of Siena, Dialogo | 143,797 |
| model | Dante, Commedia | 101,605 |
| model | Dante, Vita nuova | 16,405 |
| calibration | Libro di Sidrach | 91,570 |
| calibration | Libro della cucina | 12,205 |
| controls | Matteo Villani, Cronica | 357,461 |

| Role | Folder | Title | URL | Licence as stated | Bytes of clean.txt | SHA-256 of clean.txt |
|---|---|---|---|---|---|---|
| model | italian/boccaccio_comento_dante | Il Comento alla Divina Commedia, vol. 1 (incl. Vita di Dante / Trattatello and compendious redactions) | https://www.gutenberg.org/cache/epub/21424/pg21424.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 530301 | 17dd70ff8cfe02ad581aff46a0e0ea3ce3278fed2b966233ac6ab50c11def7a4 |
| model | italian/boccaccio_comento_47565 | Il Comento alla Divina Commedia, vol. 2 | https://www.gutenberg.org/cache/epub/47565/pg47565.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 606408 | fd4b0727d611a8ad89521414a2be27f1ed8178ac01be55da2d694ca0688e0fe2 |
| model | italian/boccaccio_comento_47566 | Il Comento alla Divina Commedia, vol. 3 | https://www.gutenberg.org/cache/epub/47566/pg47566.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 564448 | e2ebfb9d87fe43409e7a26c471bed743d6d6aaaa4823d3f47a641c46656bb9b2 |
| model | italian/catherine_siena_dialogo | Libro della divina dottrina (Dialogo della divina provvidenza) | https://www.gutenberg.org/cache/epub/26961/pg26961.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 808245 | 91f91afd7f7f2e22d674e5c0ffb388a326509a73e060359b5db70b6b02b43da3 |
| model | italian/dante_commedia | La Divina Commedia (verse) | https://www.gutenberg.org/cache/epub/1012/pg1012.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 549551 | b0a4d29628cf2f5e9b77313bfa304605e5041a2f399c065bedaa627ed7b93356 |
| model | italian/dante_vita_nuova | La vita nuova (prose with sonnets, one paragraph per prose block or stanza) | https://www.gutenberg.org/cache/epub/71218/pg71218.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 94686 | bfe6646209c4f460b3f0035e88fb91be3400fd1d51ee0a4b57a9b299410d3be2 |
| calibration | italian/libro_di_sidrach | Il libro di Sidrach (encyclopaedic Q&A, Italian version) | https://www.gutenberg.org/cache/epub/44549/pg44549.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 496507 | c9710d3c458d5dd5342641ba20c4216e885e70ce5c7b824295d4e7dcd452f1b3 |
| calibration | italian/libro_cucina_sec14 | Il libro della cucina del secolo XIV | https://www.gutenberg.org/cache/epub/33954/pg33954.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 68084 | 855c281efd9a8cc5ed02b92ee48fe567671296abb99aa8e6d23d3ee5be033f06 |
| controls | italian/villani_69898 | Cronica di Matteo Villani, vol. 1 | https://www.gutenberg.org/cache/epub/69898/pg69898.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 419875 | 65bf2469e7218f861df8a11d9b0d0f398a9788aec5f9c89f6a07a1b9833b510d |
| controls | italian/villani_69899 | Cronica di Matteo Villani, vol. 2 | https://www.gutenberg.org/cache/epub/69899/pg69899.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 390638 | 12e2d4d00ebab588e6e321308b27e36099e796c21e795d6709457a85f3ba945f |
| controls | italian/villani_69900 | Cronica di Matteo Villani, vol. 3 | https://www.gutenberg.org/cache/epub/69900/pg69900.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 449997 | c11f135655de0e74b868e90be5813d2e11b11c86db7f937bf7e2c5a0de15a313 |
| controls | italian/villani_69901 | Cronica di Matteo Villani, vol. 4 | https://www.gutenberg.org/cache/epub/69901/pg69901.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 459774 | d538523b98e42650bacb87f75aa43d0f093001b9e11ef6bd8620d048f1d69414 |
| controls | italian/villani_69902 | Cronica di Matteo Villani, vol. 5 | https://www.gutenberg.org/cache/epub/69902/pg69902.txt | Public domain in the USA (as stated on the Project Gutenberg eBook page; use under the Project Gutenberg License) | 406438 | 90d90059b488899362bc1d63c1e963d30c7bf06dbd03f7f7c3c5da5d02186b4f |

## german

All three parts are from the Reference Corpus of Middle High German, whose texts are dated 1050 to 1350. Groups: texts M3xx for the model, M5xx for the calibration, M4xx for the controls. They are disjoint by manuscript. Five texts of the calibration group were left out ("skip" in the config), because the model group holds the same work or kind of work: Mitteldeutsche Predigten, two Benediktinerregel, the Klosterneuburger Evangelienwerk and the Nürnberger Stadtbuch. Passages of the model group that also stand in a calibration or control text were then cut from the model (26,428 of 701,173 words, "skip" in the config); most of them are charters, above all Gottfried Hagen: Kölner Urkunden, which was almost whole in both groups. ids.json lists the texts of each role by their corpus number. The controls can still share short quotations with the model. The control group holds 189,796 words, so 20 controls in full length are 160,000 words and many draws overlap.

| Role | Work | Folded words |
|---|---|---|
| model | ReM v2.0, texts M3xx | 674,994 |
| calibration | ReM v2.0, texts M5xx | 464,364 |
| controls | ReM v2.0, texts M4xx | 189,796 |

| Role | Folder | Title | URL | Licence as stated | Bytes of clean.txt | SHA-256 of clean.txt |
|---|---|---|---|---|---|---|
| model | german/rem_model_M3xx | Reference Corpus of Middle High German v2.0, M3xx series (texts in texts.json) | https://zenodo.org/records/12825872/files/ReM-v2.0_tei.zip | CC BY-SA 4.0 (TEI header licence element and README of the archive; Zenodo record) | 4213469 | 366e8b61bd117cb149c488c3b3279c37591c122346cf2a24fc196cea44e96743 |
| calibration | german/rem_calibration_M5xx | Reference Corpus of Middle High German v2.0, M5xx series (many charters/Urkunden) (texts in texts.json) | https://zenodo.org/records/12825872/files/ReM-v2.0_tei.zip | CC BY-SA 4.0 (TEI header licence element and README of the archive; Zenodo record) | 3109622 | 7de5c074c7d241ec969be768cf65b268f10f44ce8a4f22400d4f66b263d224ab |
| controls | german/rem_controls_M4xx | Reference Corpus of Middle High German v2.0, M4xx series (texts in texts.json) | https://zenodo.org/records/12825872/files/ReM-v2.0_tei.zip | CC BY-SA 4.0 (TEI header licence element and README of the archive; Zenodo record) | 1120655 | a4ceb5e38d93995be006462433ed31d18be8d6099f1defe1d41bf0fdc62b2932 |

## latin_abbr

Latin with its abbreviations as written, from the CoMMA corpus. The text is the output of automatic reading of manuscripts (mean letter error about 9.7% by the corpus paper), not a transcription by hand. The three groups are disjoint **by manuscript only**: two manuscripts can hold the same work. Passages of the model group that also stand in a calibration or control manuscript were cut from the model (35,540 of 1,513,259 words, "skip" in the config). ids.json lists the manuscripts of each role by their Biblissima number. Words cut at a line end stay cut. **Near plain Latin:** on 40 stretches of 4,000 letters of the control text, this language ranks first on 31 and plain Latin on 9, when both models get the same source words (`python -m arena.lang.check`). Plain Latin keeps only 2,233 of the letters on average there, because a word with an abbreviation sign is dropped. This says nothing about how many controls a solver reads. Folding: 23 letters and 10 signs, else as for Latin; ß is not folded, and a word that has one is dropped.

| Written sign | Alphabet sign |
|---|---|
| tilde or bar above (any contraction) | ɴ, after its letter |
| hook or vertical tilde above (er, re) | ɚ, after its letter |
| ur sign above | ʀ, after its letter |
| ⁊ (et) | ɛ |
| ꝰ (us) | ʊ |
| ꝑ (per), ꝓ (pro), ꝯ (con), ꝙ (quod), ꝵ (rum) | the same sign |
| small letter above another (a, e, i, o, u, c, d, m, r, t, x, l, n, s) | that letter, after its base |
| ꝗ, ł, ħ, đ, ð, ẜ, ꝭ, ꝟ, ꝥ | q, l, h, d, d, s, s, u, t |
| v, j, w, æ, œ | u, i, uu, e, e |
| any other mark | dropped |

The signs are small letters of Unicode, because a key can only give small letters.

| Role | Work | Folded words |
|---|---|---|
| model | CoMMA manuscripts, group model | 1,480,220 |
| calibration | CoMMA manuscripts, group calibration | 823,038 |
| controls | CoMMA manuscripts, group controls | 852,865 |

| Role | Folder | Title | URL | Licence as stated | Bytes of clean.txt | SHA-256 of clean.txt |
|---|---|---|---|---|---|---|
| model | latin_graphemic/comma_model | CoMMA Latin manuscripts, group model (see manuscripts.json) | https://huggingface.co/datasets/comma-project/comma-jsonl/resolve/main/parts_0000.jsonl (bytes 0-149999999; the raw range is in latin_graphemic/comma_p0/raw_range.jsonl) | CC BY 4.0 (dataset card licence field) | 9488666 | 353f722ad9d011bca8de8ad3f56aa32e0777bcf3c95670ab7ab085c1ecedd943 |
| calibration | latin_graphemic/comma_calibration | CoMMA Latin manuscripts, group calibration (see manuscripts.json) | https://huggingface.co/datasets/comma-project/comma-jsonl/resolve/main/parts_0000.jsonl (bytes 0-149999999; the raw range is in latin_graphemic/comma_p0/raw_range.jsonl) | CC BY 4.0 (dataset card licence field) | 5032931 | 4827af7e26d70d4fb052172521d5d4e5fce9c11f73599ab5da72f6948a243dc0 |
| controls | latin_graphemic/comma_controls | CoMMA Latin manuscripts, group controls (see manuscripts.json) | https://huggingface.co/datasets/comma-project/comma-jsonl/resolve/main/parts_0000.jsonl (bytes 0-149999999; the raw range is in latin_graphemic/comma_p0/raw_range.jsonl) | CC BY 4.0 (dataset card licence field) | 5605801 | 21d9c7358d8ed78a872d3af2603c479fd49baa18c3516aefc432054333fbc632 |

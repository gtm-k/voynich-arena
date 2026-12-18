# Arabic

**Only config.json and clean.py are in git.** The texts come from OpenITI under CC BY-NC-SA 4.0 (licence statement: https://zenodo.org/records/3082463). The model, the word list, T and the control texts made from them stay on the computer that built them, and so do the inputs and keys of the Arabic cells in results/c. A clean clone has no Arabic until it is rebuilt.

To rebuild: save each file below as data/corpora/raw/arabic/FOLDER/raw.txt (the URL is https://raw.githubusercontent.com/OpenITI/ and then the path), then run

    python data/corpora/arabic/clean.py data/corpora/raw/arabic/*
    python -m arena.lang.build arabic

Both lines work in Bash and in PowerShell; clean.py looks up the folders behind the * itself.

The build refuses a file whose SHA-256 is not the one in config.json.

Alphabet: the 28 consonant letters. Vowel signs and the hamza go away, so alif, waw and ya carry no hamza; ta marbuta becomes ha, and alif maqsura becomes ya.

| Role | Folder | Work | Folded words | Path | SHA-256 of raw.txt | Bytes of clean.txt | SHA-256 of clean.txt |
|---|---|---|---|---|---|---|---|
| model | ibn_sina_qanun | Ibn Sina, al-Qanun fi al-tibb | 703,666 | 0450AH/master/data/0428IbnSina/0428IbnSina.QanunFiTibb/0428IbnSina.QanunFiTibb.Shamela0010706-ara1.completed | a843a44f24b786911edb6b4993fdec4b8fb6d68403ea84f047d69a7e2f1df15b | 7022714 | cd54b898cfcbb4084157264029d899c469755ebd865e42c6cd48743a00bf014d |
| model | ibn_battuta_rihla | Ibn Battuta, Rihla | 189,437 | 0800AH/master/data/0779IbnBattuta/0779IbnBattuta.Rihla/0779IbnBattuta.Rihla.Shamela0011769-ara1.completed | 288bde2f7066f50cdf6d7bd111a5da93129de1f0e8a5db511407fe907596608e | 1941090 | 816f936875a04bbe83579bd6471eed578627216b266d6452764d9c0ed92b08d7 |
| calibration | ibn_baytar_jami | Ibn al-Baytar, al-Jami li-mufradat al-adwiya | 363,618 | 0650AH/master/data/0646IbnBaytarAndalusi/0646IbnBaytarAndalusi.JamicLiMufradat/0646IbnBaytarAndalusi.JamicLiMufradat.JK009278-ara1 | 7cd5618a5ee2c8a195fa552a46d46da333803671fe21227585981323ef371862 | 3612975 | 3287a27d9bd0f1849b936cc9a77b8a1bb8bff25ed89814e75149bcaa03868b47 |
| calibration | qazwini_athar | Zakariya al-Qazwini, Athar al-bilad | 146,022 | 0700AH/master/data/0682ZakariyaQazwini/0682ZakariyaQazwini.AtharBilad/0682ZakariyaQazwini.AtharBilad.Shamela0009631-ara1.completed | 2c63a3533afdcc2b7facbdb42c32406185232c9d16698cafa92d7664975f8584 | 1434530 | 94508c248013fae9c568dbc544ac72b3e92603556ebc0243ac03f022d20ef434 |
| controls | ibn_khaldun_tarikh_JK000420 | Ibn Khaldun, Muqaddima | 187,555 | 0825AH/master/data/0808IbnKhaldun/0808IbnKhaldun.Tarikh/0808IbnKhaldun.Tarikh.JK000420-ara2 | 30e5311f3510bc9d59d37cc3bfea16c5ded93af49bf48702dddbbf45d055b518 | 1861679 | 4ac240c507778a5ea0b1fa508a9486383f5b498d9f4de71f8a5eedfd9e6e25a1 |

Four fifths of the model is one medical work, so the 100-word list holds medical words ("the stomach", "dirhams"). The control work is on history and society. Calibration has a herbal, which quotes the medical work: 13.6% of its blocks of 2,000 letters share a passage with the model (controls: 0.5%). Measured with `measure` of arena/lang/overlap.py for Hebrew and Arabic only; values in results/c/overlap.json. The Muqaddima stands in OpenITI under the name of the larger work, Tarikh; the record in the file names the Muqaddima.

# Negative families beside the manuscript

A snapshot, made with the code of commit fb78c00. Later changes of the code do not show here.

Solving parts only. Negatives: mean of 10 texts (seeds 1 to 10), standard deviation in brackets.
The table describes the texts. It gates nothing and draws no conclusion.

## Layout A

| Measure | manuscript | markov | copying | scrambled |
|---|---|---|---|---|
| Second-order entropy (bits) | 2.3997 | 2.3898 (0.0069) | 2.6627 (0.0304) | 3.6103 (0.0109) |
| Word length, mean (glyphs) | 4.5133 | 4.4950 (0.0214) | 4.5770 (0.0426) | 4.5133 (0.0000) |
| Word length, standard deviation | 1.7054 | 1.8307 (0.0247) | 1.7077 (0.0823) | 1.7054 (0.0000) |
| Edge link (bits) | 0.0919 | 0.1283 (0.0080) | -0.0010 (0.0062) | 0.0096 (0.0049) |
| Share of word types used once | 0.7455 | 0.6919 (0.0068) | 0.5824 (0.0099) | 0.7426 (0.0012) |
| Share of adjacent repeats | 0.0105 | 0.0050 (0.0011) | 0.0047 (0.0011) | 0.0106 (0.0001) |

## Layout B

| Measure | manuscript | markov | copying | scrambled |
|---|---|---|---|---|
| Second-order entropy (bits) | 1.9952 | 1.9896 (0.0156) | 2.3896 (0.0318) | 3.4763 (0.0138) |
| Word length, mean (glyphs) | 4.8424 | 4.8487 (0.0225) | 4.9089 (0.1105) | 4.8424 (0.0000) |
| Word length, standard deviation | 1.6160 | 1.7561 (0.0402) | 1.6336 (0.0970) | 1.6160 (0.0000) |
| Edge link (bits) | 0.2150 | 0.2598 (0.0131) | 0.0005 (0.0030) | 0.0217 (0.0096) |
| Share of word types used once | 0.7102 | 0.6456 (0.0098) | 0.5058 (0.0153) | 0.7088 (0.0014) |
| Share of adjacent repeats | 0.0113 | 0.0050 (0.0009) | 0.0087 (0.0021) | 0.0113 (0.0000) |

## Where the families differ from the manuscript

Each pair is the mean of the family, then the value of the manuscript.

- **copying**: edge link (A -0.001 for 0.092, B 0.001 for 0.215); share of word types used once (A 0.582 for 0.746, B 0.506 for 0.710); second-order entropy (A 2.663 for 2.400, B 2.390 for 1.995).
- **scrambled**: second-order entropy (A 3.610 for 2.400, B 3.476 for 1.995); edge link (A 0.010 for 0.092, B 0.022 for 0.215).
- **markov**: edge link (A 0.128 for 0.092, B 0.260 for 0.215); word length, standard deviation (A 1.831 for 1.705, B 1.756 for 1.616); share of word types used once (A 0.692 for 0.746, B 0.646 for 0.710); share of adjacent repeats (A 0.005 for 0.011, B 0.005 for 0.011).

## Limits

- **Copies without a change.** Of the copies that were to get one change, 4.7% in A, 5.9% in B found none in 30 tries and stay exact copies.
- **Nomenclator twin.** Mixed letters make few words of the list, nearly all of one to three letters, so the twin holds far fewer code words than a control (table below). It hardly tests the code layer of a solver.
- **Draws of controls overlap.** The 20 controls of a cell start at random places of one control text. The last column is the share of a control's plaintext that another control of the cell is expected to have too (families that use the whole run of words; verbose_free uses less).

| Language | Code words in a control | Code words in a twin | Words of control text | Words in a control | Expected share in another control |
|---|---|---|---|---|---|
| german | 46.5% | 1.9% | 189,796 | 7,960 | 57% |
| italian | 45.6% | 9.7% | 357,461 | 7,960 | 35% |
| latin | 31.4% | 1.8% | 468,018 | 7,960 | 28% |
| latin_abbr | 23.5% | 11.5% | 852,865 | 7,960 | 16% |

## How it is measured

- **Second-order entropy (bits)**: Bits for a glyph when the glyph before it is known. The space is a glyph; pairs do not cross a line end.
- **Word length, mean (glyphs)**: over all written words.
- **Word length, standard deviation**: over all written words.
- **Edge link (bits)**: Mutual information, in bits, between the last glyph of a word and the first glyph of the next word of the line, minus its mean over 100 shuffles of the word order inside the lines.
- **Share of word types used once**: Share of the word types that occur once.
- **Share of adjacent repeats**: Share of neighbouring words of a line that are equal.

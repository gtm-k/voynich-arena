# Source of naibbe_tables.csv and reference/naibbe_v2.py.txt

| | |
|---|---|
| Repository | https://github.com/greshko/naibbe-cipher |
| File | references/naibbe_tables.csv |
| Commit | 5145f526b52741a6dca14201147f687e62c7162e |
| SHA-256 of the file at that commit | 4e7cfd54b7ec66515d39a51e11ec97e8e19b643b0b189124eebc3982e707dcec |
| SHA-256 of the file here | 55824c4275360b098707e24747a7d9086fa772c9a0bbcf45625e1b9bf4f04fd7 |
| Compared | 2026-12-17: downloaded from that commit; the same but for the line ends, CR LF there and LF here |
| Licence | LICENSE-naibbe.txt, from the head of naibbe_v2.py: free use, keep the notice, and cite the paper |

**Duty to cite.** Every publication that uses the file, or a large part of it, must cite: Greshko, Michael A. (2025).
The Naibbe cipher: a substitution cipher that encrypts Latin and Italian as Voynich Manuscript-like ciphertext.
Cryptologia. https://doi.org/10.1080/01611194.2025.2566408

**The program.** reference/naibbe_v2.py.txt is naibbe_v2.py of the same commit, byte for byte (SHA-256
8a28fc7677a9a117ad79e8060b42059eb17069bea58d82ccf7ef1f0747ea06b7). It is a reference to read. Its name ends in .txt so
that nothing imports it, and it was never run. cipher.py is written new from its method. The output of cipher.py was not
compared with the output of that program.

**Two notices.** The head of naibbe_v2.py has its own notice, for software and datasets, with the duty to cite
(LICENSE-naibbe.txt). The repository has a plain MIT notice (reference/LICENSE-repository.txt, byte for byte, SHA-256
e8fb5c1110aaa38618eab2013d1e7c5cae343efd21ea9859478df4930f7746bc). Keep both.

**Letters.** The file also holds the published letter of each string. Only published.py uses them. The solver for random
tables never loads that module (a test checks it).

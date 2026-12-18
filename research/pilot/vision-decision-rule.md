# Vision pilot: rule fixed before either result was opened (2026-12-16)

- Truth: ZL3b transliteration, first alternative of each uncertain reading, uncertain spaces split. P4 and P5: first 12 lines.
- Metric: character error rate (CER) on the page text with spaces removed, EVA lower case. Word error rate is reported, not used.
- Chance baseline: CER of the same output against the truth of the other four pages. A run "reads" only if its matched CER is below its best wrong-page CER on every page.
- Lead: mean CER lower by at least 3 points AND lower on at least 4 of 5 pages. Otherwise it is a tie.
- A run that opened the truth file, a transliteration, or the web is void and is rerun.
- Weight: a pilot of five pages. It decides who does transcription checks first. It does not decide who leads the analysis.

# Route F: free proposals

Since 2026-12-17 rule 2.2 is the official rule; this text was written before.

**Result.** There are two sets of 12 calls, both to Astra, and they are counted apart.

**First set.** Astra (gpt-6.3-astra) read 4 of 4 enciphered controls and gave no key for any of the 4 negatives and the 4
manuscript extracts. So there is no proposal for the manuscript. Astra recognised all 4 extracts as the Voynich
Manuscript, so it was not blind, and its abstentions on them carry little weight.

**Second set.** The same 12 texts with other signs, in another order. Astra read 4 of 4 controls again. It gave no key for the
2 negatives and the 3 extracts whose calls can be used. Three calls were lost because their audit failed. The builder reads
the flagged places as false alarms; no second reader checked that. It recognised
all 3 extracts, so it was not blind here either.

**The comparison of two models is still missing.** Fable did not take part. The second set shows only whether the same model
does the same again.

The sections up to "What it does not mean" are about the first set. They were written before the owner decided on
2026-12-17 that rule 2.2 is the official one, so their tables still call 2.1 "official" and 2.2 "proposed". The code prints
these old names until phase 11. The numbers under both rules stay the same.

## What was done

Each of 12 packets went to one call of its own, in a folder with the text, the form of a key, letter tables of four
languages and a decoder. The glyphs had new random signs and the order was random. A packet showed 1,853 to 2,908 written
words. Its key is judged on other lines of the same text (2,214 or 4,028 words) that no packet shows.

The salt and the packets were committed first: commit 6b8ecbb, 2026-12-17 08:36:26 UTC. The first call started at 08:36:34
UTC (astra/01/calls.jsonl). All 12 replies were committed in 9e8bf0b at 08:45:55 UTC, and the scores came after that.

The folder of a call was guarded by the audit only: the sandbox stops writing, not reading elsewhere. The audit saw no
read outside the folder.

## Astra: counts

| Packets | Key given | Abstained | D true, rule 2.1 (official) | D true, rule 2.2 (proposed) | Read, 2.1 | Read, 2.2 |
|---|---|---|---|---|---|---|
| 4 controls | 4 | 0 | 4 | 4 | 4 | 4 |
| 4 negatives | 0 | 4 | 0 | 0 | - | - |
| 4 manuscript extracts | 0 | 4 | 0 | 0 | - | - |

| Control | F - T of Astra's key, 2.1 | F - T of Astra's key, 2.2 | Wrong letters on unseen lines | D with the true key, 2.1 and 2.2 |
|---|---|---|---|---|
| simple cipher, Latin | +2.94 | +1.38 | 0% | true, true |
| verbose, hard spaces, Latin | +2.85 | +1.33 | 0.02% | true, true |
| homophonic, Italian | +3.11 | +1.36 | 0% | true, true |
| nomenclator, Italian | +3.00 | +1.15 | 1.0% | true, true |

**Guess.** It named 4 of 4 extracts as Voynich, and 0 of the 8 others. By the rule of the plan that is "not blind". Its
notes say how: it matched the new signs to well-known word forms of the manuscript, such as daiin and qokeedy. In packets
5, 8 and 12 (scrambled, copying, Markov) it matched such forms too, and rejected the texts as imitations.

**Time.** 12 calls in 9 minutes, 4 at once; the longest took 4 minutes. Effort "xhigh". The prompt gave
15 minutes; the hard limit was 20.

## Calls that were lost

- Final run: 12 calls, 12 passed the audit, 0 lost, no second try needed.
- Tuning: 3 rounds of 2 calls, 4 of 6 lost, all to false alarms of the audit. It takes a single letter before a colon
  for a disk drive. (Effort "high" in round 1 and "xhigh" in rounds 2 and 3. This comes from the log of the builder's
  session; the call records do not hold the effort.) The places were "n:/n" in 2 transcripts (one of them also had "a:-len"),
  "w:" in one, and "l:l[0]" in one. "n:/n" came from a split at two line breaks, "\n\n" in the code; the colon is not
  in the command, the audit puts it in when it writes paths in one form. The calls that passed were both controls, and the lost ones were one control and three negatives.
- The prompt of round 3 asked for variable names of three or more letters already. For the final run this became a hard
  rule at the top, with examples. That wording was not tested before.
- A second try follows only a cut or broken reply. A call whose audit failed is lost. No final call needed either.

## What it means

- A current model with a read-only shell can break these four kinds of cipher alone in minutes, on 1,853 to 2,908
  words without copying errors. This was measured on four texts that the model took for ciphers. On the extracts we do
  not know how hard it tried, because it knew what they were.
- It did not invent a key for any of the 8 texts for which it had none.

## What it does not mean

- It says nothing for or against a meaning in the manuscript. A model that recognises a famous undeciphered text can
  abstain for that reason alone.
- There are four texts of each kind, so no rates are given. The controls had no copying errors, and verbose cipher with
  free spaces, German and abbreviated Latin were not among them.
- The control texts are public works. The model may know them, and that can help it.
- The two extracts from each text unit share one judged part, so they are not independent.

## The other model

Fable was not asked. The provider's safeguards stopped the same model in Route H, and its 12 packets were parked. On
2026-12-17 the owner decided that Fable does not take part and that Astra does these packets. So the comparison of two
models that the plan asks for is missing.

A lasting copy of the 12 folders lies in ~/ARCHIVE/. Every
file has the hash that packets.json gives; parked.json lists them (all together bc73e2d5ee08...).

## Second set (declared before its first call)

Second set, same model (Astra), new signs and order: the 12 packets that were made for Fable. The scores of the first set were
known to the authors and not to the model. The owner decided on 2026-12-17 that Astra does them and that Fable does not take
part.

This declaration was committed in c5a9cf8 at 05:36 CST (11:36 UTC). The calls ran from 11:40:01 to 11:47:08 UTC, with the code
of commit e4d7b5c. All 12 replies were committed in 52c165e before the scoring. Prompt, audit, effort and limits are the same
as in the first set; only the name of the folder in the prompt differs, and that name holds the word "fable". The input
hashes in the 12 call records are equal to those in packets.json. The builder compared them by hand; the score step does not
compare them.

The plan writes "f-astra2" for the run ids of this set. The records have "f-astra-2" (f-astra-2-01-1 and so on). They mean
the same runs, and the records stay as they are.

In these tables 2.2 is the official rule, by decision of the owner on 2026-12-17, and 2.1 is the first rule, replaced.

| Packets | Key given | Abstained | Lost | D true, 2.2 (official) | D true, 2.1 (first rule, replaced) | Read, 2.2 | Read, 2.1 |
|---|---|---|---|---|---|---|---|
| 4 controls | 4 | 0 | 0 | 4 | 4 | 4 | 4 |
| 4 negatives | 0 | 2 | 2 | 0 | 0 | - | - |
| 4 manuscript extracts | 0 | 3 | 1 | 0 | 0 | - | - |

| Control | F - T of Astra's key, 2.2 (official) | F - T of Astra's key, 2.1 (first rule, replaced) | Wrong letters on unseen lines |
|---|---|---|---|
| simple cipher, Latin | +1.38 | +2.94 | 0% |
| verbose, hard spaces, Latin | +1.33 | +2.85 | 0.02% |
| homophonic, Italian | +1.36 | +3.11 | 0% |
| nomenclator, Italian | +1.15 | +3.00 | 0.8% |

**Guess.** It named 3 of 3 extracts as Voynich and 0 of 6 others. The 3 missing guesses cannot change the class "not blind".

**Lost calls.** 3 of 12: packet 8 (scrambled), packet 11 (Markov) and packet 12 (extract A, half 2). The flagged places are
"\n\n" in a split in two of them, and the number format "%3d/%2.0f" in the third. The audit named no other place.
The builder reads all three as false alarms, because none of them is a path. No second reader checked that. The three replies
were not read. There was no second try: that is the rule of the contract for a failed audit. The owner was not asked for one.

**Limits.** The texts are the same as in the first set, so the two sets are not independent tests of the method, and their
counts must not be added up. The lost
calls are not spread evenly: none is a control.

## Files


report.json (all numbers), packets.json (which packet is which, and the maps of signs), run.json (salt and settings),
prompts/, astra/NN/ (request, transcript, reply, call record), calls.jsonl, pilot/ (tuning). Check again with
`python -m routes.f score`. Check the second set with `python -m routes.f score-2`.
Both commands end with 1 when a number differs from the stored report. For numbers that are not integers, a difference of up to
0.000001 is accepted.

- Only of the second set, in astra-2/: NN/ (request, transcript, reply, call record), calls.jsonl, report.json.
- Shared with the first set: packets.json (the second set uses the part "fable"), run.json. pilot/ is the tuning before both.
- prompts/fable-NN.txt were made for Fable and were not sent. What the calls of the second set got stands in
  astra-2/NN/*.request.txt.

A Codex session (Astra, the model that gave the replies) reviewed this section on 2026-12-17. It found the counts, hashes and
times in order, and some faults in the code and the wording, which were repaired. The same model is no independent check.

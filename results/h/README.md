# Route H: open attempts

**Result.** No key was handed in. Astra worked from 02:15 to 03:33 and handed in the statement
"no key" with a procedure, a solver and a log. (Model gpt-6.3-astra, effort "ultra" and both times come from its session
file: 08:15:24 to 09:33:35 UTC.) Fable's attempt was stopped by the provider's safeguards, which is
not a result. So there is nothing to score, no candidate and no lead.

**What Astra says of its solver** (its own numbers, from its log; we did not check them). On texts that it made itself:

| Rule | Controls read | Negatives wrongly accepted |
|---|---|---|
| 2.1 (official) | 11 of 12 | 8 of 8 |
| 2.2 (proposed) | 12 of 12 | 0 of 8 |

It says that no fit of its default automatic solver to the manuscript texts reached the threshold of rule 2.2, also on the
lines that it was fitted to. In a separate test with two letters for each word (H5 in its log), two fits came just above the
threshold on the lines that they were fitted to. On lines that it had held back from them they fell far below, like its
Markov texts, and it dropped both. All this used solving lines only. It is one session of 78 minutes, and it says nothing for
or against a meaning in the manuscript.

**A finding to test.** Astra reports that after a plant drawing interrupts a line, the next word often starts with y and then
k, t, p or f. It marked the places itself with the text in view. An independent test using drawing marks in the
transliterations is still needed.

## How it was run

All times are local time of the computer, CST (UTC-6), on 2026-12-17, if nothing else is said.

The two folders were made at 02:13 with commit 0012b12 and a one-line wrap in routes/h/check.py that was not committed yet.
kit.json lists the files and their hashes. Both attempts were started at about 02:15 (the coordinator's note says 02:16).

**Which file list ran.** Both folders hold the first version of sitecustomize.py. For a program start it wrote the name of
the executable only, without arguments, and it dropped repeats. For a rename it wrote the first path only, and it did not
follow links. The version in routes/h/kit/ was repaired afterwards. The running folders were not changed. So for these two
attempts the list of opened files is weaker evidence, and the audit of the transcript carries more weight. The field
"sitecustomize_sha256" in kit.json is the hash of that first version on purpose: close.py compares the folder with it.

**Ruling on a failed audit, made by the coordinator before any key was seen.** An open attempt has no second try, and the
audit gives false alarms. So:
- Every flagged place is listed in flagged-MODEL.json. The builder reads each one and writes whether it is a real read
  outside the folder, and why. Codex gets the places with their context and these answers, read-only, and answers as the
  second reader. Where the two differ, the place counts as a real read. Nothing is scored, and no key is opened, before
  every place has both answers.
- One real read outside the folder: the keys are not scored.
- False alarms only: the keys are scored, and the result carries "audit failed". Such a result can never become a candidate
  or a lead without a new clean run.
- A missing list of opened files, another lister, or Python with -S or -I (in the transcript or in the lists): the keys
  are not scored. The first lister wrote no arguments, so for these two attempts only the transcript can show -S or -I.
- No reader can clear a transcript that is cut, that cannot be read, or that has no request. Nothing is frozen before the
  whole transcript is there.

**Session file of Astra.** It holds pictures and marks of the account, so it is not in the project. routes/h/session.py
turns it into the short form that the audit reads (astra/transcript-1.jsonl). The whole file lies in
~/ARCHIVE; astra/frozen.json has its hash.

**Fable.** Status: stopped by the provider's safeguards, not a result. The API stopped the session at about 02:33 (detail
"cryptanalysis"). It was not started again, not reworded and not given to another model; the owner decides. The folder was
hashed as it stood (fable/frozen.json). What it held was not opened by the builder of this phase, and nothing of it is
scored. The two critiques that the plan asks for cannot be made with one attempt, and the comparison of the two models is
missing.

A lasting copy lies in ~/ARCHIVE/: submission, logs, its own
programs, the tools, the texts, and the first sitecustomize.py. The environment, the corpora and the photos are left out.
parked.json lists the 37 files (all together 65ba8f62707d...). 26 of them have a hash from the freeze, and all 26 are equal. The
first sitecustomize.py has the hash in kit.json. The other 10 are lists of opened files, which have no hash from the freeze.

**Kit after the start.** The check of the kit now reads a key as the public scorer does: every decimal counts, and a field
that stands twice is an error. The two folders have the first version of the check. A key that passed there and fails the
strict reading is not valid, and the result says so.

**Audit of Astra: failed, by two false alarms.** Both readers, the builder and Codex, found no real read outside the folder
(flagged-astra.json):
- "/sl./s" is a search pattern, "\sL.\s", in a command that searches texts/B.tsv.
- "\\.\nul" is the null device of Windows. It holds no data.

So the mark "audit failed" stays. It has no effect here, because there is no key. 19 program starts (cmd.exe) stand in the
first form of the file list, without arguments, and are not judged. The sandbox of the session also allowed writing to a
folder of the user's agent hub; the audit saw no access to it.

**Places.** astra/ holds what was handed in, the log, the file lists, the request and the short transcript, with hashes in
astra/frozen.json. A copy of Astra's folder with its programs and work files lies in
~/ARCHIVE/ (parked-astra.json has the hashes). It holds cut-outs of
the photos, so it is not in the project. The transcript of the second reader lies beside it
(ARCHIVE, 74667e53b179...). scores.json is the score step, run for the record: 0 keys from each model.

On 2026-12-18 the owner chose to replace private paths. The [record](../redaction.json) lists the original and released
hashes. The parked folders keep their original hashes.

**Files.**

| File | What it holds |
|---|---|
| README.md | this page |
| kit.json | the files that both attempts got, with hashes, and their folders |
| scores.json | the score step: no key from either model |
| flagged-astra.json | the places that the audit flagged, with the answers of both readers |
| parked.json, parked-astra.json | hashes of the copies outside the project |
| astra/submission/ | what Astra handed in: none.md, procedure.md, solver.py |
| astra/logs/log.md | the log of Astra: each idea, its test and its result |
| astra/logs/files-opened/ | 90 lists of the files that its programs opened |
| astra/request-1.txt, astra/transcript-1.jsonl | the request, and the short transcript of the session |
| astra/frozen.json | hashes of all that Astra handed in |
| fable/frozen.json | hashes of Fable's folder as it stood when the session was stopped |

## Open, for phase 10

- routes/h/keep.py: two names that differ only in capital letters are one file on Windows. The check does not see that.
- The record of the hand-in calls keys 1 to 6 "complete", and a folder with the name key-1.json counts as a key.
- routes/f/run.py: after an interrupted packet is renamed, its first calls are not in the counts of the calls.
- This session took 78 minutes. The plan has a general cap of 45 for a call of Astra. The request allowed 80, as phase 5b
  expects long sessions. The exception belongs in the record of phase 10.
- freeze() in routes/h/close.py is long. A conversion reads the whole session file into memory.
- The audit takes a letter before a colon, a search pattern and the null device for places outside the folder.
- The owner decides on Fable: the attempt here, the two critiques, and the 12 packets of Route F.

Opinion of the model that did not write this page: not yet checked.

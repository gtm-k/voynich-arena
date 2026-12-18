# Route H: a second attempt of Astra

**Result.** No key was handed in, so there is nothing to score and no score was run. The audit that was declared before the
start gave no verdict, so this attempt has no passed audit.

| Rule | Keys | D on A and B | Candidates | Leads |
|---|---|---|---|---|
| 2.2 (official, by decision of the owner) | 0 | none, no key | 0 | 0 |
| 2.1 (first rule, replaced; the code prints it as "official" until phase 11) | 0 | none, no key | 0 | 0 |

A cell status such as "not detected" or "solver blind" needs the controls and negatives of a full cell. This attempt has
none, so it gets no status. It is one session of 77 minutes, and it says nothing for or against a meaning in the manuscript.

## The audit

**Outcome: no verdict. This is not a pass.** The declared check (routes/h as in commit b7d3e34) could not trace 58 of the 237
scripts of the session, so the command stopped and froze nothing (closing.json). The reason is the form of the scripts: 54 of
them call or print stored helpers, and 4 only ask for the time. The check knows neither form. It names no other fault.

**In the other rows.** We ran arena/audit.py on the 226 calls that the session file lists, after the fact. It flagged 69
places there, and 3 in the lists of opened files. The builder read all 72 and found no read of a file outside the folder: they
are division signs, letters before a colon, HTML tags, pieces of text in programs, a search pattern, and 'HOME'. In the
lists they are the null device, the command "ver" and Python's own search in its program folder. 'HOME' looks like a read of
the user's folder. It comes from the text '~' that a program puts before three letters; the audit takes '~' for that folder.
No second reader checked this. So no forbidden act was found among the other rows, and that too is not a pass.

**The 58 scripts, read by the builder after the fact** (reading-after-the-fact.json; a reading by an agent, not an audit):
29 look at a running program, 12 of them also ask for the time; 4 only ask for the time; 1 prints the stored helpers and the
time; 24 write a program file and run it. For all 24 the whole program text stands in a command that the session file lists.

**Why 237 scripts and 226 calls.** They count different things. A script is a piece of code that Astra sent. A call is what
the session file lists as done: 174 commands, 43 looks at a picture and 9 changed files. One script can cause several calls,
or none, for example when it looks at a running program.

The next table was read by the builder after the fact. It has no passed audit, and the 58 untraced scripts are not covered.

| Point | What the session file and the folder show |
|---|---|
| Sessions | one, not resumed; no call of another agent was found |
| Model | gpt-6.3-astra, effort "ultra", in every turn record |
| Time | 05:49:27 to 07:06:05, about 77 minutes; declared cap 80, declared stop 07:14 |
| Network | switched off in the sandbox; no network call found |
| Files | no read outside the folder found, with the limits above |
| Keys | 0 of at most 5; the statement "no key" and a log are there, a procedure file is not |

The sandbox also allowed writing to a folder of the user's agent hub. No access to it was found.

**A wider check was made and taken back.** After the attempt was seen, the builder widened the check so that it accepted the
58 scripts (8c9d122), and froze the hand-in with it (06670b4). The wider check could be passed by a forbidden act. It
was reverted (f741da7), and the closing was made again with the declared check. The log, the statement, the request and the
file lists are the same bytes in both, except for one empty file that came between the two and was removed (next point).
The second closing has no transcript and no record of an audit; those of the first stand in 06670b4 only and do not count.

**One trace of the builder.** At 07:10, after the end, the builder started the Python of the folder once. That added one
empty file to the lists of opened files. It was removed before the second closing.

## What Astra says

The statement and the log of Astra are stored as evidence (astra/submission/none.md, astra/logs/log.md). They have no passed
audit, they are unchecked, and the project does not use them.

## Places

astra/ holds the statement, the log, the request and the file lists. The first copies used HOME for the user's folder.
On 2026-12-18 the release copies also replaced the session folder with TEMP and the local application folder with LOCAL.
closing.json keeps the hashes of the originals, the first copies and the changed release copies.
The originals lie in HOME/ARCHIVE/, with the whole session file beside it.
Earlier commits still hold full paths. Astra's own programs and its report are not in the project.

## Clarification of 2026-12-17, after the review

This is not part of the declaration below. The plan asks for the hashes in this page before the start. They were not in the
page; they can be worked out from the files of the same commit, b7d3e34. As committed there:
- kit.json: ae4dc36cb72c71c52574888265f4a9a20399abd72d12e4df9ca2e53a0678e9fc
- prompt-astra.md: 013d953c4d9f3744c95a7825c67cba6389ccfca84c4685f3615e6e33386d7a98
- the files of the folder all together ("tree_sha256" in kit.json): 4013128b98074ddb071c53da8809421760ead996bdb567abe60f8737905f9484

The prompt still had the old names of the rules: 2.1 "official" and 2.2 "proposed". The owner had made 2.2 the official one
before the start. The prompt told Astra to trust a method only under 2.2.

## Declaration, as committed before the start (b7d3e34)

**State.** Declared before its start, on 2026-12-17. The attempt that was planned for Fable is done by Astra; that is the
owner's decision, and Fable does not take part. So the comparison of two models is still missing.

It is an attempt apart from the first one (results/h), with a new session and a new folder. It gets no hint of the first
attempt: no log, no program and no number. The authors know the first attempt, the model does not.

All times are local time of the computer, CST (UTC-6).

### What is the same, and what is not

Same: the model and its effort (default settings of Codex: gpt-6.3-astra, "ultra"), the sandbox, the cap of 80 minutes with
a stop 85 minutes after the start, the texts, the photos, the four languages and the rules. 111 of the 113 files of the first
folder are the same.

This limits a comparison of the two attempts:
- The brief. One sentence is out: "Another model works on the same material apart from you; you will compare notes later."
  "You are the stronger of the two at pictures: look at the pages themselves" is now "Look at the pages themselves". Both were
  not true any more. The folder and the stop time (03:40, now 07:14) are new. Nothing else differs.
- README.md of the folder. "nobody will tell you one before both attempts have ended" is now "before your attempt has ended".
  "Another attempt runs at the same time: do not look for it." is now "Do not look for other work on these texts."
- The check of keys reads a key as the public scorer does (kit.py, with keyjson.py and arena/judge/attempt.py).
- The list of opened files is the repaired version, with arguments of program starts.

The rulings on a failed audit in results/h/README.md hold here too.

Opinion of the model that did not write this page: Codex has reviewed this page; it runs Astra, the same model that made the
attempt, and its final check is still open.

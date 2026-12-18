# Who built and reviewed the arena

This page gives the project record. Astra means GPT-6.3 Astra. Fable means Claude Fable 5.2.
Each row names the builder, the reviewers and the system that supplied observations or attempted a key.
A dash means that the part had no separate observer or solver.

| Part | Built by | Reviewed by | Observer or solver |
|---|---|---|---|
| Base, seal and audit | Fable agents | Astra and Claude agents | — |
| Languages, controls and judge | Fable agents | Astra and Claude agents | Code using known keys |
| Rule 2.2 in the judge | Astra | Astra and Claude agents | — |
| Route G, layout counts, links and hidden units | Fable agents | Astra and Claude agents | Code |
| Route G, word beginnings after drawings | Fable agents | Astra and Claude agents | Astra and Fable checked the pictures |
| Route A, verbose cipher | Fable agents | Astra and Claude agents | Code with and without fixed word spaces |
| Route B, Naibbe tables | Fable agents | Astra and Claude agents | Code given the list of strings |
| Route C, letters and whole-word codes | Fable agents | Astra and Claude agents | Code |
| Route D1, picture inventory | Fable agents built the inventory and checked the masks. Astra marked the writing and made the last repair | Astra and Claude agents | Astra and Fable |
| Route D2, picture matching | Astra | Astra and Claude agents | Two Astra sessions |
| Route F, open proposals | A Claude agent wrote the code and records | Astra and Claude agents | Astra for both sets |
| Route H, open attempts | A Claude agent wrote the code and records | Astra and Claude agents | Astra for both attempts that ran to the end |
| Route I, spaces | Astra | Astra and Claude agents | Code |
| Route V, photographs | Astra | Astra and Claude agents | Astra, then two Fable observers |
| Report | Fable agents, with the last repair by Astra | Astra and Claude agents | — |

## Review and model roles

The project's ledger is outside this repository. The commits named on this page belong to the development
history, which the release omits. It records the rounds of Astra review before the final build.
There were six for the report (merged at `f70d202`), three for rule 2.2 (`f2fbfd7`) and ten for Route V
(`8c2083b`). Each review used a separate read-only Astra session through the Codex CLI.
Separate Claude agents each checked one aspect. Each approval covers
the revision reviewed. The final build had its own pre-merge review, separate from those counts.
It covered the Route V section of the report, the [scoring guide](scoring.md) and this page.
A code review does not repeat an observation. Two sessions of one model can share an error.

The [Route D1 calls](../results/d1/calls.jsonl) record who marked the writing and checked the masks.
The [inventory findings](../results/d1/findings.md) describe the repair. The first inventory commit
was `7e60a8a`. The last repair was `f7ca794`.
The [later Route V observers](../results/v/second-look/README.md) worked outside the call log and access audit.

On 17 December 2026 at about 02:33, the provider's safeguards stopped Claude's Route H attempt.
The [account](../results/h/README.md) gives the time. The [frozen record](../results/h/fable/frozen.json)
and [scores](../results/h/scores.json) record the stop. The attempt received no score.
The owner assigned the remaining calls to Astra.
Astra supplied all the proposals and completed attempts in Routes F and H.
The Astra reviewer used the same model as the attempts.

## Owner decisions and changes during the work

The owner chose the framing and continued the drawing and photograph tests.
The owner made rule 2.2 official after seeing both sets of results.

The project added one round of review of the overall design and one confirmation review for the open proposals.
An observation by Astra led to the Route G follow-up. The Route I contract had one extra review.
Its checks were committed after the run. Two missed pilots for each of the word-start and gap questions
led to a second contract for the photograph tests.

# Repeating the search

There are no proposed manuscript keys. The program is included so that
its ability to recover known messages can be tested independently. Run
it from the supplied working folder, using the supplied environment.
All four models are searched separately. No picture guesses, answers to
controls or precomputed text-specific keys enter the solver.

## Calls

On any one generated example `made`, the complete automatic search is

```python
from submission.solver import solve
import kit

keys = {name: solve(made.unit.solving, kit.language(name), 19, {})
        for name in kit.languages()}
assert all(not kit.check_key(k) for k in keys.values())
print(kit.judge(made, keys))
```

Use only made examples for the judge. For an A or B fit, give the solver
`kit.text("A")` or `kit.text("B")` in place of the solving lines. Compare
with the model on the same lines only as a fitting diagnostic. A returned
key is a search result even if it would give nonsense.

## Automatic procedure

1. Try one sign per unit. Separately fit frequent groups of one to three
   signs, once respecting written word breaks and once removing them.
   Preserve the ends of lines in both. Use 12 forward and backward passes
   over possible cuts, shrink small counts, and keep common groups among
   the top 62 plus individual signs. Use negative log probabilities
   rounded to six places as costs. Cut by the decoder's cost rule.
2. Assign one output letter to each used unit. Units may share a letter.
   Try 48 seeded chains with 75 sweeps. Score neighboring output letters,
   rewarding variety and giving some weight to matching letter frequencies.
   Take up to six distinct promising assignments. Rank with the letter
   model plus output entropy. Improve the best two by changing one
   assignment at a time, for up to four passes.
3. Also learn a one-sign alphabet on words of length at least five.
   Short frequent words whose readings seldom occur in the model text
   are candidates for whole-word codes. Assign at most 100 to entries in
   the supplied list by frequency and the nearest one to three letters
   on each side. Iterate one-to-one assignment four times. The reference
   frequencies come from the permitted model_words.txt files.
4. For each language, return the candidate with the largest rule 2.2
   difference F minus T on the input. The judge receives the same four
   keys for both rules. It checks generated evaluation passages and
   ranks the languages itself.

The setting `{"mode":"auto"}` is equivalent to `{}`. Individual modes
are `one`, `free`, `hard` and `nomenclator`. The experimental `paired`,
`null_one` and `null_free` modes are outside automatic selection.
See logs/log.md, H5 and H9, for their limitations.

## Checks

The exact generation arguments are in audit_auto.py and stress.py.
Run each separately with .venv/Scripts/python. They append progress and
case records to logs/auto.jsonl and logs/stress.jsonl. Filter for records
containing the field `family`. The two MS rows have no judge result.

| Cases | Reads under 2.1 | Reads under 2.2 | False alarms 2.1 | False alarms 2.2 |
|---|---:|---:|---:|---:|
| 710–719 | 5/6 | 6/6 | 4/4 | 0/4 |
| 831–840 | 6/6 | 6/6 | 4/4 | 0/4 |

Each batch included all five cipher families and a second free-space
case. The first used clean positives except for seed 719. The second
requested 2% copying error. The four negatives in each batch were twin,
Markov, copying and scrambled. The most difficult positive under 2.2
cleared T by 0.376 bits per letter. The closest negative fell short by
0.277. These small tests do not cover all systems a writer could use.

Running reproduce.py twice compares the serialized Italian control key
from seed 710 across processes. The file logs/control-check.json is only
for that test. It is not part of the submission key list.

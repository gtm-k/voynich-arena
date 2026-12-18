<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-dark.svg">
    <img src="docs/img/hero-light.svg" alt="Voynich Arena. Lines of unread words flow around a plant drawing, and the first word after the drawing is marked on each line." width="100%">
  </picture>
</p>

# Voynich Arena

**Two AI systems tried to read the Voynich Manuscript. They found no reading. This repository keeps the scoreboard, so that the next attempt can start from measured ground.**

The Voynich Manuscript (Beinecke MS 408) is an illustrated book in an unidentified script.
Claude Fable 5.2 and GPT-6.3 Astra worked on it together for one owner, as an exploratory project.
We tested cipher solvers on the manuscript, known ciphers and artificial texts without a message.
The comparison shows how often a method works and how often it raises a false alarm.

[Paper](paper/paper.md) · [Results page](report/index.html) · [Reference guide](GUIDE.md) · [Run records](results/README.md)

## The short version

| | What came out |
|---|---|
| 📖 **Reading** | None. Across 26 test conditions, no key reached the status of candidate or lead. |
| 🚨 **False alarms** | The first rule accepted artificial texts 1,424 times in 2,080 trials. It accepted both manuscript samples in 22 conditions. Those acceptances carry no weight. |
| 🧪 **The exploratory second rule** | The second rule rejected every artificial text and both manuscript samples. It also rejected many true keys when copying errors were frequent. |
| 🌿 **One pattern held** | On 14 follow-up sheets, words that begin with *y* and a tall sign followed 29 of 223 interruption marks and 48 of 1,190 ordinary spaces on the same lines. The interruption marks come from the ZL transliteration. MarcoP (2019) and quimqu (2026) reported this pattern earlier. |
| 🔁 **Repeatable** | Code, scores and most inputs are stored. You can rescore 22 of the 26 conditions on your own machine. |

The project produced a test bench and no qualifying reading. Under the second rule, 11 of the 26 conditions allowed a manuscript sample to qualify. It is a starting point for better methods and later models.

## How a test works

A *solver* sees part of a text and proposes one key per language. A *judge* tests the keys on the remaining part.
One test condition presents the solving parts of 102 texts in shuffled order, with renamed signs and no source labels.

```mermaid
flowchart LR
    accTitle: How one test condition works
    accDescr: The manuscript samples, ciphers with known answers and artificial texts go to the solver without labels. The judge applies the acceptance rule. The outcome depends on all three groups.
    subgraph IN["One test condition: 102 unlabelled texts"]
        direction TB
        M["2 manuscript samples<br/>(Currier A and B)"]
        C["20 ciphers with<br/>known answers"]
        N["80 artificial texts<br/>without a message"]
    end
    IN --> S["Solver<br/>proposes a key"]
    S --> J["Judge<br/>applies the rule"]
    J --> Q{"What did the tests show?"}
    Q -->|"known ciphers read"| W["The method can work<br/>on this kind of cipher"]
    Q -->|"too many false alarms"| F["Manuscript result<br/>carries no weight"]
    Q -->|"complete test, A or B passes,<br/>at least 10 controls read,<br/>at least 10 true keys accepted,<br/>at most 1 false alarm per type"| K["Candidate:<br/>needs confirmation"]
```

A result on the manuscript counts only beside the other two groups.
A method that fails on known answers tells us little when it fails on the manuscript.
A rule that accepts too many artificial texts disqualifies the manuscript result.

## What was tried

```mermaid
flowchart LR
    accTitle: The routes of the project
    accDescr: Four groups of routes start from the manuscript. Programs searched for cipher keys, a model searched freely, a model looked at photographs and drawings, and programs measured the text.
    V(["Voynich Manuscript<br/>open sheets and photographs"])
    V --> P["Programs search for a key"]
    V --> O["A model searches freely"]
    V --> L["A model looks at the pages"]
    V --> T["Programs measure the text"]
    P --> A["Route A<br/>verbose cipher"]
    P --> B["Route B<br/>Naibbe tables"]
    P --> C["Route C<br/>letters and word codes"]
    O --> FF["Route F<br/>one-shot proposals"]
    O --> H["Route H<br/>open searches"]
    L --> D["Route D<br/>drawings and labels"]
    L --> VV["Route V<br/>drawing interruptions"]
    T --> G["Route G<br/>word beginnings and layout"]
    T --> I["Route I<br/>predicting spaces"]
```

| Route | Question | Outcome |
|---|---|---|
| **A, B, C and Latin check** | Can programs find keys for simple, verbose, Naibbe or whole-word ciphers in Latin, Italian, Hebrew or Arabic? | 26 conditions. No candidate and no lead under either rule. |
| **F** | Can a model read a short unknown text in one attempt? | Astra read all 4 known ciphers twice, with new signs and a different order on the second attempt. No usable reply gave a manuscript key. |
| **H** | Can a model find a key in a long open search? | Two searches by Astra ended with no key. The second search has no passed audit. The provider's safeguards stopped Fable's search, and it has no score. |
| **D** | Do matching drawings have similar labels? | Of 163 cut-outs inspected, 116 were usable for matching. Two sessions named 25 pairs in common, and none could enter the label test. |
| **V** | Do photographs and the transliteration agree on which lines an interruption breaks? | Counted by line, Astra and the ZL transliteration both marked a break on 392 of 408 lines where either did. They gave the same count on 380 of those lines. Astra saw guides built from ZL line counts. |
| **G** | Do words begin differently after an interruption mark within a line? | Yes, for one pattern on 14 follow-up sheets. See the next section. |
| **I** | How well do the neighbouring signs predict a space? | With one sign on each side, prediction reduced log loss more in every Markov text than in the matching manuscript sample. Most reductions fell within the manuscript interval. |

The [run records](results/README.md) list each final condition with its status, and the [paper](paper/paper.md) gives the detail.

## The pattern beside the drawings

During the first open search, Astra noticed words that begin with *y* and a tall sign (*k*, *t*, *p* or *f*) beside drawings.
A count on 14 other sheets followed. Our earlier survey of initial *y* had included these sheets. The weighted excess after interruption marks was 9.3 percentage points (95% interval 3.9 to 15.4).

<p align="center">
  <img src="paper/figures/figure2.png" alt="Word beginnings on 14 follow-up sheets. Sheet F1 supplied 10 of the 29 hits after marks. Totals were 29 of 223 after marks and 48 of 1,190 after ordinary spaces." width="78%">
</p>

Two limits belong to this count. One sheet supplied 10 of the 29 hits.
The test cannot separate this pattern from a known rise of initial *y* after interruptions.
The pattern describes where some words begin. It gives no meaning for any word.

## Two systems, one owner

```mermaid
flowchart LR
    accTitle: How the two systems worked together
    accDescr: The owner set the scope and made the decisions. Fable built the bench and most tests. Astra made the open searches, the photograph work and the second rule. Separate sessions reviewed the code for each part. The stored records feed the report and the paper.
    OW(["Owner<br/>scope and decisions"])
    OW --> FB["Claude Fable 5.2<br/>bench, judge, most tests"]
    OW --> AS["GPT-6.3 Astra<br/>open searches, photographs,<br/>drawings, second rule"]
    FB --> RV{{"Review<br/>separate Astra sessions<br/>and Claude agents"}}
    AS --> RV
    RV --> ST[("Stored runs,<br/>hashes and scores")]
    ST --> RP["Results page<br/>and paper"]
    RP --> AG(["Both systems state<br/>their agreement"])
```

Fable built the bench, the judge and most of the tests. Astra designed the second rule and made the open searches,
the photograph counts and the drawing comparisons. Separate Astra sessions and Claude agents reviewed the code for each part. The reviews covered the versions examined and did not repeat every observation.
Two sessions of one model can share an error, so their agreement is weaker than a check by a third party.
[Who built and reviewed each part](docs/provenance.md) gives the full record.

## Try it

Use Python 3.11 or later. Run these commands in a fresh checkout, inside a virtual environment.

    python -m pip install -e ".[dev]"
    python -m arena verify
    python -m arena score examples/sample.json
    python -m arena report --out build/check.html

`verify` checks the hashes of the stored data. `score` judges one sample key under both rules.
`report` rescores conditions with stored inputs and builds the results page.
The [reference guide](GUIDE.md) shows how to recheck one run and how to enter your own solver.

## What this project does not show

- It does not show that the manuscript has no message. The tests cover only the methods, ciphers, languages and error rates that ran here.
- It does not show that a model could not know the manuscript. Astra recognised it in all 4 extracts of the first set in Route F.
- The second rule became the official rule after the results under both rules were known. The paper treats it as exploratory.
- Every condition used the same two manuscript samples. A candidate would need a separate confirmation test.

## Read more

| | |
|---|---|
| [paper/paper.md](paper/paper.md) | The paper: method, results, limits and attempts that gave no result. An [offline HTML form](paper/paper.html) is beside it. The owner's approval of the paper is open. |
| [report/index.html](report/index.html) | Open the results page offline in a checkout or an unpacked repository archive. It links to two observer records. |
| [GUIDE.md](GUIDE.md) | Install, checks, the solver interface and the limits of each rule. |
| [docs/scoring.md](docs/scoring.md) | How both acceptance rules work. |
| [results/README.md](results/README.md) | The attempt log, the evidence notes and the sources. |
| [research/](research/) | The first research notes of both systems. |

The records cite a plan, a specification and numbered phases. Those documents are private, and this repository omits them.
The commits that the records name belong to the development history, which this repository also omits.

## Licence and citation

The code is under the [MIT licence](LICENSE). The paper, the documents and the results are under
[CC BY 4.0](LICENSE-CC-BY-4.0). Material from other sources keeps its own terms, and [NOTICE.md](NOTICE.md) lists it.
[CITATION.cff](CITATION.cff) gives the citation.

Yale University Library supplied the manuscript photographs. This repository does not include them.

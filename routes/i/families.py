"""Controls cut to raw line targets, and comparisons built from the Route I split."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import accumulate, chain

import numpy as np

from arena.controls.ciphers import Cipher, draw_cipher
from arena.controls.draw import stream
from arena.controls.negatives import (
    CHAIN,
    LINES_BACK,
    SPACE,
    START,
    Choice,
    CopyHabit,
    _changed,
    _next_word,
    one_change,
    threes,
)
from arena.lang import control_words, language
from routes.b.cipher import MAX_DEALS, RANDOM, Tables, _deck, draw_tables
from routes.b.tables import SINGLES, TABLES, grammar
from routes.i.lines import Line, Part, Text, shuffle

KNOWN = ("latin", "italian", "homophonic")
NATIVE = (*KNOWN, "naibbe", "free")
FAMILIES = (*NATIVE, "shuffled", "markov", "copying", "scrambled")
DRAWS = 20
Rng = np.random.Generator


class Unavailable(ValueError):
    """A family cannot supply the requested text under the fixed rules."""


@dataclass(frozen=True)
class Draw:
    text: Text
    start: int | None


def cyclic(words: Sequence[str], start: int) -> Iterator[str]:
    for offset in range(len(words)):
        yield words[(start + offset) % len(words)]
    raise Unavailable("a second pass through source positions would be needed")


def nearest(target: int, take: Callable[[], str], pending: str | None = None) -> tuple[list[str], str | None]:
    """A rejected word starts the next line, with no fresh random draw."""
    out: list[str] = []
    size = 0
    while size < target:
        word = pending if pending is not None else take()
        pending = None
        if out and size + len(word) - target >= target - size:
            return out, word
        out.append(word)
        size += len(word)
    return out, None


def free_line(target: int, lengths: tuple[int, ...], letters: Iterator[str], cipher: Cipher, rng: Rng) -> list[str]:
    sizes: list[int] = []
    need = 0
    while need < target:
        length = lengths[int(rng.integers(len(lengths)))]
        if sizes and need + length - target >= target - need:
            break
        sizes.append(length)
        need += length
    glyphs = ""
    while len(glyphs) < need:
        glyphs += cipher.spell(next(letters), rng)[0]
    for i in rng.integers(len(sizes), size=len(glyphs) - need):
        sizes[i] += 1
    return [glyphs[end - n:end] for end, n in zip(accumulate(sizes), sizes, strict=True)]


def naibbe_lines(targets: Sequence[int], letters: Iterator[str], tables: Tables, rng: Rng) -> list[list[str]]:
    """Route B deals, with the stopping rule based on glyphs instead of a supplied word count."""
    g, where = grammar(), tables.string_of()
    groups = len(TABLES)
    forced = pending = None
    out = []
    for target in targets:
        deck = _deck(rng)

        def deal(cards: Iterator[int] = deck) -> str:
            nonlocal forced
            if forced is not None:
                a, forced = forced, None
            else:
                a = next(letters)
                if rng.random() >= SINGLES:
                    b = next(letters)
                    for _ in range(MAX_DEALS):
                        i = where[groups + next(cards)][a]
                        j = where[2 * groups + next(cards)][b]
                        word = g.strings[i] + g.strings[j]
                        if word in g.legal and g.reading[word] == (i, j):
                            return word
                    forced = b
            return g.strings[where[next(cards)][a]]

        row, pending = nearest(target, deal, pending)
        out.append(row)
    return out


@dataclass(frozen=True)
class Training:
    lengths: tuple[int, ...]
    transitions: dict[str, Choice]
    habit: CopyHabit


def learn(train: Part) -> Training:
    """Same counts and order as arena.controls.negatives._chain and _habit, on clean fit lines only."""
    rows = [tuple(x.words_between_marks()) for x in train
            if "?" not in x.glyphs and "," not in x.marks and "|" not in x.marks]
    after: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        text = START * CHAIN + SPACE.join(row) + SPACE
        for i in range(CHAIN, len(text)):
            for k in range(CHAIN + 1):
                after[text[i - k:i]][text[i]] += 1
    transitions = {}
    for context, counts in after.items():
        glyphs = sorted(counts)
        shares = np.cumsum([counts[g] for g in glyphs]) / counts.total()
        transitions[context] = (glyphs, shares.tolist())

    exact = changed = total = 0
    back: list[int] = []
    edits: defaultdict[int, list[tuple[str, str]]] = defaultdict(list)
    for i, row in enumerate(rows[1:], 1):
        nearest_source: dict[str, int] = {}
        for d in range(1, min(i, LINES_BACK) + 1):
            for w in rows[i - d]:
                nearest_source.setdefault(w, d)
        for word in row:
            total += 1
            if word in nearest_source:
                exact += 1
                back.append(nearest_source[word])
                continue
            for source, d in nearest_source.items():
                if edit := one_change(source, word):
                    changed += 1
                    back.append(d)
                    edits[len(source)].append(edit)
                    break
    shares_of_copies = (exact / total, changed / total) if total else (0.0, 0.0)
    habit = CopyHabit(shares_of_copies, tuple(back), {n: tuple(e) for n, e in edits.items()},
                      frozenset(t for row in rows for w in row for t in threes(w)))
    return Training(tuple(len(w) for row in rows for w in row), transitions, habit)


def generated(name: str, targets: Sequence[int], training: Training, rng: Rng) -> list[list[str]]:
    habit = training.habit
    exact, one = habit.shares
    out: list[list[str]] = []
    pending = None
    before = ""

    def take() -> str:
        nonlocal before
        if name == "markov":
            word = _next_word(training.transitions, before, rng)
            before += word + SPACE
            return word
        r = rng.random()
        if not out or r >= exact + one:
            return _next_word(training.transitions, SPACE, rng)
        d = min(habit.back[int(rng.integers(len(habit.back)))], len(out))
        word = out[-d][int(rng.integers(len(out[-d])))]
        return word if r < exact else _changed(word, habit, rng)

    for target in targets:
        before = START * CHAIN + (pending + SPACE if pending else "")
        row, pending = nearest(target, take, pending)
        out.append(row)
    return out


def scramble(line: Line, seed: int) -> Line:
    def permute(word: str) -> str:
        return "".join(stream("route-i", seed, word).permutation(list(word)))
    return replace(line, glyphs="".join(permute(w) for w in line.words_between_marks()))


def native(name: str, targets: Sequence[int], training: Training, rng: Rng) -> tuple[list[list[str]], int]:
    lang = "italian" if name == "italian" else "latin"
    words = control_words(lang)
    start = int(rng.integers(len(words)))
    source = cyclic(words, start)
    letters = chain.from_iterable(source)
    if name == "naibbe":
        tables = draw_tables(RANDOM, lang, language(lang).alphabet, rng)
        return naibbe_lines(targets, letters, tables, rng), start
    if name == "free":
        cipher = draw_cipher("verbose_free", language(lang), rng)
        return [free_line(n, training.lengths, letters, cipher, rng) for n in targets], start

    key = draw_cipher("homophonic", language(lang), rng) if name == "homophonic" else None

    def take() -> str:
        word = next(source)
        return key.write(word, rng) if key else word

    rows = []
    pending = None
    for target in targets:
        row, pending = nearest(target, take, pending)
        rows.append(row)
    return rows, start


def draw(name: str, source: Text, training: Training, seed: int) -> Draw:
    rng = np.random.default_rng(seed)
    lines = source.fit + source.validation
    start = None
    if name == "shuffled":
        mixed = [shuffle(x, rng) for x in lines]
        if not any(possible for _, possible in mixed):
            raise Unavailable("uninformative: no stretch has two different word lengths")
        made = tuple(x for x, _ in mixed)
    elif name == "scrambled":
        made = tuple(scramble(x, seed) for x in lines)
    else:
        targets = [len(x.glyphs) for x in lines]
        if name in ("free", "markov", "copying") and not training.lengths:
            raise Unavailable("no clean fit words")
        if name in NATIVE:
            rows, start = native(name, targets, training, rng)
        elif name in ("markov", "copying"):
            rows = generated(name, targets, training, rng)
        else:
            raise ValueError(name)
        made = tuple(Line.words(row, x.sheet) for x, row in zip(lines, rows, strict=True))
    n = len(source.fit)
    return Draw(Text(made[:n], made[n:]), start)

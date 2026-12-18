"""Solver for a nomenclator: one sign for each letter, and up to 100 written words that stand for a frequent word.

1. Letters. The most frequent written words are left out, because codes are among them, and the rest is solved as a
   simple substitution (letters.py), from several starts and with several choices of the words that are left out.
2. Codes. Written words and entries of the word list are matched by what the neighbours say (codes.py). With the codes
   in place the letters are solved again on the whole text, and then the codes again.
3. Copying errors. A frequent code also stands in the text with one wrong, missing or extra glyph. A written word that
   is more likely such a slip than a spelled word gets the word of that code, as a "word" unit or a free code.

The search target is the letter model alone. It knows neither the threshold nor the rule of the judge.

Settings: starts (restarts for each choice of words), keep (letter keys that go on to step 2), code_trials, error (the
share of written words with a copying error that the cell assumes; it is used in step 3 only), and codes (false for a
text without codes: step 1 alone, on all words).
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from typing import Any

import numpy as np

from arena.types import KeyJson, LangModel, Line, Settings
from routes.c import codes, letters

CAN_BE_CODE = 300            # the most frequent written words, if they stand in the text at least twice
LEFT_OUT = 150               # the most frequent written words, left out of the first letter search
LONG = 5                     # second choice of words: only words of this many glyphs or more
DRAWN = 60000                # letters drawn from the model, for its usual letter frequencies and word costs
NOISE = 0.7                  # spread of the random change to the log frequencies before a restart
FEE = 3.0                    # bits for each code
RANK_SPREAD = 0.8            # how far (in log2) the place of a word may lie from its place in the list
REPEAT = 0.15                # weight of each further use of a spelled word in the judgment of its letters
HOT, COLD = 6.0, 0.2
MAX_UNITS, MAX_CODES, MAX_OUT = 450, 100, 4


class _Text:
    """The words of a text as numbers, the most frequent first, and the glyph types."""

    def __init__(self, lines: Sequence[Line]) -> None:
        words = [w for line in lines for w in line.words]
        if not words:
            raise ValueError("there is no text to solve")
        found = Counter(words)
        self.types = sorted(found, key=lambda w: (-found[w], w))
        self.counts = np.array([found[w] for w in self.types], np.int64)
        place = {w: t for t, w in enumerate(self.types)}
        self.ids = np.array([place[w] for w in words], np.int64)
        uses = Counter("".join(words))
        self.glyphs = sorted(uses, key=lambda g: (-uses[g], g))
        glyph = {g: i for i, g in enumerate(self.glyphs)}
        self.size = np.array([len(w) for w in self.types], np.int64)
        self.spell = np.zeros((len(self.types), int(self.size.max())), np.int64)
        for t, w in enumerate(self.types):
            self.spell[t, :len(w)] = [glyph[g] for g in w]
        self.places = np.argsort(self.ids, kind="stable")
        self.first = np.concatenate([[0], np.cumsum(self.counts)])
        self.can = max(1, min(CAN_BE_CODE, int((self.counts >= 2).sum())))


class _Search:
    """One text and one language. A letter key has one place for each glyph type, then for each spare letter, then
    the letters themselves, then the boundary sign."""

    def __init__(self, text: _Text, model: LangModel, seed: int, settings: Settings) -> None:
        self.text, self.model, self.settings = text, model, settings
        self.rng = np.random.default_rng(seed)
        self.table = np.asarray(model.table(), dtype=np.float32)
        self.letters = len(model.alphabet)
        self.movable = max(len(text.glyphs), self.letters)
        self.boundary = self.movable + self.letters
        drawn = letters.sample(self.table, np.random.default_rng(1).random(DRAWN))
        self.usual = np.bincount(drawn, minlength=self.letters) + 1.0
        self.usual_cost = self._usual_costs(drawn, text.spell.shape[1])
        place = {c: i for i, c in enumerate(model.alphabet)}
        sizes = np.array([len(w) for w in model.words], np.int64)
        listed = np.zeros((len(sizes), int(sizes.max())), np.int64)
        for e, w in enumerate(model.words):
            listed[e, :len(w)] = [place[c] for c in w]
        alone = np.array([codes.alone(listed[e], sizes[e], self.table) for e in range(len(sizes))])
        self.words = listed, sizes, alone
        rank_t = np.log2(np.arange(text.can) + 3.0)[:, None]
        rank_e = np.log2(np.arange(len(sizes)) + 3.0)[None, :]
        self.coded = -FEE - (rank_t - rank_e) ** 2 / (2 * RANK_SPREAD**2 * np.log(2))

    def _usual_costs(self, drawn: Any, longest: int) -> Any:
        """The mean log2 P of n letters alone, for n up to the longest word."""
        out = np.zeros(longest + 1)
        for n in range(1, longest + 1):
            starts = np.arange(0, DRAWN - n, max(n, 20))
            out[n] = np.mean([codes.alone(drawn[s:s + n], n, self.table) for s in starts])
        return out

    # --- Letters ---

    def row(self, entry: Any, left_out: Any) -> Any:
        """The text as a row of ids: spelled words by glyph, codes by the letters of their word, others a boundary."""
        text, out = self.text, []
        gap = np.array([self.boundary], np.int64)
        for t in range(len(text.types)):
            if entry[t] >= 0:
                out.append(self.movable + self.words[0][entry[t], :self.words[1][entry[t]]])
            else:
                out.append(gap if left_out[t] else text.spell[t, :text.size[t]])
        return np.concatenate([out[t] for t in text.ids])

    def _first_key(self, row: Any, restart: int) -> Any:
        """Letters by frequency. Glyph types beyond the number of letters have the boundary sign for now."""
        a = self.letters + 1
        uses = np.bincount(row, minlength=self.boundary + 1)[:self.movable]
        noise = NOISE * self.rng.standard_normal(self.letters) if restart else 0.0
        by_use = np.argsort(-uses, kind="stable")
        by_letter = np.argsort(-(np.log(self.usual) + noise), kind="stable")
        key = np.full(self.boundary + 1, a - 1, np.int64)
        key[by_use[:self.letters]] = by_letter
        key[self.movable:self.boundary] = np.arange(self.letters)
        return key

    def letter_keys(self) -> list[Any]:
        """The best different letter keys, best first. All are compared on the same row."""
        text, with_codes = self.text, bool(self.settings["codes"])
        none = np.full(len(text.types), -1, np.int64)
        ranks = np.arange(len(text.types))
        choices = [ranks < LEFT_OUT, (ranks < LEFT_OUT) | (text.size < LONG)] if with_codes else [ranks < 0]
        rows = [self.row(none, x) for x in choices]
        rows = [r for r in rows if (r != self.boundary).sum() >= 500] or [self.row(none, ranks < 0)]
        found: dict[bytes, tuple[float, Any]] = {}
        for row in rows:
            for restart in range(int(self.settings["starts"])):
                key = self._first_key(row, restart)
                key = letters.climb(row, key, self.movable, self.table, letters.SCHEDULE, self._seed())
                found[key.tobytes()] = letters.total(rows[0], key, self.table, letters.ORDER), key
        best = sorted(found.values(), key=lambda x: (-x[0], x[1].tobytes()))
        return [key for _, key in best[:int(self.settings["keep"]) if with_codes else 1]]

    def _seed(self) -> int:
        return int(self.rng.integers(2**31))

    def complete(self, row: Any, key: Any) -> Any:
        """The key with a letter for the glyph types that found none."""
        extra = [g for g in range(len(self.text.glyphs)) if key[g] == self.letters]
        return letters.share_letters(row, key, np.array(extra, np.int64), self.table) if extra else key

    # --- Codes ---

    def spelled(self, key: Any) -> tuple[tuple[Any, Any, Any], Any]:
        """The letters of each word by the key with their cost alone, and the value of each word as a spelled one."""
        text = self.text
        out = key[text.spell]
        alone = np.array([codes.alone(out[t], text.size[t], self.table) for t in range(len(text.types))])
        value = (1 + REPEAT * (text.counts - 1)) * (alone - self.usual_cost[text.size])
        return (out, text.size, alone), value

    def solve_codes(self, key: Any, entry: Any, hot: float) -> tuple[Any, float]:
        """The best codes for this letter key, from these, and the value of the whole key."""
        text, trials = self.text, int(self.settings["code_trials"])
        spell, value = self.spelled(key)
        gain = codes.gains(text.ids, text.first, text.places, entry, spell, self.words, value, self.coded, self.table)
        entry = codes.assign(gain, len(text.types))
        entry = codes.refine(text.ids, text.first, text.places, entry, spell, self.words, value, self.coded,
                             self.table, trials, hot, COLD, self._seed())
        return entry, float(codes.evaluate(text.ids, entry, spell, self.words, value, self.coded, self.table))

    def best(self) -> tuple[Any, Any]:
        """Letter key and codes with the highest value."""
        nothing = np.zeros(len(self.text.types), bool)
        none = np.full(len(self.text.types), -1, np.int64)
        found = []
        for key in self.letter_keys():
            if not self.settings["codes"]:
                return self.complete(self.row(none, nothing), key), none
            whole = self.complete(self.row(none, nothing), key)
            entry, _ = self.solve_codes(whole, none, HOT)
            row = self.row(entry, nothing)
            key = letters.climb(row, key, self.movable, self.table, letters.POLISH, self._seed())
            whole = self.complete(row, key)
            entry, value = self.solve_codes(whole, entry, HOT)
            found.append((value, whole, entry))
        _, key, entry = max(found, key=lambda x: x[0])
        return key, entry


def _slips(word: str, glyphs: Sequence[str]) -> dict[str, float]:
    """Each written word that one random edit can make of this one, with its probability: another glyph, one glyph
    more, or one less, each kind alike; a word of one glyph loses none."""
    kinds, n, out = 3 if len(word) > 1 else 2, len(word), Counter[str]()
    for i in range(n):
        for g in glyphs:
            if g != word[i]:
                out[word[:i] + g + word[i + 1:]] += 1 / (kinds * n * (len(glyphs) - 1))
    for i in range(n + 1):
        for g in glyphs:
            out[word[:i] + g + word[i:]] += 1 / (kinds * (n + 1) * len(glyphs))
    if kinds == 3:
        for i in range(n):
            out[word[:i] + word[i + 1:]] += 1 / (kinds * n)
    return dict(out)


def _aliases(search: _Search, key: Any, entry: Any) -> list[tuple[str, int]]:
    """Written words that are more likely a slip of a code than a spelled word, with the entry. Most useful first."""
    text, error = search.text, float(search.settings["error"])
    if error <= 0:
        return []
    letter = {g: int(key[i]) for i, g in enumerate(text.glyphs)}
    coded = {text.types[t]: int(entry[t]) for t in range(search.text.can) if entry[t] >= 0}
    seen = {w: int(n) for w, n in zip(text.types, text.counts, strict=True)}
    expected: dict[str, list[tuple[float, int]]] = {}
    for word, e in coded.items():
        for slip, p in _slips(word, text.glyphs).items():
            if slip not in coded:
                expected.setdefault(slip, []).append((seen[word] * error / (1 - error) * p, e))
    plain = sum(n for w, n in seen.items() if w not in coded)
    out = []
    for slip, ways in expected.items():
        by_entry = Counter[int]()
        for uses, e in ways:
            by_entry[e] += uses
        e, uses = min(by_entry.items(), key=lambda x: (-x[1], x[0]))
        ids = np.array([letter[g] for g in slip], np.int64)
        spelled = plain * 2.0 ** codes.alone(ids, len(ids), search.table) / 8      # 8: a word may have many lengths
        rest = sum(by_entry.values()) - uses + spelled
        if uses > rest and max(uses, 0.5) * 4 >= seen.get(slip, 0):                # far more often: a word of its own
            out.append((uses - rest, slip, e))
    return [(slip, e) for _, slip, e in sorted(out, key=lambda x: (-x[0], x[1]))]


def solve(lines: Sequence[Line], model: LangModel, seed: int, settings: Settings) -> KeyJson:
    """The key with the highest value under the letter model."""
    text = _Text(lines)
    search = _Search(text, model, seed, settings)
    key, entry = search.best()
    units: list[dict[str, Any]] = [{"glyphs": g, "out": model.alphabet[int(key[i])], "cost": 1, "pos": "any"}
                                   for i, g in enumerate(text.glyphs)]
    out: KeyJson = {"schema_version": 2, "space_mode": "hard", "language": model.name, "units": units}
    if settings["codes"]:
        listed = [{"word": text.types[t], "entry": int(entry[t])} for t in range(text.can) if entry[t] >= 0]
        for slip, e in _aliases(search, key, entry):
            if len(model.words[e]) <= MAX_OUT and len(units) < MAX_UNITS:
                units.append({"glyphs": slip, "out": model.words[e], "cost": 0, "pos": "word"})
            elif len(model.words[e]) > MAX_OUT and len(listed) < MAX_CODES:
                listed.append({"word": slip, "entry": e})
        out["codes"] = listed
    return out

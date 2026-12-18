"""Folding: from a source text to words in the frozen alphabet of a language.

The rules are data, in data/corpora/<language>/config.json, and run in this order:
1. lower case, then canonical decomposition, so an accent or an abbreviation mark follows its letter;
2. "marks": pairs of a regular expression and its replacement, for abbreviation signs;
3. compatibility decomposition, then every mark that is left goes away;
4. "letters": plain pairs, such as v to u;
5. a word that still holds a letter of another alphabet is dropped whole; any other sign is a word break.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

FOREIGN = "\x00"


@dataclass(frozen=True)
class Folding:
    alphabet: str
    marks: tuple[tuple[str, str], ...]
    letters: tuple[tuple[str, str], ...]

    @classmethod
    def from_config(cls, config: Mapping[str, Any]) -> Folding:
        return cls(config["alphabet"], tuple((a, b) for a, b in config["marks"]),
                   tuple((a, b) for a, b in config["letters"]))

    def words(self, text: str) -> list[str]:
        t = unicodedata.normalize("NFD", text.lower())
        for pattern, new in self.marks:
            t = re.sub(pattern, new, t)
        t = unicodedata.normalize("NFKD", t)
        t = t.translate({ord(c): None for c in set(t) if unicodedata.combining(c)})
        for old, new in self.letters:
            t = t.replace(old, new)
        table: defaultdict[int, str] = defaultdict(lambda: " ")
        for c in set(t):
            table[ord(c)] = c if c in self.alphabet else FOREIGN if c.isalpha() else " "
        return [w for w in t.translate(table).split() if FOREIGN not in w]

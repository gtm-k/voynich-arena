# The form of a key

JSON, applied by a program to the text:

    {"schema_version": 2, "space_mode": "hard", "language": "latin",
     "units": [{"glyphs": "Q", "out": "a", "cost": 1, "pos": "any"}],
     "codes": [{"word": "QX", "entry": 0}]}

- space_mode: "hard" (each written word is cut alone) or "free" (written spaces are removed, and units may cross them).
  Line ends are always boundaries.
- language: german, italian, latin or latin_abbr. Its alphabet and its word list are in languages.json.
- units: at most 450. "glyphs" is 1 or more glyph signs with no space. "out" is 0 to 4 letters of the alphabet of the
  language. "cost" is a number, 0 or more, with at most 6 decimals. No pair of glyphs and pos stands twice.
- pos: "any"; in hard mode also "word" (the unit is the whole written word), or "start" and "end" (a start unit and the
  end unit right after it are together the whole written word).
- codes: may be left out; hard mode only, at most 100. The whole written word stands for the word with number "entry" (0
  to 99) in the list of the language. A code is used before units.
- The way to cut the text with the lowest total cost wins. At equal cost: the longer first unit, then the one that stands
  earlier in the list. A glyph that no unit knows costs 1000 and gives "?".

A key is useful only if it also works on lines that you have not seen. At least 95% of the glyphs must be used, at most 10%
of them by units with no output, and no unit may give more than 25% of the letters.

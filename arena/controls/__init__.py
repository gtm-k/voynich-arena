"""Made inputs of a cell: positive controls with a known key, and negatives with no meaning.

This package never calls the scoring model. It uses the alphabet, the word list, the letter counts and the control text
of a language. (Importing arena.lang also imports the model's class; no fitted model is loaded here.)
"""
from arena.controls.ciphers import FAMILIES
from arena.controls.make import make_control
from arena.controls.negatives import NEGATIVES, make_negative

__all__ = ["FAMILIES", "NEGATIVES", "make_control", "make_negative"]

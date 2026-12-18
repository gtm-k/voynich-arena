"""Route G: does the link between word edges depend on the gap, and which model predicts the text best.

Descriptive only. It reads no key, no language model and no judge.
"""
import os

# One thread for each process, because the route runs its own processes. Set before numpy is loaded.
for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

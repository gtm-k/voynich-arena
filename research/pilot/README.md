# Pilot material (historical snapshot)

These files record the vision pilot of 2026-12-16. They are not part of the gates and are not maintained.

- The scripts ran in the layout of the baseline commit 997866a, where they lay in `src/`. To run one, check out that commit.
- They need PyMuPDF (`extract_pages.py`) and OpenCV (`pick_pages.py`), which are not in `pyproject.toml`.
- `pick_pages.py` imports the reader `src/ivtff.py` of that commit. `score_vision.py` names the rule at its old place, `research/vision-decision-rule.md`; the rule is now in this folder.

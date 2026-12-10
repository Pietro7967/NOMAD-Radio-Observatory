# Contributing

Thank you for looking at this. The project is run by an amateur and **needs expert eyes**.
You do not need to write code to help.

## Easiest ways to help
1. Read [`docs/open-questions.md`](docs/open-questions.md) and answer any question in an Issue or Discussion.
2. Spot an error in the monograph: open an *Expert review* issue with the section number.
3. Share measurements from a similar setup (*Measurement report* template).
4. Review the code, especially `doppler.py` (LSR correction) and `calibration.py`.

## Code contributions
```bash
cd software
python -m pip install -e ".[astro,dev]"
python -m pytest
```
For desktop GUI development, install the `gui` extra as well:
`python -m pip install -e ".[gui,astro,dev]"`.
* Keep physics conventions explicit (units in names, sign convention in docstrings).
* Add a test for every new function; tests that reproduce numbers from the monograph are welcome.
* Do not commit raw recordings (`.cu8`); record the SHA-256 and host the data elsewhere.
* Keep generated demo outputs out of commits; the example artifacts are ignored by Git.

## Ground rules
* Be kind and specific. Disagreement with evidence is welcome.
* Claims about performance must say whether they are **measured**, **calculated** or **assumed**.

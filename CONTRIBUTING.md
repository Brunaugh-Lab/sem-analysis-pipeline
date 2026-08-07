# Contributing

New features must be introduced as separate capabilities with a defined
scientific endpoint, sampling unit, calibration contract, abstention policy,
known-truth validation, public example, and tests. Experimental code must not
be described as validated or used by the stable CLI until those gates pass.

Run the complete local check before proposing a change:

```bash
pytest
ruff check .
python -m build
python -m twine check dist/*
python scripts/check_public_release_boundary.py
```

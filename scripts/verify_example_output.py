"""Verify the installed-wheel example result and its recorded hashes."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_example_output.py OUTPUT_DIRECTORY")
    root = Path(sys.argv[1])
    fields = pd.read_csv(root / "field_results.csv")
    if len(fields) != 1 or not bool(fields.loc[0, "accepted"]):
        raise SystemExit("example field was not accepted")
    if float(fields.loc[0, "centered_physical_mask_iou"]) < 0.85:
        raise SystemExit("example field failed paired-mask IoU")
    manifest = json.loads((root / "run_manifest.json").read_text(encoding="utf-8"))
    for relative, expected in manifest["outputs"].items():
        observed = hashlib.sha256((root / relative).read_bytes()).hexdigest()
        if observed != expected:
            raise SystemExit(f"output hash mismatch: {relative}")
    print("Installed-wheel example output verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

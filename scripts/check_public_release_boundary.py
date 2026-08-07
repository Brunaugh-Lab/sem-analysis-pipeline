"""Fail when tracked release content contains machine-local or secret markers."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {
    "machine-local user path": re.compile(r"/Users/|[A-Za-z]:\\Users\\"),
    "cloud-storage path": re.compile(r"Dropbox|OneDrive|Google Drive"),
    "credential assignment": re.compile(
        r"(?i)(password|passwd|api[_-]?key|secret|token)\s*[:=]\s*['\"][^'\"]+"),
}


def tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, check=False, capture_output=True)
    tracked = [ROOT / item.decode() for item in result.stdout.split(b"\0") if item]
    if tracked:
        return tracked
    excluded = {".git", ".venv", "build", "dist", "__pycache__", ".pytest_cache"}
    return [
        path for path in ROOT.rglob("*")
        if path.is_file() and not any(part in excluded for part in path.relative_to(ROOT).parts)
    ]


def main() -> int:
    findings = []
    for path in tracked_files():
        if path.resolve() == Path(__file__).resolve():
            continue  # This file necessarily contains the forbidden patterns.
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, IsADirectoryError):
            continue
        for label, pattern in FORBIDDEN.items():
            if pattern.search(text):
                findings.append(f"{path.relative_to(ROOT)}: {label}")
    history = subprocess.run(
        ["git", "log", "-p", "--all", "--", ".", ":!scripts/check_public_release_boundary.py"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    ).stdout
    for label, pattern in FORBIDDEN.items():
        if pattern.search(history):
            findings.append(f"reachable git history: {label}")
    if findings:
        print("Public-release boundary check failed:")
        print("\n".join(f"- {item}" for item in findings))
        return 1
    print("Public-release boundary check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

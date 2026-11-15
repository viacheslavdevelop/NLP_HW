#!/usr/bin/env python3
"""Scan tracked files for leaked secrets, tokens, and passwords."""

# ruff: noqa: EXE001

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Patterns that indicate potential secrets
PATTERNS = [
    (r"password\s*=\s*['\"][^'\"]{8,}['\"]", "hardcoded password"),
    (r"secret[_-]?key\s*=\s*['\"][^'\"]{8,}['\"]", "hardcoded secret key"),
    (r"api[_-]?key\s*=\s*['\"][^'\"]{8,}['\"]", "hardcoded API key"),
    (r"(?:BEGIN\s+(?:RSA\s+)?PRIVATE\s+KEY|-----BEGIN\s+OPENSSH\s+PRIVATE\s+KEY-----)", "private key"),
    (r"ghp_[a-zA-Z0-9]{36}", "GitHub token"),
    (r"sk-proj-[a-zA-Z0-9]{20,}", "OpenAI key"),
]

# Directories and files to skip
SKIP_PREFIXES = (".venv/", "__pycache__/", ".git/", ".pytest_cache/", ".ruff_cache/")
SKIP_SUFFIXES = (".pyc",)
SKIP_FILES = {".env.example", "docs/PLAN.md", "docs/description.md"}


def _is_tracked(path: Path) -> bool:
    """Check if the path is tracked by Git."""
    try:
        result = subprocess.run(
            ["git", "ls-files", "--error-unmatch", str(path)],
            capture_output=True,
            check=False,
            cwd=str(ROOT),
        )
        return result.returncode == 0
    except FileNotFoundError:
        # Git not available; scan all files
        return True


def main() -> int:
    errors = []
    for pyfile in sorted(ROOT.rglob("*.py")):
        # Skip virtualenv, caches, tests, docs
        if any(pyfile.parts[i].startswith(".") for i, p in enumerate(pyfile.parts) if p in ("__pycache__", ".venv", ".git", ".pytest_cache", ".ruff_cache")):
            continue
        if pyfile.suffix != ".py":
            continue
        if any(pyfile.match(p) for p in ("tests/*.py", "docs/**/*.py")):
            continue

        text = pyfile.read_text(encoding="utf-8", errors="replace")
        for pattern, label in PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                errors.append(f"{pyfile.relative_to(ROOT)}: {label}")

    if errors:
        for e in errors:
            print(f"FOUND: {e}")
        return 1
    print("No secrets detected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

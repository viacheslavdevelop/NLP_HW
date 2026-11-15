import re
import sys
from pathlib import Path

PATTERNS = {
    "unsafe-markup": r"\|safe|Markup\(|innerHTML",
    "dynamic-code": r"\beval\(|\bexec\(|shell=True",
    "wildcard-cors": r"allow_origins\s*=\s*\[\s*['\"]\*",
    "debug-mode": r"debug\s*=\s*True",
    "cdn": r"https?://[^\s'\"]+/(?:.*\.)?(?:js|css)(?:['\"]?)",
}


def main(root: str) -> int:
    failed = False
    for path in Path(root).rglob("*.py"):
        if "tests" in path.parts or ".venv" in path.parts:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for label, pattern in PATTERNS.items():
                if re.search(pattern, line):
                    print(f"{path}:{number}: {label}: {line.strip()}")
                    failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "app"))
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
REQUIRED = {
    "docs/ai/PROJECT.md": ("Product:", "Stack:"),
    "docs/ai/PROGRESS.md": ("## Status", "## Next"),
    "docs/ai/DECISIONS.md": ("DEC-",),
    "docs/ai/GOTCHAS.md": ("GOTCHA-",),
}


def main() -> int:
    errors = []
    for name, markers in REQUIRED.items():
        path = ROOT / name
        if not path.is_file():
            errors.append(f"missing {name}")
            continue
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                errors.append(f"{name}: missing {marker}")
    if errors:
        print("\n".join(errors))
        return 1
    print("Context handoff files are present and contain required sections.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
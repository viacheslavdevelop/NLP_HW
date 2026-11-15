import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".gigacode" / "skills"
NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def main() -> int:
    errors = []
    files = sorted(SKILLS.glob("*/SKILL.md"))
    if len(files) < 3:
        errors.append("at least three skills are required")
    for path in files:
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            errors.append(f"{path}: missing YAML frontmatter")
            continue
        try:
            frontmatter = yaml.safe_load(text.split("---\n", 2)[1])
        except yaml.YAMLError as exc:
            errors.append(f"{path}: invalid YAML: {exc}")
            continue
        name = frontmatter.get("name", "")
        description = frontmatter.get("description", "")
        if name != path.parent.name or not NAME.fullmatch(name) or len(name) > 64:
            errors.append(f"{path}: invalid or mismatched name")
        if not isinstance(description, str) or not 1 <= len(description) <= 1024:
            errors.append(f"{path}: description must contain 1..1024 characters")
        if len(text.splitlines()) > 500:
            errors.append(f"{path}: body exceeds 500 lines")
    if errors:
        print("\n".join(errors))
        return 1
    print(f"Validated {len(files)} skills.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
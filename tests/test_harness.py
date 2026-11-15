import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_rules_exist():
    """Five project rules must exist in .gigacode/rules/."""
    rules_dir = ROOT / ".gigacode" / "rules"
    expected = {"stack.md", "security.md", "workflow.md", "definition-of-done.md", "context-memory.md"}
    actual = {f.name for f in rules_dir.glob("*.md")}
    assert expected.issubset(actual), f"Missing rules: {expected - actual}"


def test_skills_exist():
    """At least three skills must exist in .gigacode/skills/."""
    skills_dir = ROOT / ".gigacode" / "skills"
    skill_dirs = [d for d in skills_dir.iterdir() if d.is_dir()]
    assert len(skill_dirs) >= 3, f"Expected at least 3 skills, found {len(skill_dirs)}"


def test_validate_skills_passes():
    """The validate_skills.py script must exit 0."""
    script = ROOT / "scripts" / "validate_skills.py"
    result = subprocess.run(  # noqa: PLW1510
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"validate_skills failed: {result.stderr}"

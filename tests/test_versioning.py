"""Each package's version matches the latest entry in its changelog."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

PACKAGES_DIR = Path(__file__).resolve().parent.parent / "packages"
PACKAGES = sorted(p.name for p in PACKAGES_DIR.iterdir() if (p / "pyproject.toml").exists())
HEADING = re.compile(r"^## (\S+)")


def package_version(package_dir: Path) -> str:
    return tomllib.loads((package_dir / "pyproject.toml").read_text())["project"]["version"]


def changelog_version(package_dir: Path) -> str:
    for line in (package_dir / "CHANGELOG.md").read_text().splitlines():
        if match := HEADING.match(line):
            return match.group(1)
    raise ValueError(f"{package_dir.name}'s changelog has no version entry")


def test_there_are_four_packages() -> None:
    assert PACKAGES == ["agent_evals", "agent_guardrails", "guardrail_service", "money_agent"]


@pytest.mark.parametrize("name", PACKAGES)
def test_version_matches_the_changelog(name: str) -> None:
    assert package_version(PACKAGES_DIR / name) == changelog_version(PACKAGES_DIR / name)


def write_package(path: Path, version: str, changelog: str) -> Path:
    (path / "pyproject.toml").write_text(f'[project]\nname = "x"\nversion = "{version}"\n')
    (path / "CHANGELOG.md").write_text(changelog)
    return path


def test_a_mismatch_is_caught(tmp_path: Path) -> None:
    package = write_package(tmp_path, "0.2.0", "# Changelog\n\n## 0.1.0 - 2026-12-17\n")
    assert package_version(package) != changelog_version(package)


def test_the_latest_entry_is_the_first_one(tmp_path: Path) -> None:
    package = write_package(tmp_path, "0.2.0", "## 0.2.0 - 2027-01-02\n\n## 0.1.0 - 2026-12-17\n")
    assert changelog_version(package) == "0.2.0"


def test_a_changelog_with_no_entry_is_refused(tmp_path: Path) -> None:
    package = write_package(tmp_path, "0.1.0", "# Changelog\n\nNothing yet.\n")
    with pytest.raises(ValueError, match="no version entry"):
        changelog_version(package)

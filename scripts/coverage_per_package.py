"""Fail if any workspace package's branch coverage is below the floor.

Coverage itself only has one floor for everything measured, so a
well-tested package could hide a poorly tested one. This reads the JSON
report and checks each package under packages/ on its own.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

FLOOR = 95.0
PACKAGES_DIR = Path(__file__).resolve().parent.parent / "packages"


@dataclass(frozen=True)
class PackageCoverage:
    name: str
    covered: int  # lines run plus branches taken
    total: int  # lines plus branches

    @property
    def percent(self) -> float | None:
        """None when the package has no code yet, so there is nothing to cover."""
        if self.total == 0:
            return None
        return 100.0 * self.covered / self.total


def package_of(path: str, packages: list[str]) -> str | None:
    """The package a measured file belongs to: its code lives in packages/<name>/src/."""
    posix = Path(path).as_posix()
    for name in packages:
        if f"packages/{name}/src/" in posix:
            return name
    return None


def summarise(report: dict, packages: list[str]) -> list[PackageCoverage]:
    covered = dict.fromkeys(packages, 0)
    total = dict.fromkeys(packages, 0)
    for path, data in report["files"].items():
        name = package_of(path, packages)
        if name is None:
            continue
        summary = data["summary"]
        covered[name] += summary["covered_lines"] + summary.get("covered_branches", 0)
        total[name] += summary["num_statements"] + summary.get("num_branches", 0)
    return [PackageCoverage(name, covered[name], total[name]) for name in packages]


def below_floor(coverages: list[PackageCoverage], floor: float = FLOOR) -> list[PackageCoverage]:
    return [c for c in coverages if c.percent is not None and c.percent < floor]


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: coverage_per_package.py <coverage.json>", file=sys.stderr)
        return 2
    report = json.loads(Path(argv[1]).read_text())
    packages = sorted(p.name for p in PACKAGES_DIR.iterdir() if (p / "pyproject.toml").exists())
    coverages = summarise(report, packages)
    for c in coverages:
        shown = "no code yet" if c.percent is None else f"{c.percent:.1f}%"
        print(f"{c.name:<20} {shown}")
    failing = below_floor(coverages)
    for c in failing:
        print(f"{c.name} is below the {FLOOR:.0f}% floor", file=sys.stderr)
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

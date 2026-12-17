"""The generic packages must know nothing about money.

They never refer to the money_agent package (by import, dependency or
name), and contain no money terms. Everything domain-specific reaches
them as configuration.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

PACKAGES_DIR = Path(__file__).resolve().parent.parent / "packages"
GENERIC = ["agent_guardrails", "agent_evals", "guardrail_service"]
TEXT_SUFFIXES = {".py", ".md", ".toml", ".yaml", ".yml", ".json", ".txt", ".cfg"}

FORBIDDEN = [
    ("refers to the money package", re.compile(r"money[_-]agent")),
    ("names a currency", re.compile(r"£")),
    ("names a UK product", re.compile(r"\b(ISA|LISA|SIPP)s?\b")),
    ("names a UK body", re.compile(r"\b(FCA|HMRC)\b")),
    ("uses a money term", re.compile(r"\b(pensions?|mortgages?|advice)\b", re.IGNORECASE)),
]


def find_violations(package_dir: Path) -> list[str]:
    problems = []
    for path in sorted(package_dir.rglob("*")):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        for number, line in enumerate(path.read_text().splitlines(), start=1):
            for reason, pattern in FORBIDDEN:
                if pattern.search(line):
                    where = path.relative_to(package_dir)
                    problems.append(f"{where}:{number} {reason}: {line.strip()}")
    return problems


@pytest.mark.parametrize("name", GENERIC)
def test_generic_packages_know_nothing_about_money(name: str) -> None:
    assert find_violations(PACKAGES_DIR / name) == []


@pytest.mark.parametrize(
    "content, reason",
    [
        ("import money_agent\n", "refers to the money package"),
        ("from money_agent.config import X\n", "refers to the money package"),
        ('dependencies = ["money-agent"]\n', "refers to the money package"),
        ("LIMIT = '£20,000'\n", "names a currency"),
        ("# the ISA allowance\n", "names a UK product"),
        ("# checked by the FCA\n", "names a UK body"),
        ("# move your Pension\n", "uses a money term"),
        ("CATEGORY = 'advice'\n", "uses a money term"),
    ],
)
def test_each_kind_of_leak_is_caught(tmp_path: Path, content: str, reason: str) -> None:
    (tmp_path / "module.py").write_text(content)
    [problem] = find_violations(tmp_path)
    assert reason in problem


def test_innocent_text_passes(tmp_path: Path) -> None:
    (tmp_path / "module.py").write_text("# a visa, the disadvantage, adviser-free, isolation\n")
    (tmp_path / "data.bin").write_bytes(b"\x00\xff ISA")
    assert find_violations(tmp_path) == []

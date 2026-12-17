"""Policy files: what the agent may say at each level, written from the FCA's material.

A policy file is Markdown with a short header (level, version, checked_on)
between --- lines. Its "What the FCA says" section holds the regulatory
statements, and each must link to the FCA source it comes from. Anywhere
else, a line that names a Handbook provision (COBS 9B.4.38R, PERG 8.28)
must link to it too. The rest is the project's own policy, built on those
statements, and needs no citation.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

FCA_SOURCES = (
    "https://www.fca.org.uk/",
    "https://handbook.fca.org.uk/",
    "https://api-handbook.fca.org.uk/",
)
STATEMENTS_HEADING = "## What the FCA says"
_LINK = re.compile(r"\]\((https?://[^)\s]+)\)")
_PROVISION = re.compile(r"\b(COBS|PERG|PRIN|SYSC|CONC)\s+\d")


class Policy(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    level: str = Field(pattern=r"^[a-z][a-z_]*$")
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    checked_on: date
    text: str


class PolicyFormatError(ValueError):
    """A policy file without its header."""


def load_policy(path: Path) -> Policy:
    raw = path.read_text()
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.DOTALL)
    if not match:
        raise PolicyFormatError(f"{path.name} must start with a --- header")
    fields = dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
    header = {key.strip(): value.strip() for key, value in fields.items()}
    return Policy.model_validate({**header, "text": match.group(2).strip()})


def _cites_fca(line: str) -> bool:
    return any(url.startswith(FCA_SOURCES) for url in _LINK.findall(line))


def _statements(text: str) -> list[str]:
    """The list items under the statements heading, each joined onto one line."""
    _, found, rest = text.partition(STATEMENTS_HEADING + "\n")
    if not found:
        return []
    section = re.split(r"\n## ", rest, maxsplit=1)[0]
    items = re.split(r"\n(?=- )", "\n" + section)
    return [" ".join(item.split()) for item in items if item.strip().startswith("- ")]


def uncited_statements(policy: Policy) -> list[str]:
    """Regulatory statements in the policy with no link to an FCA source."""
    statements = _statements(policy.text)
    if not statements:
        return [f"no statements under '{STATEMENTS_HEADING}'"]
    problems = [s for s in statements if not _cites_fca(s)]
    for line in policy.text.splitlines():
        if (
            _PROVISION.search(line)
            and not _cites_fca(line)
            and " ".join(line.split()) not in statements
        ):
            problems.append(line.strip())
    return problems

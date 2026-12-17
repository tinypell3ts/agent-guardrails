"""The committed policy files: one per level, versioned, and every FCA statement cited."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pytest
from money_agent.policy import load_policy, uncited_statements

POLICY_DIR = (
    Path(__file__).resolve().parent.parent
    / "packages/money_agent/src/money_agent/markets/uk/policy"
)
FILES = sorted(POLICY_DIR.glob("*.md"))
LEVELS = {"guidance", "targeted_support"}
SEGMENT_FIELDS = ["Situation", "Including", "Excluding", "Ready-made suggestion"]


def test_each_level_has_a_policy_file() -> None:
    assert {path.stem for path in FILES} == LEVELS


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_each_policy_is_valid_and_cites_the_fca(path: Path) -> None:
    policy = load_policy(path)
    assert policy.level == path.stem
    assert policy.checked_on <= date.today()
    assert uncited_statements(policy) == []


def segments(text: str) -> dict[str, str]:
    """Each '### Segment: id' block under the consumer segments heading, by id."""
    _, _, rest = text.partition("## Consumer segments")
    blocks = re.split(r"^### Segment: ", rest, flags=re.MULTILINE)[1:]
    return {block.split("\n", 1)[0].strip(): block for block in blocks}


def test_targeted_support_defines_segments_each_with_one_suggestion() -> None:
    found = segments(load_policy(POLICY_DIR / "targeted_support.md").text)
    assert found, "targeted support needs at least one consumer segment"
    for name, block in found.items():
        assert re.fullmatch(r"[a-z0-9-]+", name), name
        for field in SEGMENT_FIELDS:
            assert block.count(f"**{field}:**") == 1, f"{name} needs one {field}"


def test_the_guidance_level_defines_no_segments() -> None:
    assert segments(load_policy(POLICY_DIR / "guidance.md").text) == {}

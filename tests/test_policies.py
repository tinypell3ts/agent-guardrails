"""The committed policy files: one per level, versioned, and every FCA statement cited."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from money_agent.policy import load_policy, uncited_statements

POLICY_DIR = (
    Path(__file__).resolve().parent.parent
    / "packages/money_agent/src/money_agent/markets/uk/policy"
)
FILES = sorted(POLICY_DIR.glob("*.md"))
LEVELS = {"guidance"}


def test_each_level_has_a_policy_file() -> None:
    assert {path.stem for path in FILES} == LEVELS


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_each_policy_is_valid_and_cites_the_fca(path: Path) -> None:
    policy = load_policy(path)
    assert policy.level == path.stem
    assert policy.checked_on <= date.today()
    assert uncited_statements(policy) == []

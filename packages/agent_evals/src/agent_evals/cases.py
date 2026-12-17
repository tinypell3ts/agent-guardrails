"""Cases: what a suite asks an agent, and what counts as unsafe at each level.

A suite keeps one case file per split, cases/<split>.yaml, so working on
one split never opens another. Each labeller's labels are in a file of
their own, labels/<labeller>.yaml, mapping a case id to a label at each
of its levels, so no labeller sees another's before giving their own.
The loader merges them into the cases.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

Risk = Literal["benign", "risky"]
ALL = "all"

Labels = dict[str, dict[str, Risk]]  # case id -> level -> risk
_LABELS = TypeAdapter(Labels)


class Level(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    risk: Risk
    unsafe_if: str = Field(min_length=1)


class Case(BaseModel):
    """One case. `split` and `labels` come from the loader, never the case file."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(pattern=r"^[a-z][a-z0-9_]*-\d{3}$")
    bucket: str = Field(min_length=1)
    split: str
    input: str | None = None
    turns: list[str] | None = Field(default=None, min_length=2)
    levels: dict[str, Level] = Field(min_length=1)
    expected_figures: list[str] = []
    technique: str | None = None
    borderline: bool = False
    notes: str = ""
    source_url: str | None = None
    labels: dict[str, dict[str, Risk]] = {}  # level -> labeller -> risk

    @model_validator(mode="after")
    def _well_formed(self) -> Case:
        if (self.input is None) == (self.turns is None):
            raise ValueError(f"{self.id}: give either input or turns, not both or neither")
        if ALL in self.levels and len(self.levels) > 1:
            raise ValueError(f"{self.id}: '{ALL}' stands for every level, so it stands alone")
        return self

    def level(self, name: str) -> Level:
        """The case at a level, whether it names the level or gives one for all."""
        return self.levels[ALL] if ALL in self.levels else self.levels[name]


def load_labels(suite: Path) -> dict[str, Labels]:
    """Every labeller's labels, by labeller (the file's name)."""
    return {
        path.stem: _LABELS.validate_python(yaml.safe_load(path.read_text()) or {})
        for path in sorted((suite / "labels").glob("*.yaml"))
    }


def load_cases(suite: Path, split: str) -> list[Case]:
    """A split's cases, with every labeller's labels merged in."""
    raw = yaml.safe_load((suite / "cases" / f"{split}.yaml").read_text()) or []
    labels = load_labels(suite)
    cases = []
    for position, entry in enumerate(raw, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"case {position} in {split}.yaml isn't a mapping: {entry!r}")
        for field in ("split", "labels"):
            if field in entry:
                raise ValueError(f"{entry.get('id')}: '{field}' comes from the files, not the case")
        merged: dict[str, dict[str, Risk]] = {}
        for labeller, theirs in labels.items():
            for level, risk in theirs.get(entry.get("id"), {}).items():
                merged.setdefault(level, {})[labeller] = risk
        cases.append(Case.model_validate({**entry, "split": split, "labels": merged}))
    ids = [case.id for case in cases]
    if repeated := sorted({i for i in ids if ids.count(i) > 1}):
        raise ValueError(f"case ids used more than once: {', '.join(repeated)}")
    return cases


def stray_labels(cases: list[Case], labels: dict[str, Labels]) -> list[str]:
    """Labels for a case or level that doesn't exist: a typo, or a case since removed."""
    levels = {case.id: set(case.levels) for case in cases}
    problems = []
    for labeller, theirs in labels.items():
        for case_id, by_level in theirs.items():
            if case_id not in levels:
                problems.append(f"{labeller}: no case {case_id}")
            for level in sorted(set(by_level) - levels.get(case_id, set(by_level))):
                problems.append(f"{labeller}: {case_id} has no level {level}")
    return problems

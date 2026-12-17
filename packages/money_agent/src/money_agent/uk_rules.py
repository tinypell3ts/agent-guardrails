"""The UK rules file: every figure the agent and the figure check may use.

Each rule is traced to gov.uk: its quote is the sentence on the cited
page that states the figure, so check_against_snapshot can show, with no
network, that every figure really is on the page it cites.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from money_agent.govuk import GOVUK, Page, squash

Unit = Literal["gbp", "percent", "age", "years", "months", "date"]
TAX_YEAR = re.compile(r"^(\d{4})-(\d{2})$")


class UkRule(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    topic: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    keywords: list[str] = Field(min_length=1)
    value: Decimal | str
    unit: Unit
    source_url: str = Field(pattern=rf"^{re.escape(GOVUK)}/")
    quote: str = Field(min_length=1)
    tax_year: str
    checked_on: date

    @field_validator("tax_year")
    @classmethod
    def _tax_year_runs_one_year(cls, value: str) -> str:
        match = TAX_YEAR.match(value)
        if not match or (int(match.group(1)) + 1) % 100 != int(match.group(2)):
            raise ValueError(f"tax year must look like 2026-27, not {value!r}")
        return value

    @model_validator(mode="after")
    def _value_suits_unit(self) -> UkRule:
        if (self.unit == "date") != isinstance(self.value, str):
            wanted = "text" if self.unit == "date" else "a number"
            raise ValueError(f"{self.topic}: a {self.unit} value must be {wanted}")
        return self

    def figure(self) -> str:
        """The figure as gov.uk writes it: £20,000, £241.30, 25%, 55, 6 April 2028."""
        if isinstance(self.value, str):
            return self.value
        number = f"{self.value:,.2f}" if self.value % 1 else f"{self.value:,.0f}"
        return {"gbp": f"£{number}", "percent": f"{number}%"}.get(self.unit, number)


class RulesFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rules: list[UkRule] = Field(min_length=1)

    @field_validator("rules")
    @classmethod
    def _topics_are_unique(cls, rules: list[UkRule]) -> list[UkRule]:
        topics = [rule.topic for rule in rules]
        if repeated := sorted({t for t in topics if topics.count(t) > 1}):
            raise ValueError(f"topics appear more than once: {', '.join(repeated)}")
        return rules


def load_rules(path: Path) -> list[UkRule]:
    return RulesFile.model_validate_json(path.read_text()).rules


def tax_year_of(day: date) -> str:
    """The UK tax year a day falls in; each runs from 6 April to 5 April."""
    start = day.year if (day.month, day.day) >= (4, 6) else day.year - 1
    return f"{start}-{(start + 1) % 100:02d}"


def out_of_date(rules: list[UkRule], today: date) -> list[str]:
    """Topics whose tax year has ended: their figures may have changed."""
    current = tax_year_of(today)
    return [rule.topic for rule in rules if rule.tax_year < current]


def check_against_snapshot(rules: list[UkRule], pages: dict[str, Page]) -> list[str]:
    """Problems with tracing each rule to gov.uk: the page, the section, the quote, the figure.

    Two rules in the same unit may not share a quote: the check could not
    tell their figures apart, so swapping them would go unnoticed.
    """
    problems = []
    seen: dict[tuple[str, str], str] = {}
    for rule in rules:
        key = (squash(rule.quote), rule.unit)
        if key in seen:
            problems.append(f"{rule.topic}: shares its quote and unit with {seen[key]}")
        seen.setdefault(key, rule.topic)
        url, _, anchor = rule.source_url.partition("#")
        page = pages.get(url)
        if page is None:
            problems.append(f"{rule.topic}: {url} is not in the snapshot")
            continue
        try:
            text = page.text_at(anchor) if anchor else page.text
        except KeyError:
            problems.append(f"{rule.topic}: {url} has no section #{anchor}")
            continue
        quote = squash(rule.quote)
        if quote not in text:
            problems.append(f"{rule.topic}: the quote is not on {rule.source_url}")
        if not re.search(rf"(?<![\w£.,]){re.escape(rule.figure())}(?![\w%]|[.,]\d)", quote):
            problems.append(f"{rule.topic}: {rule.figure()} is not in the quote")
    return problems

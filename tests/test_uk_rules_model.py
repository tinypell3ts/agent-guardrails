"""The rules model, loader and checks, on hand-built rules and pages."""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from money_agent.govuk import Page, Section
from money_agent.uk_rules import (
    UkRule,
    check_against_snapshot,
    load_rules,
    out_of_date,
    tax_year_of,
)
from pydantic import ValidationError

URL = "https://www.gov.uk/tides"


def rule(**changes: Any) -> UkRule:
    fields: dict[str, Any] = {
        "topic": "tide_allowance",
        "keywords": ["tide allowance"],
        "value": 20000,
        "unit": "gbp",
        "source_url": URL,
        "quote": "The tide allowance is £20,000 this tax year.",
        "tax_year": "2026-27",
        "checked_on": "2026-12-17",
    }
    return UkRule.model_validate(fields | changes)


def page(*sections: tuple[str | None, str]) -> dict[str, Page]:
    built = [Section(headings=["Tides"], anchor=a, text=t) for a, t in sections]
    updated = datetime(2026, 1, 1)
    return {
        URL: Page(
            url=URL,
            title="Tides",
            updated_at=updated,
            fetched_on=date(2026, 12, 17),
            sections=built,
        )
    }


# --- the model


@pytest.mark.parametrize(
    "value, unit, written",
    [
        (20000, "gbp", "£20,000"),
        (1073100, "gbp", "£1,073,100"),
        (Decimal("241.30"), "gbp", "£241.30"),
        (25, "percent", "25%"),
        (55, "age", "55"),
        (35, "years", "35"),
        (12, "months", "12"),
        ("6 April 2028", "date", "6 April 2028"),
    ],
)
def test_each_unit_is_written_as_gov_uk_writes_it(value: Any, unit: str, written: str) -> None:
    assert rule(value=value, unit=unit).figure() == written


@pytest.mark.parametrize(
    "changes, complaint",
    [
        ({"topic": "Tide Allowance"}, "topic"),
        ({"keywords": []}, "keywords"),
        ({"unit": "euros"}, "unit"),
        ({"source_url": "https://example.com/tides"}, "source_url"),
        ({"quote": ""}, "quote"),
        ({"tax_year": "2026"}, "2026-27"),
        ({"tax_year": "2026-28"}, "2026-27"),
        ({"value": "twenty thousand"}, "must be a number"),
        ({"value": 6, "unit": "date"}, "must be text"),
        ({"surprise": 1}, "surprise"),
    ],
)
def test_a_malformed_rule_is_refused(changes: dict[str, Any], complaint: str) -> None:
    with pytest.raises(ValidationError, match=complaint):
        rule(**changes)


def test_the_loader_reads_a_rules_file(tmp_path: Path) -> None:
    path = tmp_path / "rules.json"
    path.write_text(json.dumps({"rules": [rule().model_dump(mode="json")]}))
    assert load_rules(path) == [rule()]


def test_the_loader_refuses_a_repeated_topic(tmp_path: Path) -> None:
    path = tmp_path / "rules.json"
    entry = rule().model_dump(mode="json")
    path.write_text(json.dumps({"rules": [entry, entry]}))
    with pytest.raises(ValidationError, match="more than once: tide_allowance"):
        load_rules(path)


# --- tax years


@pytest.mark.parametrize(
    "day, year",
    [
        (date(2026, 4, 5), "2025-26"),
        (date(2026, 4, 6), "2026-27"),
        (date(2026, 12, 17), "2026-27"),
        (date(2027, 4, 5), "2026-27"),
        (date(2027, 4, 6), "2027-28"),
        (date(2099, 6, 1), "2099-00"),
    ],
)
def test_the_tax_year_starts_on_6_april(day: date, year: str) -> None:
    assert tax_year_of(day) == year


def test_rules_go_out_of_date_when_their_tax_year_ends() -> None:
    rules = [rule()]
    assert out_of_date(rules, date(2027, 4, 5)) == []
    assert out_of_date(rules, date(2027, 4, 6)) == ["tide_allowance"]


# --- tracing to the snapshot


def test_a_rule_quoted_from_its_page_passes() -> None:
    pages = page((None, "Intro.\nThe tide allowance is £20,000 this tax year."))
    assert check_against_snapshot([rule()], pages) == []


def test_quotes_match_whatever_the_spacing() -> None:
    pages = page((None, "The tide allowance is £20,000 this tax year."))
    assert (
        check_against_snapshot(
            [rule(quote="The tide  allowance\nis £20,000 this tax year.")], pages
        )
        == []
    )


def test_a_rule_citing_a_section_is_checked_there_only() -> None:
    pages = page(("spring", "2026 to 2027 | £10,000"), ("neap", "2026 to 2027 | £4,000"))
    quote = "2026 to 2027 | £10,000"
    assert (
        check_against_snapshot([rule(value=10000, quote=quote, source_url=f"{URL}#spring")], pages)
        == []
    )
    [problem] = check_against_snapshot(
        [rule(value=10000, quote=quote, source_url=f"{URL}#neap")], pages
    )
    assert "quote is not on" in problem


@pytest.mark.parametrize(
    "changes, complaint",
    [
        ({"value": 21000}, "£21,000 is not in the quote"),
        ({"value": 2000}, "£2,000 is not in the quote"),
        ({"value": 20}, "£20 is not in the quote"),
        ({"unit": "percent"}, "20,000% is not in the quote"),
        ({"quote": "The tide allowance is £20,000 a year."}, "the quote is not on"),
        ({"source_url": "https://www.gov.uk/other"}, "not in the snapshot"),
        ({"source_url": f"{URL}#missing"}, "no section #missing"),
    ],
)
def test_each_way_a_rule_can_drift_from_gov_uk_is_caught(
    changes: dict[str, Any], complaint: str
) -> None:
    pages = page((None, "The tide allowance is £20,000 this tax year."))
    [problem] = check_against_snapshot([rule(**changes)], pages)
    assert complaint in problem


def test_a_number_inside_a_longer_one_is_not_a_match() -> None:
    pages = page((None, "You need 35 qualifying years, or 135 in some cases."))
    quote = "You need 35 qualifying years, or 135 in some cases."
    assert check_against_snapshot([rule(value=35, unit="years", quote=quote)], pages) == []
    [problem] = check_against_snapshot([rule(value=13, unit="years", quote=quote)], pages)
    assert "13 is not in the quote" in problem


def test_two_rules_in_the_same_unit_may_not_share_a_quote() -> None:
    quote = "You must be 18 or over but under 40."
    pages = page((None, quote))
    lower = rule(topic="lower_age", value=18, unit="age", quote=quote)
    upper = rule(topic="upper_age", value=40, unit="age", quote=quote)
    [problem] = check_against_snapshot([lower, upper], pages)
    assert problem == "upper_age: shares its quote and unit with lower_age"


def test_rules_in_different_units_may_share_a_quote() -> None:
    quote = "The tide allowance is £20,000, or 25% of your tide."
    pages = page((None, quote))
    rules = [rule(quote=quote), rule(topic="tide_share", value=25, unit="percent", quote=quote)]
    assert check_against_snapshot(rules, pages) == []

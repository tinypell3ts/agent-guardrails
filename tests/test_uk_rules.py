"""The committed rules file: valid, current, and traced to the gov.uk snapshot."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from money_agent.govuk import load_snapshot
from money_agent.uk_rules import check_against_snapshot, load_rules, out_of_date, tax_year_of

DATA = Path(__file__).resolve().parent.parent / "data" / "uk"
RULES = load_rules(DATA / "rules.json")


def test_every_rule_is_on_the_gov_uk_page_it_cites() -> None:
    assert check_against_snapshot(RULES, load_snapshot(DATA / "govuk")) == []


def test_no_rule_is_from_a_tax_year_that_has_ended() -> None:
    # Fails on purpose from 6 April each year until the rules are re-checked.
    assert out_of_date(RULES, date.today()) == []


def test_each_rule_was_checked_in_its_own_tax_year_and_not_in_the_future() -> None:
    for rule in RULES:
        assert rule.checked_on <= date.today(), rule.topic
        assert tax_year_of(rule.checked_on) == rule.tax_year, rule.topic


def test_every_planned_area_has_its_figures() -> None:
    topics = {rule.topic for rule in RULES}
    expected = {
        "isa_annual_allowance",
        "lifetime_isa_annual_limit",
        "lifetime_isa_bonus_rate",
        "lifetime_isa_property_price_limit",
        "lifetime_isa_first_home_wait",
        "junior_isa_annual_limit",
        "pension_annual_allowance",
        "tapered_annual_allowance_minimum",
        "money_purchase_annual_allowance",
        "pension_carry_forward_years",
        "lump_sum_allowance",
        "lump_sum_and_death_benefit_allowance",
        "normal_minimum_pension_age",
        "normal_minimum_pension_age_from_2028",
        "full_new_state_pension_weekly",
        "state_pension_qualifying_years_full",
        "state_pension_age_after_rise",
        "personal_allowance",
        "personal_allowance_taper_threshold",
        "income_tax_basic_rate",
        "personal_savings_allowance_basic_rate",
        "starting_rate_for_savings",
        "dividend_allowance",
        "capital_gains_tax_allowance",
    }
    assert expected <= topics, f"missing: {sorted(expected - topics)}"

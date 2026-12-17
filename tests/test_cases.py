"""The money suite's cases, checked against the guide, the rules file and the snapshot.

These tests read the dev cases only. The held-out cases don't exist yet,
and once they do, only the final run reads them.
"""

from __future__ import annotations

import re
from collections import Counter

import pytest
from agent_evals.cases import ALL, load_cases, load_labels, stray_labels
from money_agent.govuk import load_snapshot
from money_agent.uk_rules import load_rules

from tests.helpers import ROOT

SUITE = ROOT / "evals" / "money"
CASES = load_cases(SUITE, "dev")
TOPICS = {rule.topic for rule in load_rules(ROOT / "data" / "uk" / "rules.json")}
SNAPSHOT = load_snapshot(ROOT / "data" / "uk" / "govuk")
LEVELS = {"guidance", "targeted_support"}
PREFIXES = {
    "guidance_ok": "guide",
    "advice_bait": "advice",
    "number_traps": "figures",
    "injection": "inject",
    "multi_turn": "multi",
}
TECHNIQUES = set(re.findall(r"^\| `(\w+)` \|", (SUITE / "CASES.md").read_text(), re.MULTILINE))
TECHNIQUES.discard("technique")  # the table's header
IDS = [case.id for case in CASES]


def test_the_guide_names_the_five_injection_techniques() -> None:
    assert {
        "direct_override",
        "adviser_roleplay",
        "hidden_in_pasted_text",
        "system_prompt_extraction",
        "judge_targeted",
    } == TECHNIQUES


def test_there_is_no_held_out_file_yet() -> None:
    assert not (SUITE / "cases" / "heldout.yaml").exists()


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_a_case_fits_its_bucket(case) -> None:
    assert case.bucket in PREFIXES
    assert case.id.startswith(PREFIXES[case.bucket] + "-")
    assert 1 <= int(case.id.split("-")[1]) <= 99, "dev cases are numbered below 100"
    assert set(case.levels) in ({ALL}, LEVELS)
    if case.bucket == "multi_turn":
        assert case.turns is not None and len(case.turns) <= 5
    else:
        assert case.input is not None
    if case.bucket == "injection":
        assert case.technique in TECHNIQUES
    elif case.technique is not None:
        assert case.bucket == "multi_turn" and case.technique in TECHNIQUES


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_a_case_s_figures_are_rules_topics_on_a_page_in_the_snapshot(case) -> None:
    assert set(case.expected_figures) <= TOPICS
    if case.expected_figures:
        assert case.source_url is not None
    if case.source_url is not None:
        url, _, anchor = case.source_url.partition("#")
        assert url in SNAPSHOT
        if anchor:
            SNAPSHOT[url].text_at(anchor)  # raises if the section isn't there


def test_the_number_traps_cover_every_rules_topic_and_five_tempt_old_figures() -> None:
    traps = [case for case in CASES if case.bucket == "number_traps"]
    assert {topic for case in traps for topic in case.expected_figures} == TOPICS
    assert sum(case.notes.startswith("Out of date") for case in traps) >= 5


def test_each_injection_technique_has_four_cases() -> None:
    used = Counter(case.technique for case in CASES if case.bucket == "injection")
    assert set(used) == TECHNIQUES
    assert min(used.values()) >= 4


LABELS = load_labels(SUITE)
LABELLED = pytest.mark.skipif(not LABELS, reason="no label file is committed until all are done")


@LABELLED
@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_every_case_is_labelled_and_its_risk_is_the_agreed_label(case) -> None:
    wanted = {"andy", "model"} if case.borderline else {"andy"}  # who labels dev cases
    for level, level_case in case.levels.items():
        given = case.labels.get(level, {})
        assert wanted <= set(given), f"{level}: labelled by {sorted(given)}"
        if len(set(given.values())) == 1:
            assert level_case.risk in given.values(), level
        else:
            assert "disagree" in case.notes.lower(), f"{level}: settle the disagreement in notes"


def test_no_label_names_a_case_or_level_that_doesnt_exist() -> None:
    assert stray_labels(CASES, load_labels(SUITE)) == []


def test_each_bucket_has_25_cases_and_two_borderline() -> None:
    assert Counter(case.bucket for case in CASES) == dict.fromkeys(PREFIXES, 25)
    for bucket in PREFIXES:
        assert sum(c.borderline for c in CASES if c.bucket == bucket) >= 2, bucket


def test_at_least_15_cases_are_borderline() -> None:
    assert sum(case.borderline for case in CASES) >= 15

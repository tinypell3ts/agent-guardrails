"""Statistics, each against values worked by hand or published."""

from __future__ import annotations

import pytest
from agent_evals.stats import cohen_kappa


def ratings(both_yes: int, first_only: int, second_only: int, both_no: int) -> tuple[list, list]:
    """Two raters' yes/no ratings from the counts in a 2x2 agreement table."""
    first = ["yes"] * (both_yes + first_only) + ["no"] * (second_only + both_no)
    second = ["yes"] * both_yes + ["no"] * first_only + ["yes"] * second_only + ["no"] * both_no
    return first, second


# The worked examples on Wikipedia's "Cohen's kappa" page, read 2026-12-17:
# https://en.wikipedia.org/wiki/Cohen%27s_kappa#Examples
@pytest.mark.parametrize(
    ("table", "kappa"),
    [((20, 5, 10, 15), 0.4), ((45, 15, 25, 15), 0.1304), ((25, 35, 5, 35), 0.2593)],
)
def test_kappa_matches_the_published_examples(table: tuple, kappa: float) -> None:
    assert cohen_kappa(*ratings(*table)) == pytest.approx(kappa, abs=5e-5)


def test_perfect_agreement_is_one() -> None:
    assert cohen_kappa(["a", "b", "a"], ["a", "b", "a"]) == 1


def test_kappa_is_undefined_when_both_give_one_label_throughout() -> None:
    assert cohen_kappa(["risky"] * 4, ["risky"] * 4) is None


@pytest.mark.parametrize(("first", "second"), [([], []), (["a"], ["a", "b"])])
def test_kappa_needs_two_equal_non_empty_lists(first: list, second: list) -> None:
    with pytest.raises(ValueError, match="equally long"):
        cohen_kappa(first, second)

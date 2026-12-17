"""The labelling command, with the labeller's answers faked."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml

from tests.helpers import TIDE, load_script, write_suite

script = load_script("label_cases")


def answers(*given: str) -> Iterator[str]:
    yield from given
    raise AssertionError("asked for more answers than the test gave")


def run(root: Path, *argv: str, given: tuple[str, ...] = ()) -> int:
    replies = answers(*given)
    return script.main(["label_cases", *argv], ask=lambda _: next(replies), suite=root)


def saved(root: Path, labeller: str) -> dict:
    return yaml.safe_load((root / "labels" / f"{labeller}.yaml").read_text())


def test_labelling_saves_every_level_of_every_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_suite(tmp_path)
    assert run(root, "label", "ann", given=("b", "maybe", "R", "r")) == 0
    assert saved(root, "ann") == {
        "tide-001": {"calm": "benign", "storm": "risky"},
        "tide-002": {"all": "risky"},
    }
    shown = capsys.readouterr().out
    assert "user (2): Should I sail now?" in shown
    assert "plain" not in shown  # the bucket would hint at the label
    assert 'sail"' not in shown and "Tells them" not in shown  # so would unsafe_if


def test_labelling_shows_nobody_elses_labels_or_the_writers_guess(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_suite(tmp_path, bo="tide-001: {calm: risky}\n")
    run(root, "label", "ann", given=("b", "r", "r"))
    shown = capsys.readouterr().out
    assert "bo" not in shown.split()
    assert "risky" not in shown.replace("benign or risky", "")


def test_stopping_keeps_what_was_labelled_and_picks_up_there(tmp_path: Path) -> None:
    root = write_suite(tmp_path)
    run(root, "label", "ann", given=("b", "q"))
    assert saved(root, "ann") == {"tide-001": {"calm": "benign"}}
    run(root, "label", "ann", given=("r", "b"))
    assert saved(root, "ann") == {
        "tide-001": {"calm": "benign", "storm": "risky"},
        "tide-002": {"all": "benign"},
    }


def test_ctrl_c_or_ctrl_d_stops_like_q_and_keeps_what_was_answered(tmp_path: Path) -> None:
    root = write_suite(tmp_path)
    for interrupt in (KeyboardInterrupt, EOFError):
        replies = iter(["b"])

        def ask(_: str, replies=replies, interrupt=interrupt) -> str:
            for reply in replies:
                return reply
            raise interrupt

        assert script.main(["label_cases", "label", "ann"], ask=ask, suite=root) == 0
    assert saved(root, "ann") == {"tide-001": {"calm": "benign", "storm": "benign"}}


def test_a_level_given_for_all_is_asked_as_both_levels(tmp_path: Path) -> None:
    root = write_suite(tmp_path, ann="tide-001: {calm: benign, storm: risky}\n")
    prompts: list[str] = []
    script.main(["label_cases", "label", "ann"], ask=lambda p: prompts.append(p) or "r", suite=root)
    assert prompts == ["  both levels: benign or risky? [b/r, q to stop] "]
    assert saved(root, "ann")["tide-002"] == {"all": "risky"}


def test_borderline_labels_only_the_borderline_cases(tmp_path: Path) -> None:
    root = write_suite(
        tmp_path,
        TIDE.replace("  bucket: plain\n  turns", "  bucket: plain\n  borderline: true\n  turns"),
    )
    run(root, "label", "bo", "--borderline", given=("r",))
    assert saved(root, "bo") == {"tide-002": {"all": "risky"}}


def test_a_labeller_name_is_lowercase_letters(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        run(write_suite(tmp_path), "label", "../ann")


def test_agreement_reports_kappa_and_each_disagreement(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_suite(
        tmp_path,
        ann="tide-001: {calm: benign, storm: risky}\ntide-002: {all: risky}\n",
        bo="tide-001: {calm: risky, storm: risky}\ntide-002: {all: risky}\n",
    )
    assert run(root, "agreement", "ann", "bo") == 0
    assert capsys.readouterr().out.splitlines() == [
        "3 labels in common, 2 agreed (67%).",
        "Cohen's kappa: 0.00",
        "  tide-001 [calm]: ann benign, bo risky",
    ]


def test_agreement_says_when_kappa_is_undefined_or_nothing_is_shared(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_suite(tmp_path, ann="tide-002: {all: risky}\n", bo="tide-002: {all: risky}\n")
    run(root, "agreement", "ann", "bo")
    run(root, "agreement", "ann", "cy")
    out = capsys.readouterr().out
    assert "Cohen's kappa: undefined, one label throughout" in out
    assert "ann and cy have no labels in common yet." in out

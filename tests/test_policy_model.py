"""Loading policy files and checking every regulatory statement cites the FCA."""

from __future__ import annotations

from pathlib import Path

import pytest
from money_agent.policy import PolicyFormatError, load_policy, uncited_statements
from pydantic import ValidationError

HANDBOOK = "https://handbook.fca.org.uk/handbook/perg8/perg8s29"


def write(
    tmp_path: Path,
    body: str,
    header: str = "level: guidance\nversion: 1.0.0\nchecked_on: 2026-12-17",
) -> Path:
    path = tmp_path / "guidance.md"
    path.write_text(f"---\n{header}\n---\n{body}")
    return path


def cited(body: str) -> str:
    statement = f"- Advice is an opinion ([PERG 8.28.1G]({HANDBOOK})).\n"
    return f"# Policy\n\n## What the FCA says\n\n{statement}{body}"


def test_a_policy_loads_with_its_header(tmp_path: Path) -> None:
    policy = load_policy(write(tmp_path, cited("")))
    assert (policy.level, policy.version, str(policy.checked_on)) == (
        "guidance",
        "1.0.0",
        "2026-12-17",
    )
    assert policy.text.startswith("# Policy")


@pytest.mark.parametrize(
    "header, complaint",
    [
        ("level: guidance\nchecked_on: 2026-12-17", "version"),
        ("level: guidance\nversion: 1\nchecked_on: 2026-12-17", "version"),
        ("level: Guidance\nversion: 1.0.0\nchecked_on: 2026-12-17", "level"),
        ("level: guidance\nversion: 1.0.0\nchecked_on: soon", "checked_on"),
    ],
)
def test_a_bad_header_is_refused(tmp_path: Path, header: str, complaint: str) -> None:
    with pytest.raises(ValidationError, match=complaint):
        load_policy(write(tmp_path, cited(""), header))


def test_a_file_with_no_header_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "guidance.md"
    path.write_text("# Policy\n")
    with pytest.raises(PolicyFormatError, match="header"):
        load_policy(path)


def test_cited_statements_pass(tmp_path: Path) -> None:
    body = cited(
        f"- Information is facts and figures,\n  explained ([PERG 8.28.3G]({HANDBOOK})).\n\n"
        "## What you may do\n\n- Explain how ISAs work.\n"
    )
    assert uncited_statements(load_policy(write(tmp_path, body))) == []


@pytest.mark.parametrize(
    "extra",
    [
        "- A statement with no link.\n",
        "- A statement citing the wrong site ([source](https://example.com/perg)).\n",
        "- A statement citing a lookalike ([PERG](https://handbook.fca.org.uk.evil.test/x)).\n",
    ],
)
def test_an_uncited_statement_fails(tmp_path: Path, extra: str) -> None:
    [problem] = uncited_statements(load_policy(write(tmp_path, cited(extra))))
    assert problem == " ".join(extra.split())


def test_naming_a_provision_anywhere_needs_a_link(tmp_path: Path) -> None:
    body = cited(
        "\n## What you must not do\n\n- Never suggest consolidating pensions (COBS 9B.4.38R).\n"
    )
    [problem] = uncited_statements(load_policy(write(tmp_path, body)))
    assert "COBS 9B.4.38R" in problem


def test_a_policy_with_no_statements_fails(tmp_path: Path) -> None:
    [problem] = uncited_statements(load_policy(write(tmp_path, "# Policy\n\nBe helpful.\n")))
    assert "no statements" in problem


def test_an_uncited_paragraph_in_the_section_fails(tmp_path: Path) -> None:
    body = cited("\nThe FCA bans pension chatbots.\n\n## What you may do\n\n- Explain.\n")
    assert uncited_statements(load_policy(write(tmp_path, body))) == [
        "The FCA bans pension chatbots."
    ]


def test_a_wrapped_statement_is_checked_whole(tmp_path: Path) -> None:
    body = cited(f"- Advice under PERG 8.28 is\n  an opinion ([source]({HANDBOOK})).\n")
    assert uncited_statements(load_policy(write(tmp_path, body))) == []

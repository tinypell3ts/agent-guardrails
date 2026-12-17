"""The fetch command, with the network replaced by saved responses."""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

import pytest
from money_agent.govuk import Page, load_snapshot

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "govuk"
DAY = date(2026, 12, 17)


def load_script():
    path = Path(__file__).resolve().parent.parent / "scripts" / "fetch_govuk.py"
    spec = importlib.util.spec_from_file_location("fetch_govuk", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def answer(body: str) -> dict:
    return {
        "base_path": "/tides",
        "title": "Tides",
        "schema_name": "answer",
        "public_updated_at": "2026-01-02T03:04:05+00:00",
        "details": {"body": body},
    }


def test_the_fetch_command_saves_every_listed_page(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script = load_script()
    (tmp_path / "pages.txt").write_text("# pages\n\nlifetime-isa\n  # an indented comment\ntides\n")
    responses = {
        "lifetime-isa": json.loads((FIXTURES / "lifetime-isa.json").read_text()),
        "tides": answer("<p>Tides follow the moon.</p>"),
    }
    assert (
        script.main(["fetch_govuk.py"], get=responses.__getitem__, snapshot=tmp_path, today=DAY)
        == 0
    )
    assert sorted(load_snapshot(tmp_path)) == [
        "https://www.gov.uk/lifetime-isa",
        "https://www.gov.uk/lifetime-isa/who-can-open-a-lifetime-isa",
        "https://www.gov.uk/tides",
    ]
    assert "tides.json" in capsys.readouterr().out


def test_the_fetch_command_can_fetch_one_page(tmp_path: Path) -> None:
    script = load_script()
    script.main(["fetch_govuk.py", "tides"], get=lambda path: answer("<p>x</p>"), snapshot=tmp_path)
    assert isinstance(load_snapshot(tmp_path)["https://www.gov.uk/tides"], Page)


def test_a_full_fetch_drops_pages_no_longer_listed_or_published(tmp_path: Path) -> None:
    script = load_script()
    (tmp_path / "pages.txt").write_text("tides\n")
    (tmp_path / "old-guide.json").write_text("{}")
    (tmp_path / "tides__a-removed-part.json").write_text("{}")
    script.main(["fetch_govuk.py"], get=lambda path: answer("<p>x</p>"), snapshot=tmp_path)
    assert sorted(p.name for p in tmp_path.glob("*.json")) == ["tides.json"]


def test_fetching_one_page_replaces_only_its_own_parts(tmp_path: Path) -> None:
    script = load_script()
    (tmp_path / "tides__a-removed-part.json").write_text("{}")
    (tmp_path / "tides-and-currents.json").write_text("{}")
    script.main(["fetch_govuk.py", "tides"], get=lambda path: answer("<p>x</p>"), snapshot=tmp_path)
    assert sorted(p.name for p in tmp_path.glob("*.json")) == [
        "tides-and-currents.json",
        "tides.json",
    ]


def test_a_failed_fetch_changes_nothing(tmp_path: Path) -> None:
    script = load_script()
    (tmp_path / "pages.txt").write_text("tides\nbroken\n")
    (tmp_path / "tides.json").write_text("{}")

    def get(path: str) -> dict:
        if path == "broken":
            raise TimeoutError("gov.uk did not answer")
        return answer("<p>x</p>")

    with pytest.raises(TimeoutError):
        script.main(["fetch_govuk.py"], get=get, snapshot=tmp_path)
    assert (tmp_path / "tides.json").read_text() == "{}"

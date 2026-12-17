"""Reading gov.uk pages from the Content API into the snapshot, and loading it back."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from money_agent.govuk import (
    UnsupportedPageError,
    file_name,
    load_snapshot,
    pages_from_content,
    save,
    sections_from_html,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "govuk"
DAY = date(2026, 12, 17)


def answer(body: str, title: str = "Tides", base_path: str = "/tides") -> dict:
    return {
        "base_path": base_path,
        "title": title,
        "schema_name": "answer",
        "public_updated_at": "2026-01-02T03:04:05+00:00",
        "details": {"body": body},
    }


# --- parsing HTML into sections


def test_a_heading_starts_a_new_section() -> None:
    html = "<p>Intro.</p><h2>High tide</h2><p>Twice a day.</p><h3>Spring tides</h3><p>Bigger.</p>"
    sections = sections_from_html(html, "Tides")
    assert [(s.headings, s.text) for s in sections] == [
        (["Tides"], "Intro."),
        (["Tides", "High tide"], "Twice a day."),
        (["Tides", "High tide", "Spring tides"], "Bigger."),
    ]


def test_each_section_records_its_headings_anchor() -> None:
    html = "<p>Intro.</p><h2 id='high'>High tide</h2><p>x</p><h3>No id</h3><p>y</p>"
    assert [s.anchor for s in sections_from_html(html, "T")] == [None, "high", None]


def test_text_at_an_anchor_includes_the_sections_under_it() -> None:
    html = "<h2 id='a'>A</h2><p>a</p><h3 id='a1'>A1</h3><p>a1</p><h2 id='b'>B</h2><p>b</p>"
    [page] = pages_from_content(answer(html), DAY)
    assert page.text_at("a") == "a\na1"
    assert page.text_at("a1") == "a1"
    assert page.text_at("b") == "b"
    with pytest.raises(KeyError, match="#c"):
        page.text_at("c")


def test_a_heading_straight_before_a_subheading_keeps_its_anchor() -> None:
    html = (
        "<h2 id='rates'>Rates</h2><h3 id='basic'>Basic</h3><p>20%</p><h2 id='end'>End</h2><p>x</p>"
    )
    [page] = pages_from_content(answer(html), DAY)
    assert [s.anchor for s in page.sections] == ["rates", "basic", "end"]
    assert page.text_at("rates") == "20%"
    assert page.text == "20%\nx"


def test_a_new_h2_replaces_the_h3_under_the_old_one() -> None:
    html = "<h2>A</h2><h3>A1</h3><p>x</p><h2>B</h2><p>y</p>"
    assert [s.headings for s in sections_from_html(html, "T")] == [["T", "A", "A1"], ["T", "B"]]


def test_text_reads_as_a_person_sees_it() -> None:
    html = (
        "<p>You can put in up to\n  £4,000 a year, <abbr title='x'>ISA</abbr> rules &amp; all.</p>"
        "<ul><li>first <a href='/a'>link</a></li><li>second</li></ul>"
        "<div role='note'><p>A note.</p></div><svg><path>drawing</path></svg>"
    )
    [section] = sections_from_html(html, "T")
    assert (
        section.text
        == "You can put in up to £4,000 a year, ISA rules & all.\n- first link\n- second\nA note."
    )


def test_a_line_break_keeps_the_words_apart() -> None:
    [section] = sections_from_html("<p>0800 023 4567<br>Monday to Friday<br/>9am</p>", "T")
    assert section.text == "0800 023 4567 Monday to Friday 9am"


def test_a_table_row_becomes_one_line() -> None:
    html = (
        "<table><thead><tr><th>Band</th><th>Rate</th></tr></thead>"
        "<tbody><tr><th>Basic rate</th><td>20%</td></tr><tr><td></td><td></td></tr></tbody></table>"
    )
    [section] = sections_from_html(html, "T")
    assert section.text == "Band | Rate\nBasic rate | 20%"


def test_paragraphs_inside_a_cell_stay_in_the_row() -> None:
    html = "<table><tr><td><p>Lifetime ISA</p></td><td><p>£4,000</p></td></tr></table>"
    [section] = sections_from_html(html, "T")
    assert section.text == "Lifetime ISA | £4,000"


def test_empty_sections_are_dropped() -> None:
    assert sections_from_html("<h2>Nothing here</h2>", "T") == []


# --- pages from API responses


def test_each_guide_part_is_a_page_with_its_own_url() -> None:
    content = json.loads((FIXTURES / "lifetime-isa.json").read_text())
    pages = pages_from_content(content, DAY)
    assert [p.url for p in pages] == [
        "https://www.gov.uk/lifetime-isa",
        "https://www.gov.uk/lifetime-isa/who-can-open-a-lifetime-isa",
    ]
    assert pages[0].title == "Lifetime ISA: Overview"
    assert pages[0].fetched_on == DAY
    assert pages[0].updated_at.isoformat() == "2024-11-08T16:28:27+00:00"
    assert "You can put in up to £4,000 each year, until you’re 50." in pages[0].text


def test_parsing_the_same_response_gives_the_same_bytes() -> None:
    content = json.loads((FIXTURES / "lifetime-isa.json").read_text())
    first = [p.model_dump_json() for p in pages_from_content(content, DAY)]
    second = [p.model_dump_json() for p in pages_from_content(json.loads(json.dumps(content)), DAY)]
    assert first == second


def test_a_page_with_a_body_is_one_page() -> None:
    [page] = pages_from_content(answer("<p>Tides follow the moon.</p>"), DAY)
    assert page.url == "https://www.gov.uk/tides"
    assert page.text == "Tides follow the moon."


def test_a_page_with_neither_body_nor_parts_is_refused() -> None:
    content = answer("")
    with pytest.raises(UnsupportedPageError, match="/tides"):
        pages_from_content(content, DAY)


# --- saving and loading


def test_file_names_follow_the_url_path() -> None:
    assert file_name("https://www.gov.uk/lifetime-isa") == "lifetime-isa.json"
    assert file_name("https://www.gov.uk/tax-on-your-private-pension/annual-allowance") == (
        "tax-on-your-private-pension__annual-allowance.json"
    )


def test_a_saved_page_loads_back_unchanged(tmp_path: Path) -> None:
    [page] = pages_from_content(answer("<p>Tides follow the moon.</p>"), DAY)
    save(page, tmp_path)
    assert load_snapshot(tmp_path) == {page.url: page}


def test_a_broken_snapshot_file_fails_to_load(tmp_path: Path) -> None:
    (tmp_path / "bad.json").write_text('{"url": "https://www.gov.uk/x"}')
    with pytest.raises(ValueError, match="title"):
        load_snapshot(tmp_path)


# --- the committed snapshot

SNAPSHOT = Path(__file__).resolve().parent.parent / "data" / "uk" / "govuk"


def test_the_committed_snapshot_loads() -> None:
    pages = load_snapshot(SNAPSHOT)
    assert pages, "the snapshot is empty"
    for page in pages.values():
        assert page.sections, f"{page.url} has no text"
        assert page.fetched_on >= page.updated_at.date()


def test_every_listed_path_is_in_the_snapshot() -> None:
    lines = (SNAPSHOT / "pages.txt").read_text().splitlines()
    paths = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    urls = load_snapshot(SNAPSHOT)
    missing = [path for path in paths if f"https://www.gov.uk/{path}" not in urls]
    assert missing == []


def test_the_snapshot_carries_its_licence() -> None:
    assert "Open Government Licence v3.0" in (SNAPSHOT / "NOTICE.md").read_text()

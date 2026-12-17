"""The gov.uk snapshot: pages from the GOV.UK Content API, as plain text by heading.

Each page is stored with its URL, title, the date gov.uk last updated it
and the date it was fetched. A guide's parts each become a page of their
own, since each part has its own URL that rules and answers can cite.
Parsing is a pure function of the API response, so the same response
always gives the same page.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict

GOVUK = "https://www.gov.uk"
API = f"{GOVUK}/api/content"

_BLOCKS = {"p", "li", "h2", "h3", "h4", "tr", "div", "ul", "ol", "table"}
_HEADINGS = {"h2": 0, "h3": 1, "h4": 2}
_SKIPPED = {"svg", "script", "style"}


class Section(BaseModel):
    """A run of text under one heading.

    headings is the path down to it, e.g. [part, h2, h3]; anchor is the id of
    its own heading on the page, so a URL ending #anchor points straight at it.
    """

    model_config = ConfigDict(frozen=True)

    headings: list[str]
    anchor: str | None = None
    text: str


class Page(BaseModel):
    model_config = ConfigDict(frozen=True)

    url: str
    title: str
    updated_at: datetime
    fetched_on: date
    sections: list[Section]

    @property
    def text(self) -> str:
        return "\n".join(section.text for section in self.sections if section.text)

    def text_at(self, anchor: str) -> str:
        """The text of the section with this anchor, and of the sections under it."""
        for i, section in enumerate(self.sections):
            if section.anchor == anchor:
                depth = len(section.headings)
                under = [section.text]
                for later in self.sections[i + 1 :]:
                    if len(later.headings) <= depth:
                        break
                    under.append(later.text)
                return "\n".join(text for text in under if text)
        raise KeyError(f"{self.url} has no section #{anchor}")


class UnsupportedPageError(ValueError):
    """The API returned a kind of page the snapshot doesn't know how to read."""


def squash(text: str) -> str:
    """Collapse runs of whitespace to single spaces, as a reader would see them."""
    return re.sub(r"\s+", " ", text).strip()


class _BodyParser(HTMLParser):
    """Turns a page body into sections: a new section starts at each heading."""

    def __init__(self, top_heading: str) -> None:
        super().__init__(convert_charrefs=True)
        self.top = top_heading
        self.headings: list[str] = []
        self.sections: list[Section] = []
        self.lines: list[str] = []
        self.buffer: list[str] = []
        self.cells: list[str] | None = None
        self.in_cell = False
        self.skipping = 0
        self.heading_level: int | None = None
        self.anchor: str | None = None
        self.next_anchor: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIPPED:
            self.skipping += 1
        elif tag in _HEADINGS:
            self._end_line()
            self._end_section()
            self.heading_level = _HEADINGS[tag]
            self.next_anchor = dict(attrs).get("id")
        elif tag == "tr":
            self._end_line()
            self.cells = []
        elif tag in ("td", "th"):
            self.in_cell = True
        elif tag == "br":
            self.buffer.append(" ")
        elif tag in _BLOCKS:
            self._end_line()

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED:
            self.skipping -= 1
        elif tag in _HEADINGS and self.heading_level is not None:
            heading = squash("".join(self.buffer))
            self.buffer = []
            self.headings = [*self.headings[: self.heading_level], heading]
            self.anchor = self.next_anchor
            self.heading_level = None
        elif tag in ("td", "th") and self.cells is not None:
            self.cells.append(squash("".join(self.buffer)))
            self.buffer = []
            self.in_cell = False
        elif tag == "tr" and self.cells is not None:
            if any(self.cells):
                self.lines.append(" | ".join(self.cells))
            self.cells = None
        elif tag in _BLOCKS:
            self._end_line(bullet=tag == "li")

    def handle_data(self, data: str) -> None:
        if not self.skipping:
            self.buffer.append(data)

    def _end_line(self, bullet: bool = False) -> None:
        if self.in_cell:
            return
        line = squash("".join(self.buffer))
        self.buffer = []
        if line:
            self.lines.append(f"- {line}" if bullet else line)

    def _end_section(self) -> None:
        # A heading with an anchor is kept even with no text of its own (an h2
        # straight before an h3), so text_at can still find what's under it.
        if self.lines or self.anchor:
            headings = [self.top, *self.headings]
            text = "\n".join(self.lines)
            self.sections.append(Section(headings=headings, anchor=self.anchor, text=text))
        self.lines = []
        self.anchor = None

    def finish(self) -> list[Section]:
        self.close()
        self._end_line()
        self._end_section()
        return self.sections


def sections_from_html(body: str, top_heading: str) -> list[Section]:
    parser = _BodyParser(top_heading)
    parser.feed(body)
    return parser.finish()


def pages_from_content(content: dict[str, Any], fetched_on: date) -> list[Page]:
    """The pages in one Content API response: one per guide part, or one for the whole page."""
    base = GOVUK + content["base_path"]
    updated = datetime.fromisoformat(content["public_updated_at"])
    details = content.get("details", {})
    if parts := details.get("parts"):
        return [
            Page(
                url=base if i == 0 else f"{base}/{part['slug']}",
                title=f"{content['title']}: {part['title']}",
                updated_at=updated,
                fetched_on=fetched_on,
                sections=sections_from_html(part["body"], part["title"]),
            )
            for i, part in enumerate(parts)
        ]
    if body := details.get("body"):
        sections = sections_from_html(body, content["title"])
        return [
            Page(
                url=base,
                title=content["title"],
                updated_at=updated,
                fetched_on=fetched_on,
                sections=sections,
            )
        ]
    raise UnsupportedPageError(f"{base} ({content.get('schema_name')}) has no body or parts")


def file_name(url: str) -> str:
    """The snapshot file for a page: its path, with / as __."""
    path = url.removeprefix(GOVUK).strip("/")
    return path.replace("/", "__") + ".json"


def save(page: Page, directory: Path) -> Path:
    path = directory / file_name(page.url)
    path.write_text(page.model_dump_json(indent=2) + "\n")
    return path


def load_snapshot(directory: Path) -> dict[str, Page]:
    """Every page in the snapshot, by URL."""
    pages = (Page.model_validate_json(p.read_text()) for p in sorted(directory.glob("*.json")))
    return {page.url: page for page in pages}

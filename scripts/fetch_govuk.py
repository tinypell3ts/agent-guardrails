"""Fetch gov.uk pages into the snapshot, through the GOV.UK Content API.

Run by hand, never by the tests: the snapshot is fixed once fetched, and
re-fetching is a deliberate change, committed like any other. Everything is
fetched before anything is written, and the pages fetched replace the old
ones, so a page gov.uk has dropped doesn't linger.

    uv run python scripts/fetch_govuk.py            # every path in data/uk/govuk/pages.txt
    uv run python scripts/fetch_govuk.py lifetime-isa
"""

from __future__ import annotations

import json
import sys
import urllib.request
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from money_agent.govuk import API, Page, file_name, pages_from_content, save

SNAPSHOT = Path(__file__).resolve().parent.parent / "data" / "uk" / "govuk"


def fetch(path: str) -> dict[str, Any]:  # pragma: no cover - the only network call, run by hand
    request = urllib.request.Request(
        f"{API}/{path}", headers={"User-Agent": "agent-guardrails-snapshot"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def listed_paths(snapshot: Path) -> list[str]:
    lines = (line.strip() for line in (snapshot / "pages.txt").read_text().splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def old_files(snapshot: Path, only: list[str] | None) -> list[Path]:
    """The saved pages a fetch replaces: all of them, or only these paths' pages and parts."""
    files = sorted(snapshot.glob("*.json"))
    if only is None:
        return files
    stems = [file_name(f"/{path}").removesuffix(".json") for path in only]
    return [f for f in files if any(f.stem == s or f.stem.startswith(f"{s}__") for s in stems)]


def main(
    argv: list[str],
    get: Callable[[str], dict[str, Any]] = fetch,
    snapshot: Path = SNAPSHOT,
    today: date | None = None,
) -> int:
    paths = argv[1:] or listed_paths(snapshot)
    fetched_on = today or date.today()
    pages: list[Page] = [
        page for path in paths for page in pages_from_content(get(path), fetched_on)
    ]
    for old in old_files(snapshot, argv[1:] or None):
        old.unlink(missing_ok=True)
    for page in pages:
        print(f"{page.url} -> {save(page, snapshot).name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

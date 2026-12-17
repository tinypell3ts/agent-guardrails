"""Helpers shared by the tests: loading the scripts, and gov.uk API responses."""

from __future__ import annotations

import importlib.util
import sys
from datetime import date
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent
GOVUK_FIXTURES = ROOT / "tests" / "fixtures" / "govuk"
DAY = date(2026, 12, 17)


def load_script(name: str) -> ModuleType:
    """A script from scripts/, imported as a module so its functions can be tested."""
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


def answer(body: str) -> dict:
    """A Content API response for a one-page answer, with this HTML body."""
    return {
        "base_path": "/tides",
        "title": "Tides",
        "schema_name": "answer",
        "public_updated_at": "2026-01-02T03:04:05+00:00",
        "details": {"body": body},
    }

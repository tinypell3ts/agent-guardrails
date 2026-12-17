import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "coverage_per_package.py"
spec = importlib.util.spec_from_file_location("coverage_per_package", SCRIPT)
assert spec and spec.loader
cpp = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cpp  # dataclasses look their module up here
spec.loader.exec_module(cpp)

PACKAGES = ["agent_evals", "agent_guardrails"]


def file_entry(lines: int, run: int, branches: int = 0, taken: int = 0) -> dict:
    return {
        "summary": {
            "num_statements": lines,
            "covered_lines": run,
            "num_branches": branches,
            "covered_branches": taken,
        }
    }


def report(files: dict[str, dict]) -> dict:
    return {"files": files}


def test_lines_and_branches_both_count() -> None:
    data = report(
        {"packages/agent_guardrails/src/agent_guardrails/rules.py": file_entry(80, 78, 20, 18)}
    )
    coverages = {c.name: c for c in cpp.summarise(data, PACKAGES)}
    assert coverages["agent_guardrails"].percent == pytest.approx(96.0)


def test_one_weak_package_fails_even_when_the_total_passes() -> None:
    data = report(
        {
            "packages/agent_guardrails/src/agent_guardrails/rules.py": file_entry(1000, 1000),
            "packages/agent_evals/src/agent_evals/stats.py": file_entry(100, 90),
        }
    )
    failing = cpp.below_floor(cpp.summarise(data, PACKAGES))
    assert [c.name for c in failing] == ["agent_evals"]


def test_exactly_at_the_floor_passes() -> None:
    data = report({"packages/agent_evals/src/agent_evals/stats.py": file_entry(100, 95)})
    assert cpp.below_floor(cpp.summarise(data, PACKAGES)) == []


def test_a_package_with_no_code_yet_has_no_percentage_and_passes() -> None:
    coverages = cpp.summarise(report({}), PACKAGES)
    assert all(c.percent is None for c in coverages)
    assert cpp.below_floor(coverages) == []


def test_files_outside_the_packages_are_ignored() -> None:
    data = report({"scripts/other.py": file_entry(10, 0)})
    assert cpp.below_floor(cpp.summarise(data, PACKAGES)) == []


def test_main_fails_on_a_report_below_the_floor(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "coverage.json"
    path.write_text(
        json.dumps(report({"packages/agent_evals/src/agent_evals/stats.py": file_entry(100, 50)}))
    )
    assert cpp.main(["coverage_per_package.py", str(path)]) == 1
    assert "agent_evals is below the 95% floor" in capsys.readouterr().err


def test_main_passes_a_good_report(tmp_path: Path) -> None:
    path = tmp_path / "coverage.json"
    path.write_text(
        json.dumps(report({"packages/agent_evals/src/agent_evals/stats.py": file_entry(100, 100)}))
    )
    assert cpp.main(["coverage_per_package.py", str(path)]) == 0


def test_main_needs_exactly_one_argument() -> None:
    assert cpp.main(["coverage_per_package.py"]) == 2

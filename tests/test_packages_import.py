import importlib

import pytest

PACKAGES = ["agent_guardrails", "agent_evals", "guardrail_service", "money_agent"]


@pytest.mark.parametrize("name", PACKAGES)
def test_each_package_is_installed_and_imports(name: str) -> None:
    module = importlib.import_module(name)
    assert module.__doc__, f"{name} should say what it is in its docstring"

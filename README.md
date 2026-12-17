# agent-guardrails

Guardrails and evals for LLM agents, proven on regulated UK money guidance.

A guardrail library for ADK agents, the same checks as a service, a generic evaluation kit, and the dashboards, alerts and runbooks to run them, with an experiment that measures how well layered guardrails stop unsafe answers and what they cost. The money agent is the case study; the platform knows nothing about money.

**Status:** being built, in phases. Nothing here is ready to use yet, and there are no results yet. What's planned is in [docs/spec.md](docs/spec.md); what's built so far is in the Status section of [docs/architecture.md](docs/architecture.md).

## Running the checks

Needs [uv](https://docs.astral.sh/uv/), which fetches the right Python itself.

```bash
uv sync
scripts/check.sh
```

`scripts/check.sh` runs lint, the format check and the offline tests, with at least 95% branch coverage for each package. The tests never touch the network.

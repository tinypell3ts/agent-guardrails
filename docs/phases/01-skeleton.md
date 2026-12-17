# Phase 01. Skeleton

- **Status:** Done
- **Started:** 2026-12-17
- **Finished:** 2026-12-17

## Goal

Lay down the repo every later phase builds on: the working rules (`AGENTS.md`), the design and security docs, the `uv` workspace with its four packages, one check command that has to pass before every commit, CI running that command on every push, and a fake model so agents can be tested without calling Gemini. It comes first because every later commit is judged by these rules and this check.

## Scope

**In:**

- `AGENTS.md`, with the 12 sections the spec lists, and `CLAUDE.md` as `@AGENTS.md`. Commands lists only what works now and grows as parts land.
- `docs/architecture.md`, with the full design from the spec and a Status section marking every part as planned.
- `docs/security.md`, the threat model from the spec.
- The phase and ADR templates (adapted from regroup's), and this phase file.
- A `uv` workspace with the four packages (`agent_guardrails`, `guardrail_service`, `agent_evals`, `money_agent`), each with its own `pyproject.toml`, `CHANGELOG.md` and version `0.0.0`, and nothing else in them yet.
- Python pinned in `.python-version`, and the dev tools: `ruff`, `pytest`, `pytest-cov`.
- The check command, `scripts/check.sh`: lint, format check, offline tests, and branch coverage of at least 95% overall and for each package on its own (`scripts/coverage_per_package.py`, since coverage has no per-package floor of its own).
- `tests/fakes.py` with the fake ADK model: scripted replies, tool calls, streaming and errors, counting its calls. A test runs a small ADK agent on it with no network. `google-adk` is pinned in `money_agent`, the first package that needs it.
- The first tests: `test_boundaries.py` (the generic packages never import `money_agent` and contain no money terms) and `test_versioning.py` (each package's version matches its changelog).
- `.github/workflows/ci.yml`, running the check command on every push to `main`.
- `.gitignore` (`.env`, `.venv`, caches, `evals/results/` except `latest.md`) and a short `README.md`: one paragraph on what this is, that it's being built, and how to run the check.

**Out:**

- `.env.example`: added with the first secret, in Phase 4. Nothing reads a secret yet.
- The fake judge, fake embeddings and fake clock: each arrives with the code that needs it (Phases 4 and 7). The spec lists them under Phase 1, but writing them before their callers exist would mean guessing their shape.
- `docs/operations.md` and `docs/adopting.md`: written when the parts they describe land (Phases 9 and 10), so they describe something real.
- Mutation testing, and the other CI jobs (container, Terraform, alert rules, evals, deploy): added with the code they check.
- Any guardrail, eval or agent code.

## Acceptance criteria

- [x] `scripts/check.sh` passes on a fresh clone after `uv sync`.
- [x] `scripts/check.sh` fails when coverage of any one package drops below 95%, shown by a test of `coverage_per_package.py` on hand-built coverage data.
- [x] `test_boundaries.py` fails if a generic package imports `money_agent` or mentions a money term, shown by tests that feed it a bad file.
- [x] `test_versioning.py` fails if a package's version and its changelog disagree.
- [x] A test runs an ADK agent on the fake model, with a tool call and a streamed reply, and makes no network call (sockets are blocked during tests).
- [x] `AGENTS.md` has all 12 sections from the spec, with this project's cost limits filled in, and every command it lists runs.
- [x] `docs/architecture.md` covers every part in the spec, all marked planned except what this phase builds; `docs/security.md` covers every threat in the spec.
- [x] After the human pushes, `ci.yml` goes green on GitHub.
- [x] Every commit in this phase passed the check command (from the commit that adds it onwards), is one concern, and is under 400 changed lines.

## Risks and open questions

- **Tools to install:** `uv` isn't on this Mac yet, and the system Python is 3.9. The human installs `uv` (`brew install uv`); `uv` then fetches the pinned Python.
- **Python version:** 3.12 unless `google-adk`'s pinned version or a dependency rules it out; checked when pinning, and recorded here. *Settled: 3.12; google-adk 2.17.0 needs 3.11 or newer and nothing rules 3.12 out.*
- **The fake model:** the spec assumes a `BaseLlm` subclass works as a scripted model in ADK 2.x. Checked against the installed ADK in this phase; if it doesn't, an ADR records the alternative. *Settled: it works in ADK 2.17, including tool calls and streaming, so no ADR was needed.*
- **Cost limits:** set by the human: £10 per eval run and £20 a month in the cloud ([ADR 0001](../adrs/0001-set-the-cost-limits.md)).
- **GitHub:** the repo needs creating on GitHub before CI can run. The spec calls it `agent-guardrails`; this folder is still `money-agent-guardrails`.

## Outcome

Every criterion passed on 2026-12-17, the last when `ci.yml` went green on GitHub after the human's push ([run 50086015922](https://github.com/tinypell3ts/agent-guardrails/actions/runs/50086015922)).

**Built:** `AGENTS.md` and `CLAUDE.md`; the architecture and security docs; the `uv` workspace with four empty packages on Python 3.12; `scripts/check.sh` with a 95% branch-coverage floor overall and per package; a network block for every test; the boundary, versioning and import tests; `FakeModel`, running real ADK agents offline with tool calls, streaming and errors; `ci.yml` on every push to `main`; a short README. 41 offline tests.

**Checked:** the check command passes on a fresh clone after `uv sync --locked`, and on every commit from the one that added it onwards (each checked out and run on its own). `AGENTS.md` has all 12 sections.

**Learnt:**

- `google-adk` 2.17's `BaseLlm` works as a scripted model with no tricks, so the fakes the spec assumed are straightforward.
- Ruff 0.17 formats Python inside Markdown code blocks, which would have rewritten the spec's examples; formatting is now limited to Python files.
- Coverage has no per-package floor, hence `scripts/coverage_per_package.py`.

**Changed from the plan:**

- The fake judge, fake embeddings and fake clock moved to the phases that use them (agreed when the phase was).
- `docs/operations.md` and `docs/adopting.md` arrive with the parts they describe (agreed).
- The first commit, the spec, is 837 lines: over the 400-line limit, but it was the starting document, committed before this phase was agreed. Every commit in the phase itself is under 400 lines, not counting `uv.lock`.

**ADRs:** [0001, the cost limits](../adrs/0001-set-the-cost-limits.md).

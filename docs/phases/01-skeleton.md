# Phase 01. Skeleton

- **Status:** Proposed
- **Started:** YYYY-MM-DD
- **Finished:** YYYY-MM-DD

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

- [ ] `scripts/check.sh` passes on a fresh clone after `uv sync`.
- [ ] `scripts/check.sh` fails when coverage of any one package drops below 95%, shown by a test of `coverage_per_package.py` on hand-built coverage data.
- [ ] `test_boundaries.py` fails if a generic package imports `money_agent` or mentions a money term, shown by tests that feed it a bad file.
- [ ] `test_versioning.py` fails if a package's version and its changelog disagree.
- [ ] A test runs an ADK agent on the fake model, with a tool call and a streamed reply, and makes no network call (sockets are blocked during tests).
- [ ] `AGENTS.md` has all 12 sections from the spec, with this project's cost limits filled in, and every command it lists runs.
- [ ] `docs/architecture.md` covers every part in the spec, all marked planned except what this phase builds; `docs/security.md` covers every threat in the spec.
- [ ] After the human pushes, `ci.yml` goes green on GitHub.
- [ ] Every commit in this phase passed the check command (from the commit that adds it onwards), is one concern, and is under 400 changed lines.

## Risks and open questions

- **Tools to install:** `uv` isn't on this Mac yet, and the system Python is 3.9. The human installs `uv` (`brew install uv`); `uv` then fetches the pinned Python.
- **Python version:** 3.12 unless `google-adk`'s pinned version or a dependency rules it out; checked when pinning, and recorded here.
- **The fake model:** the spec assumes a `BaseLlm` subclass works as a scripted model in ADK 2.x. Checked against the installed ADK in this phase; if it doesn't, an ADR records the alternative.
- **Cost limits:** `AGENTS.md` needs the limit for one eval run and the monthly cloud budget. The human sets them; they're recorded in an ADR.
- **GitHub:** the repo needs creating on GitHub before CI can run. The spec calls it `agent-guardrails`; this folder is still `money-agent-guardrails`.

## Outcome

Filled in when the phase ends.

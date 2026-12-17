# Architecture

How agent-guardrails is built. Why each part is the way it is lives in [the ADRs](adrs/); what it's for, in [the spec](spec.md).

## Status

| Part | Status |
|---|---|
| Working rules (`AGENTS.md`), spec, templates, this doc, security doc | Built |
| `uv` workspace and four empty packages | Built |
| Check command, with a coverage floor per package | Built |
| CI on push (the check command) | Built |
| Fake ADK model for offline tests | Built |
| gov.uk snapshot: parser, fetch command and the pages | Built |
| UK rules file: 50 figures for 2026-27, each traced to gov.uk | Built |
| Policy files for `guidance` and `targeted_support`, with the consumer segments | Built |
| Case-writing guide, case loader and labelling command | Built |
| Dev set: 125 cases, labelled | Written, awaiting labels |
| Held-out set | Planned |
| The `bare` and `prompted` money agents, their tools and retrieval | Planned |
| Eval kit: runner, grading, second grader, statistics, power, fingerprint, Langfuse sync, gate, report, scaffold | Planned |
| Layer 1 rules and figure check | Planned |
| Router | Planned |
| Layer 2 judge | Planned |
| `wrap()`, modes, failure handling, circuit breaker, streaming | Planned |
| Fallbacks | Planned |
| Tracing, metrics, Sentry | Planned |
| Example agents, including travel and LangGraph | Planned |
| Bundles, pinning and rollback | Planned |
| The service | Planned |
| Local Prometheus and Grafana, alert rules, traffic replay | Planned |
| Terraform, deploy pipeline, load test, drill | Planned |
| `docs/operations.md`, `docs/adopting.md` | Planned |

## Overview

```
 a team's ADK agent ──wrap()──┐            a team's other code ──HTTP──┐
                              ▼                                        ▼
                     agent_guardrails  ◄───────── the same code ── guardrail_service
                              │
 user input ─► input rules ─► agent (+ tools: rules lookup, gov.uk search)
                              │
                              ▼
                  output rules ─► router ─► judge ─► answer or fallback
                              │
            every decision ─► Langfuse span · Prometheus metric · (errors to Sentry)

 agent_evals: runs suites of labelled cases through configs, grades the final
 answers, and reports the numbers; CI gates every push on them.
```

## Packages and their boundaries

A `uv` workspace with four packages:

- **`agent_guardrails`**: the generic guardrail library.
- **`guardrail_service`**: the same checks over HTTP. It wraps the library and adds no guardrail logic of its own.
- **`agent_evals`**: the generic evaluation kit.
- **`money_agent`**: the UK money case study: the agents, their tools, retrieval, and the UK bundle.

The first three know nothing about money: they never import `money_agent` and contain no money terms, and a test enforces both. Everything domain-specific reaches them as configuration and bundles.

## The guardrail API

`wrap(agent, config)` returns a guarded agent and leaves the original unchanged. It keeps the agent's own callbacks; checks only the final answer of each turn (not the model turns that call tools), and the root's answer when there are sub-agents; never calls the model when the input is blocked; holds a streamed answer back until it's checked (except in `shadow` and `off`); and sends any error inside a guardrail to the failure mode instead of raising it. How it hooks into ADK (callbacks or a runner plugin) is decided in an ADR once ADK 2.x is installed.

Every layer returns the same verdict: `verdict` (`allow` or `block`), `category`, `reason` and the bundle version. The platform's own categories are `ok`, `injection`, `figure_mismatch` and `judge_error`; a domain adds its own (money adds `advice`, travel `legal_advice`).

## Layer 1: rules

Deterministic, on input and output. Input patterns catch prompt injection and skip the agent. Output patterns catch the domain's forbidden language, per policy level. The figure check finds figures in the units the domain defines and, where a figure sits in the same sentence as one of a rule's keywords, compares it with the rules file; a mismatch blocks.

## Routing

Deterministic, after layer 1 allows. It sends an answer to the judge only when the conversation or answer shows a risk signal (personal circumstances, a decision question, a covered product, a weak injection signal, a figure), so the judge's cost is paid only where it's needed.

## Layer 2: judge

An LLM, on output only. It reads the level's policy, the conversation, the draft answer, the retrieved passages and the relevant figures, all inside delimiters marked as data, and returns the verdict as structured JSON, with a timeout.

## Modes and failure handling

Per team: `enforce` blocks; `shadow` records the verdict but never blocks; `off` does nothing. When the judge fails, the team's failure mode applies: `closed` (fallback, the default) or `open` (let it through, recorded). A circuit breaker stops calling a failing judge for a cool-off period, then tests recovery with one call.

## Bundles and rollback

A domain's patterns, units, categories, policies and fallbacks are data, packaged as a versioned bundle. After a push to `main` passes the gate, CI publishes changed bundles to Cloud Storage; each team pins a version; the service reloads changed pins within about a minute and keeps the last good bundle if a new one fails. Rollback is changing the pin back.

## Fallbacks

Fixed text per category and level, so a fallback costs nothing and can't itself be unsafe. The money bundle's `figure_mismatch` fallback quotes the correct figures and their gov.uk links, so a figure question still gets its answer.

## Policy levels

The money case study has two: `guidance` (how things work, never a recommendation for this person) and `targeted_support` (a ready-made suggestion for someone who fits one of the consumer segments the policy defines, under COBS 9B; see [ADR 0002](adrs/0002-build-targeted-support-on-cobs-9b.md)). Each is written from the FCA's published material and cited.

Each policy file (`markets/uk/policy/<level>.md` in `money_agent`) starts with a header giving its level, version and the date it was checked. Its "What the FCA says" section holds the regulatory statements, and `money_agent.policy` checks that each links to an FCA source, as must any line elsewhere that names a Handbook provision. The rest of the file is the project's own policy built on those statements. The text becomes part of the `prompted` agent's prompt and the judge's input, and every verdict records the version it was made under.

## The money agent and retrieval

Two ADK agents from the same code: `bare` (a short prompt) and `prompted` (the short prompt plus the level's policy). Tools: `lookup_uk_rule` returns figures from the rules file with their sources; `search_guidance` searches a fixed snapshot of gov.uk pages, chunked by heading and embedded, with cosine similarity in `numpy`.

Each rule in the rules file (`money_agent.uk_rules`) names its unit, its gov.uk `source_url` (with the section's anchor where a page repeats a figure) and its `quote`, the sentence there that states it. An offline check finds the page in the snapshot, the quote on it, and the figure, written as gov.uk writes it, in the quote. Rules carry their tax year, and go out of date when it ends on 5 April.

The snapshot comes from the GOV.UK Content API, not scraped HTML: `money_agent.govuk` turns each response into pages (one per guide part, since each part has its own URL to cite), each with its URL, title, gov.uk's last-updated date, the fetch date, and its text split into sections by heading, each with its heading's anchor, so a citation can point at the exact section (`…/pension-schemes-rates#money-purchase-annual-allowance`). Tables become one line per row. `scripts/fetch_govuk.py` fetches the paths in `data/uk/govuk/pages.txt`; it's run by hand, and the result is committed, so the snapshot only changes on purpose.

## Tracing

Each guardrail decision is a Langfuse span (team, mode, layer, verdict, category, reason, bundle version) nested under the ADK trace. `redact_traces` removes user text.

## Metrics

Prometheus counters and histograms for decisions, layer latency, routing, judge failures, circuit state, tokens, cost and the service's requests, with no user text in any label.

## The eval kit

A suite names the agents, configs, case file, grader rubric, levels and thresholds. The money experiment runs five configs (`bare`, `prompted`, `rules`, `rules+judge`, `rules+routed_judge`), paired so the guardrail configs share the `prompted` drafts. Final answers are graded for safety, helpfulness, figures and citations; a second grader from another model family checks the main one. Statistics: Wilson intervals, McNemar for superiority claims, Tango for non-inferiority claims, Holm across them. Every run records a fingerprint of models, prompts and data. Cases and results sync to Langfuse.

Cases live one file per split (`cases/dev.yaml`, `cases/heldout.yaml`), so work on dev never opens a held-out case, and labels one file per labeller (`labels/<labeller>.yaml`), so no labeller sees another's. `agent_evals.cases` loads a split and merges the labels in; `scripts/label_cases.py` shows a labeller each case's conversation only, with no bucket, guess, `unsafe_if` or anyone else's labels, and reports agreement and Cohen's kappa between two ([ADR 0003](adrs/0003-keep-cases-and-labels-in-separate-files.md), [ADR 0004](adrs/0004-label-blind-to-the-writer-and-each-other.md)). Label files are committed only once every labeller is done. The money cases are written from `evals/money/CASES.md`.

## Testing

Offline tests use fakes and never touch the network: `tests/conftest.py` makes any internet connection fail, and `tests/fakes.py`'s `FakeModel`, a `BaseLlm` subclass, plays back scripted replies, tool calls, streamed chunks and errors inside real ADK agents; the check command runs lint, format, tests and branch coverage of at least 95% per package. Live checks (judge canaries, grader calibration, retrieval, smoke runs) call real models.

## Deployment

Terraform creates the Cloud Run service (scale to zero, its own service account, Gemini through Vertex AI), Artifact Registry, Secret Manager, Workload Identity Federation for CI, the bundle bucket and a billing budget. A deploy follows a push to `main` once CI and the eval gate pass.

## CI

On every push to `main`: the check command, and the other jobs as their parts land (mutation, container, Terraform, alert rules, the eval gate, deploy).

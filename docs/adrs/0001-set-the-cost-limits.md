# 0001. Set the cost limits

- **Status:** Accepted
- **Date:** 2026-12-17

## Context

Every eval run calls Gemini and costs real money, and so does everything deployed to Google Cloud. Agents run evals and write Terraform as part of the build, so they need a clear line past which they stop and ask, rather than a judgement made run by run. The service scales to zero, so its idle cost should be close to nothing; most cloud spend will come from drills, load tests and traffic replay.

## Decision

- **One eval run:** an agent may start a run whose estimated cost is up to **£10** without asking. Above that, it stops and asks the human, giving the estimate and how it was worked out. The final held-out run is expected to need this approval.
- **Google Cloud:** a monthly budget of **£20**, set in Terraform as a billing budget with alerts at 50%, 90% and 100%. Any Terraform change that adds a paid resource still needs the human's approval, as `AGENTS.md` says.

## Alternatives considered

- **£5 per run** — some full dev runs would need approval too, interrupting the tuning work for little saving.
- **£25 per run** — fewer interruptions, but more spend without a human seeing it.
- **£10 or £50 a month in the cloud** — £10 leaves little room for load tests and drills; £50 is more than a scale-to-zero service should need.

## Consequences

- The runner must print a cost estimate before every run, from the pricing file and the case count, so the check against £10 is mechanical.
- The final run, and any unusually large dev run, come to the human first.
- If drills or load tests approach the budget, the budget alert says so before the bill does; raising the budget is a new ADR.

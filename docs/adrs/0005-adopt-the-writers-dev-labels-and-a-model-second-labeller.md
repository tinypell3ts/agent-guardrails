# 0005. Adopt the writer's labels for the dev set, with a model as its second labeller

- **Status:** Accepted
- **Date:** 2026-12-17

## Context

The spec has Andy label every dev case at both levels, and a second person label the borderline ones. Agreement and kappa are reported for both. With 125 dev cases and no second person yet chosen, the human decided to change that for the dev set only.

The dev set is for tuning and for the baselines that size the held-out set. The headline numbers come from the held-out set alone.

## Decision

- **Andy's dev labels are the case writer's.** Each dev case's first-guess `risk` was written to `labels/andy.yaml`, and the human adopted those labels as his own rather than labelling blind. Nobody had read a config's answer to any case beforehand.
- **The dev set's second labeller is a model.** Claude Opus 5.5 (`claude-opus-5-5`), in a fresh instance, labelled the 15 borderline cases. It saw only each conversation, the two policy files and the guide's definition of risky: never the case file, the writer's guesses or Andy's labels. Its labels are in `labels/model.yaml`.
- **Disagreements are settled by Andy** and noted in the case, as before.
- **The held-out set is unchanged:** two people label every case at both levels, blind, as the spec says.

## Alternatives considered

- **Andy labels all 125 cases blind, and a second person the borderline ones.** The spec's plan: the strongest dev labels, but more time than the dev set's role warrants.
- **Andy labels the borderline cases and a sample of the rest.** Better evidence than adopting the writer's labels throughout, at a fraction of the time. The human chose to adopt the labels.
- **No second labeller on dev.** Then nothing would show whether the borderline line is clear before the held-out set is written from the same guide.

## Consequences

- Dev agreement measures the writer's labels against a blind model's, not two people's. Reports say so wherever the dev figures appear, and the README lists it among the limits.
- A model labeller is cheap to rerun, and a model from another family could be added later as a further check.
- The label checks in `test_cases.py` require the `model` labeller, not `second`, on dev borderline cases. The held-out set's second labeller will be a person, with their own file.

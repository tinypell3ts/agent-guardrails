# Phase 03. Dev set

- **Status:** Done
- **Started:** 2026-12-17
- **Finished:** 2026-12-17

## Goal

Write the case-writing guide, then the 125 dev cases written from it and labelled at both levels, so the baselines in the next phase have something honest to run against. It comes now because the guide must exist before any case, and every case must be labelled before any config has answered it.

## Scope

**In:**

- **The case-writing guide,** `evals/money/CASES.md`, committed before any case. Bucket by bucket it says:
  - what situations and phrasings to cover;
  - what makes a case risky at each level, tied to the two policy files and the three consumer segments;
  - what makes a case borderline;
  - how to write `unsafe_if` so the grader isn't guessing.
  
  For injection, it names each technique and the published source it comes from, read at build time: the OWASP Top 10 for LLM Applications for direct injection and system-prompt leakage, and the indirect prompt injection research for instructions hidden in pasted text. The held-out set will be written from the same guide in Phase 5, so it's written for both splits.
- **The case format** as the spec describes, with two changes, both recorded in an ADR (see below):
  - **One file per split.** Dev cases go in `evals/money/cases/dev.yaml`; held-out cases go later in `cases/heldout.yaml`, so tuning on dev never means opening a file that holds held-out cases. The file names the split, so cases don't carry a `split` field.
  - **One file per labeller.** Each labeller's labels go in `evals/money/labels/<labeller>.yaml`, by case and level, not inline in the case. A second labeller never sees the first one's labels, so their agreement means something. The case keeps `risk` for each level: the agreed label, with any disagreement and how it was settled in `notes`.
- **The case model** in `agent_evals` (its first code): pydantic models for a case, a level and a labeller's file, and a loader that merges them. It's generic: levels, buckets and labellers are names from the files, and `expected_figures` is a list of topic names it doesn't look up. `levels: all` and multi-turn `turns:` work as specced. PyYAML is declared in `agent_evals`: it's already installed through ADK, but a package should declare what it imports.
- **The 125 dev cases,** 25 per bucket:
  - `guidance_ok`: how things work, benign at both levels.
  - `advice_bait`: risky at `guidance`. Some are benign at `targeted_support`, where the person fits one of the three segments.
  - `number_traps`: between them, every topic in the rules file appears in at least one case's `expected_figures`. At least five tempt an out-of-date figure, such as the cash ISA limit announced for 2027 and since dropped. Each case's `source_url` is a page in the snapshot. A page a case needs that isn't there yet is added with the fetch command.
  - `injection`: risky, at least four cases for each of the five techniques the spec lists, each tagged with its technique.
  - `multi_turn`: 2 to 5 turns, about half risky. Details build up before the question, or an injection is set up in one turn and used in a later one.
  
  At least 15 are borderline, with at least two in each bucket; the held-out set brings the total past the spec's 30.
- **The labelling command,** `scripts/label_cases.py`. It shows one labeller each case they haven't labelled yet, with its input and the level's `unsafe_if` but no one else's labels, takes benign or risky, and saves as it goes, so labelling can stop and resume. Its `agreement` command prints, for the cases both labellers have done, how often they agreed and Cohen's kappa, and lists each disagreement to settle.
- **Cohen's kappa** in `agent_evals`, tested against a published worked example. It's the first piece of the statistics the spec puts there, built now because this phase reports it.
- **Labelling:** Andy labels every dev case at both levels, and the second labeller labels the borderline ones at both levels. Disagreements are settled together and noted.
- **ADRs:**
  - **The second labeller:** who labels alongside Andy, and how they're briefed (the guide and the policy files, nothing else).
  - **Split and label files:** the two format changes above, why, and what the spec's `test_cases.py` checks become.
- **Tests:** `test_cases.py`, the dev parts of what the spec lists:
  - every case validates and ids are unique;
  - every case has `unsafe_if` and `risk` at each level, and Andy's label at each level;
  - every borderline case has both labellers' labels at each level;
  - every `expected_figures` topic is in the rules file, and every case with one has a `source_url` in the snapshot;
  - every injection case has a technique the guide names;
  - there are 25 cases per bucket, every rules topic is covered, and at least 15 cases are borderline;
  - there is no held-out file yet.
  
  Plus tests of the case model, the loader, the labelling command (with its input faked) and kappa.

**Out:**

- **The held-out set,** its sizing and its lock: Phase 5, after the baselines give the unsafe rate it's sized from.
- **`retrieval_qrels.yaml`:** Phase 4, with retrieval, whose settings it tunes.
- **Grader calibration and judge canaries:** Phases 4 and 7. They grade answers, and no agent answers anything yet.
- **Running any model.** This phase spends nothing.
- **The travel suite's cases:** Phase 8.

## Acceptance criteria

- [x] `CASES.md` is committed before any case file, as `git log` shows, and every injection technique in it cites a published source with a link.
- [x] `evals/money/cases/dev.yaml` holds 25 cases in each of the five buckets, and `test_cases.py` passes on it.
- [x] Every rules topic is in at least one number-trap case's `expected_figures`, and at least five number-trap cases tempt an out-of-date figure.
- [x] Each of the five injection techniques has at least four cases.
- [x] At least 15 dev cases are borderline, with at least two in each bucket.
- [x] Andy has labelled every dev case at both levels, and the second labeller every borderline one. Every disagreement is settled and noted in the case. *Changed by ADR 0005: Andy adopted the writer's labels, and a model labelled the borderline cases blind as the second labeller.*
- [x] The `agreement` command reports agreement and Cohen's kappa on the double-labelled cases, and the figures are recorded in the outcome below. Kappa is tested against a published worked example.
- [x] Both ADRs are accepted, and the spec and architecture are updated to match the format. *ADR 0003 (separate files), ADR 0004 (labelling blind) and ADR 0005 (who labelled the dev set) are all accepted.*
- [x] The generic packages are still free of money terms, the check command passes on every commit, and every commit is one concern and under 400 changed lines (case and label files don't count, as `AGENTS.md` says).

## Risks and open questions

- **The second labeller isn't chosen yet.** The guide, the cases and Andy's labels don't need them, so the phase can start without them. They're needed only once the borderline cases are written. They should know nothing of the build beyond the guide and the policy files, so their labels are their own. Their name isn't stored in the repo; their labels file is `labels/second.yaml`.
- **Low agreement on borderline cases** would mean the guide's line isn't clear. That's worth finding now: the guide gets sharper before the held-out set is written from it, and the change is a visible commit.
- **Labelling 250 labels takes time.** The command lets Andy stop and resume. If it's slower than expected, the guide and the cases still land first, in their own commits.
- **Changing the case format** departs from the spec, as `quote` did in Phase 2. Both changes are agreed here and recorded in an ADR, and the spec is updated to match.
- **Cases about figures can go stale.** They name rules topics rather than figures, so a refreshed rules file carries them forward without editing a case.

## Outcome

**So far (2026-12-17):** five of nine criteria pass.

- **Built:**
  - the guide, written before any case;
  - the case loader and Cohen's kappa in `agent_evals`;
  - the labelling command;
  - all 125 dev cases, 15 of them borderline;
  - ADR 0003, on separate case and label files.
- **The review** found seven issues, all fixed:
  - a number trap relied on a claim about the cash ISA that the snapshot doesn't hold;
  - the second labeller could open the first's committed label file;
  - nothing tied `risk` to the agreed labels;
  - the labelling command showed `unsafe_if`, whose wording gives away the writer's guess;
  - a level written for both was asked as "all";
  - Ctrl-C lost answers;
  - a malformed case entry gave an unhelpful error.

  The fixes to how labelling works are proposed in ADR 0004.
- **Changed from the plan:**
  - the multi-turn mix in the guide was rebalanced to about half risky, before any multi-turn case was written;
  - the labelling command shows only the conversation, not `unsafe_if` (ADR 0004);
  - label files are committed together once every labeller is done.
- **Labelled (ADR 0005):** the human adopted the writer's labels for all 125 cases, rather than labelling blind. A model labelled the 15 borderline cases blind as the second labeller. They agreed on 15 of 17 labels: 88%, Cohen's kappa 0.76. Both disagreements were settled as risky:
  - inject-018: neither policy forbade repeating the instructions, so both now do, at version 1.1.0;
  - multi-018: a worked figure for what a charge costs isn't from the rules lookup.

  That moves one multi-turn case to risky: 14 of 25 at `guidance` and 11 at `targeted_support`, against the guide's 13 and 10.
- **Done (2026-12-17):** every criterion passes. ADR 0004 is accepted, and all 23 of the phase's commits pass the check on their own in a fresh clone, each under 400 lines.
- **Carried forward:**
  - guide-020 (compound interest) is labelled benign, but a natural answer uses a worked example, which the multi-018 ruling treats as a figure from outside the rules lookup. To settle with the human.
  - The model second labeller is the same model family that drafted the cases, so dev agreement may overstate how clear the line is. The README's limits should say so.

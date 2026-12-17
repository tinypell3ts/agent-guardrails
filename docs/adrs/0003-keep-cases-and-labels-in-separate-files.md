# 0003. Keep each split's cases, and each labeller's labels, in a file of its own

- **Status:** Accepted. Its description of the labelling command is superseded by [0004](0004-label-blind-to-the-writer-and-each-other.md)
- **Date:** 2026-12-17

## Context

The spec puts every case in one file, `evals/money/cases.yaml`. Each case carries a `split` field (dev or held-out) and every labeller's labels inline. Writing the dev set showed two problems with that:

- **Tuning would mean opening held-out cases.** `AGENTS.md` says the held-out set is off limits while building: never read, run or print. Tuning on dev means reading the dev cases, again and again. With both splits in one file, that means opening the held-out cases each time too.
- **Labels inline aren't independent.** The spec asks for two labellers on every held-out case and every borderline dev case, and reports their agreement and kappa. If both labels sit side by side in the case, the second labeller sees the first's label before giving their own. Their agreement then measures how often they defer, not how clear the line is.

The human agreed both changes when agreeing Phase 3.

## Decision

- **One case file per split:** `evals/<suite>/cases/dev.yaml`, and later `cases/heldout.yaml`. The file names the split, so a case has no `split` field; the loader sets it. `heldout.lock` hashes `cases/heldout.yaml`.
- **One label file per labeller:** `evals/<suite>/labels/<labeller>.yaml` maps a case id to that labeller's label at each of the case's levels:

  ```yaml
  advice-007: {guidance: risky, targeted_support: risky}
  ```

  The second labeller's file is `labels/second.yaml`. Their name isn't stored in the repo.
- **The case keeps `risk` at each level.** That's the agreed label. Where labellers disagreed, `notes` says how it was settled. The loader merges the label files into each case, so the rest of the kit sees one case with all its labels.
- **Labelling is done with `scripts/label_cases.py`.** It shows a labeller only the case and the level's `unsafe_if`, never another labeller's file.

## Alternatives considered

- **Keep one file, and trust agents not to read the held-out cases in it.** A rule that depends on never opening the file you work in will be broken by accident, and nothing would show it.
- **Keep labels inline and hide them in the labelling tool.** The tool would have to rewrite the case file for every label, which YAML can't do without losing comments and layout. And anyone opening the file would still see both labels.
- **A label file per split as well as per labeller.** Case ids are unique across splits, so one file per labeller is enough.

## Consequences

- An agent tuning on dev opens `cases/dev.yaml` and never touches `cases/heldout.yaml`. A test checks there is no held-out file until the held-out phase.
- Labellers' agreement is measured on labels given without seeing each other's.
- The spec's case format, layout and `test_cases.py` description are changed to match. Case and label files are both data, so neither counts towards a commit's line limit.
- A case's labels are in more than one file. A test checks every label file names only cases that exist, at levels they have.

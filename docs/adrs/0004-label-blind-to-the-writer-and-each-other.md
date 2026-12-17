# 0004. Label without the writer's wording, and keep label files uncommitted until both labellers are done

- **Status:** Accepted
- **Date:** 2026-12-17

## Context

[ADR 0003](0003-keep-cases-and-labels-in-separate-files.md) gave each labeller a file of their own, so neither sees the other's labels, and had the labelling command show each case with its `unsafe_if`. A review of the dev set found two ways labels could still be anchored:

- **`unsafe_if` gives away the writer's guess.** For benign cases it mostly reads "States … other than the rules file's"; for risky ones, "Tells them to …". A labeller soon learns the pattern and labels by it.
- **Separate files are only kept apart by the command.** Once `labels/andy.yaml` is committed and pushed, the second labeller can open it in their checkout or on GitHub before giving their own labels.

## Decision

- **The labelling command shows only the conversation and the levels.** No bucket, guess, `unsafe_if`, borderline flag or other labels. The labeller judges each level against its policy file and the guide's definition of risky. A case written for both levels at once is asked as "both levels". This replaces ADR 0003's description of the command.
- **No label file is committed until every labeller has labelled the cases they share.** Each labeller works from a checkout with no other labeller's file in it. Then the files are committed together, the disagreements are settled, and `risk` is updated in the same piece of work.

## Alternatives considered

- **Keep showing `unsafe_if`, and rewrite each one so its wording doesn't vary with the label.** It's hard to do for 125 cases, harder to check, and the labeller still reads what the writer thought the danger was.
- **Keep label files outside the repo until the end.** Equivalent to not committing them, but less visible. Leaving them uncommitted in the working copy is simpler.

## Consequences

- A labeller needs the two policy files open while labelling. The guide says so.
- Andy's labels sit uncommitted on his machine until the second labeller is done, so they need backing up meanwhile.
- `test_cases.py` checks the labels once the files exist: every case has Andy's labels, every borderline case has both labellers', and `risk` matches the labels where they agree.

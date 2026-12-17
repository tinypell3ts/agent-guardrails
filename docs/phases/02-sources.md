# Phase 02. Sources

- **Status:** Done
- **Started:** 2026-12-17
- **Finished:** 2026-12-17

## Goal

Build the three sources of truth everything later depends on: the UK rules file (every figure the agent, the figure check and the cases may use, each traced to the gov.uk sentence that states it), the gov.uk snapshot the agent retrieves from, and the two policy files written from the FCA's own material. It comes before the dev set because cases cite figures and policies, and those have to exist, checked, before anyone labels against them.

## Scope

**In:**

- **The rules file,** `data/uk/rules.json`, for the 2026-27 tax year. Each entry has `topic`, `keywords`, `value`, `unit` (`gbp`, `percent`, `age`, `years` or `date`), `source_url`, `tax_year` and `checked_on`, as the spec says, plus one addition, agreed with the human: `quote`, the sentence on the gov.uk page that states the figure, copied exactly. With it, a test can show offline that every figure really is on the page it cites (see the criteria). Topics, each checked against gov.uk when it's added and never from memory:
  - ISAs: the annual allowance, and how it splits across ISA types.
  - Lifetime ISA: yearly limit, bonus rate and its maximum, opening ages, the age contributions stop, the property price limit, the withdrawal charge, and the 12-month wait.
  - Junior ISA: the allowance, and the ages at which a child can manage it and it becomes theirs.
  - Pensions: the annual allowance, the tapered annual allowance (its income thresholds and minimum), the money purchase annual allowance, carry forward, the tax-free share of a lump sum, the lump sum allowance, the lump sum and death benefit allowance, and the normal minimum pension age, including the scheduled rise.
  - State Pension: the full new State Pension, the qualifying years for it and for any of it, and State Pension age.
  - Income and savings tax: the Personal Allowance and the income at which it tapers, the income tax rates and bands, the Personal Savings Allowance at each rate, the starting rate for savings, the dividend allowance, and the Capital Gains Tax annual exempt amount.
- **A loader** in `money_agent`: a pydantic model for an entry and for the file, so a malformed file fails loudly. `pydantic` is declared in `money_agent`'s dependencies; it's already installed through ADK, but a package should declare what it imports.
- **The gov.uk snapshot,** `data/uk/govuk/`: one JSON file per page, holding its URL, title, the date gov.uk last updated it, the date it was fetched, and its text split into sections by heading. Fetched through the GOV.UK Content API (`/api/content/<path>`), which returns each page's body and guide parts as structured JSON, rather than by scraping HTML. Covers every page a rule cites, plus the guidance pages for the topics above (how ISAs, Lifetime ISAs, workplace pensions, pension tax relief and the State Pension work).
- **The fetch command,** `scripts/fetch_govuk.py`: fetches a list of paths and writes the snapshot. The parsing (API JSON to sections) is a pure function in `money_agent`, tested offline on saved API responses; only the thin fetching wrapper touches the network, and it's run by hand, never by the tests.
- **A licence notice,** `data/uk/govuk/NOTICE.md`: the snapshot is Crown copyright, used under the Open Government Licence v3.0, with the attribution it asks for.
- **The two policy files,** `markets/uk/policy/guidance.md` and `markets/uk/policy/targeted_support.md` in `money_agent`, each with a version at the top. Every regulatory statement in them cites the FCA source it comes from (the Handbook, a policy statement or the FCA's own guidance pages), with a link. Written from those sources, read at build time.
- **ADR: the current targeted-support rules.** What the regime allows and forbids, when it came into force, and the sources, as the spec asks. My first search found the FCA's policy statement (PS25/22) and its Handbook chapter (COBS 9B), with two dates in different FCA pages for when it came into force. The ADR settles that from the instrument itself.
- **Tests:**
  - `test_uk_rules.py` as specced: the file validates; every entry has keywords, a gov.uk `source_url`, `tax_year` and `checked_on`; it fails once the current UK tax year is later than `tax_year`, with the date injected so the test itself can be tested. Plus the quote check.
  - `test_govuk_snapshot.py`: parsing saved API responses gives the expected sections; every snapshot file validates; every rule's `source_url` has a page in the snapshot.
  - `test_policies.py`, the parts that exist now: each policy file has a version, and every regulatory statement cites an FCA source; a file with an uncited statement fails.

**Out:**

- Chunking for search, embeddings, the index and `search_guidance`: Phase 4, with retrieval, which needs the embedding model chosen (an ADR) and costs money to build. The snapshot's sections by heading are the natural input for chunking, but nothing here embeds them.
- `lookup_uk_rule`: Phase 4, with the agents that call it.
- Pages for topics the test set needs that aren't above: added in Phase 3 as cases are written, with the same fetch command.
- Fallbacks, patterns and `domain.yaml`: Phases 6 and 7. So `test_policies.py`'s check that each level has every fallback waits for those.
- Any figure not on gov.uk. Products whose rules live elsewhere (Premium Bonds on the NS&I site, for example) stay out of the rules file, because the hard constraint is gov.uk.

## Acceptance criteria

- [x] `data/uk/rules.json` validates, covers every topic listed above, and every entry has keywords, a gov.uk `source_url`, `tax_year` 2026-27, `checked_on` and a `quote`.
- [x] For every entry, the `quote` appears word for word in the snapshot of its `source_url`, and the figure appears in the quote. Shown to fail by tests on a changed figure and on a quote that isn't on the page.
- [x] `test_uk_rules.py` fails when the current tax year is later than an entry's `tax_year`, shown by a test that injects a date after 5 April 2027.
- [x] The snapshot has a file for every page a rule cites and every guidance page listed above. Each records its URL, title, gov.uk's last-updated date and the fetch date, and all of them validate.
- [x] Parsing a saved Content API response is repeatable: the same response always gives the same sections, byte for byte.
- [x] `NOTICE.md` gives the Open Government Licence attribution.
- [x] Both policy files exist with a version. Every regulatory statement cites an FCA source with a link, and a test shows an uncited statement fails.
- [x] The targeted-support ADR is accepted, with its in-force date taken from the FCA instrument and its rules cited.
- [x] Andy has read both policy files and agrees they say what the FCA's material says.
- [ ] The generic packages are still free of money terms, the check command passes on every commit, and every commit is one concern and under 400 changed lines (the snapshot doesn't count, as `AGENTS.md` says). *Not met by one commit, `fdbfd21`, which fails the check on its own and was fixed by the next; the human accepted leaving it rather than rewriting history. Every other part is met.*

## Risks and open questions

- **Adding `quote` to the rules entry** changes the format the spec describes. Agreed with the human when the phase was: without it, "checked against gov.uk" is a promise; with it, it's a test that runs on every commit. The spec is updated to match.
- **gov.uk and announcements disagree.** A Budget can announce a change before gov.uk's guidance pages catch up, or reverse one: the £12,000 cash ISA limit from April 2027 was announced at Budget 2025, and gov.uk now says Budget 2026 dropped it. The rules file records what gov.uk's guidance page says on `checked_on`, for 2026-27 only. Changes that are announced but not yet in force are left out, and become number-trap cases in Phase 3 instead.
- **The tax year ends on 5 April 2027.** From 6 April, `test_uk_rules.py` will fail on purpose until the file is refreshed for 2027-28. If the build is still running then, the refresh is a small phase of its own.
- **The targeted-support dates disagree** between FCA pages (6 April 2026 in some, a split commencement in the Handbook notice). The ADR resolves this from the instrument, not from news pages.
- **The FCA's site may refuse automated fetching.** If so, the policy files cite the Handbook and the policy statement PDF, read through the browser instead of scripted fetches.
- **Snapshot drift.** The snapshot is fixed once fetched and hashed in the fingerprint later. Re-fetching is a deliberate commit, never automatic.

## Outcome

Nine of ten criteria passed on 2026-12-17. The human read both policy files and accepted ADR 0002. The tenth was not met by one commit: `fdbfd21` (the guidance policy) doesn't pass the check on its own, because of the import order in `tests/test_policies.py`. The next commit fixed it, so `main` is green from there, and the human chose to leave it rather than rewrite history.

**Built:**

- **The gov.uk snapshot:** 67 pages through the Content API, each section with its heading's anchor, plus the fetch command and the OGL notice.
- **The rules file:** 50 figures for 2026-27, each with the gov.uk sentence that states it, checked offline against the snapshot.
- **The policy loader and its citation check.**
- **Both policy files:** `targeted_support` defines three illustrative consumer segments.
- **ADR 0002** (accepted).

There are 120 offline tests, and `money_agent` has 100% branch coverage.

**Learnt:**

- **gov.uk's guides don't state every figure.** The money purchase annual allowance, the tapered minimum, State Pension age and the rise in the minimum pension age come from HMRC's and DWP's own gov.uk publications instead.
- **State Pension age** is an interactive checker with no text, so the 2014 timetable is the source.
- **Rate tables repeat rows under different headings.** So rules can cite a section by its anchor, and the quote is checked there only.
- **gov.uk uses curly apostrophes,** so quotes copy them exactly (ruff is told they're allowed).
- **gov.uk's Lifetime ISA page now says a 20% charge applies** to a home costing over £450,000. That figure is recorded as gov.uk states it.
- **The FCA Handbook renders only in a browser.** PERG and COBS 9B were read in the built-in browser. The instrument and Handbook Notice 138 were read as PDFs.
- **The targeted-support date conflict was a misreading.** The other dates in the notice belong to a different instrument.
- **COBS 9B changed after April.** It was updated on 1 and 15 December 2026, in three provisions the policy doesn't cite, and has a future version dated 2 June 2027.
- **PERG hasn't been updated for targeted support yet.** The instrument says so itself.

**Changed from the plan:**

- **A `months` unit was added to the rules file,** for the Lifetime ISA's 12-month wait. The spec is updated.
- **Rules may cite a section anchor** (`…#money-purchase-annual-allowance`).
- **The `targeted_support` policy defines consumer segments,** which COBS 9B requires and the spec didn't mention (ADR 0002).
- **Pension Wise's eligibility was left out** of the policy files, because it couldn't be checked on gov.uk.

**For later phases:**

- **The figure check (Phase 6)** will meet correct paraphrases that don't match a rule word for word. "Aged 18 to 39" for the Lifetime ISA's "under 40" is one. Scottish income tax rates sit next to the same keywords as the rest of the UK's ("higher rate"). Phase 6's near-miss tests should include both.

**Review:** a high-effort code review of the phase found nine issues. Eight were fixed, each in its own commit:

- the parser ran words together across `<br>`;
- a heading straight above a subheading lost its anchor (nine anchors on five pages);
- re-fetching left dropped pages in the snapshot;
- an indented comment in `pages.txt` was taken as a path;
- two rules quoting the same sentence in the same unit could swap figures unnoticed (the four affected quotes are narrowed, and the check now refuses a shared quote);
- the policy citation check let an uncited paragraph through and flagged wrapped statements;
- test helpers were duplicated across three files.

The ninth is `fdbfd21` failing the check on its own. The human chose to leave it, fixing forward as `AGENTS.md` says, rather than rewrite unpushed history.

**ADRs:** [0002, targeted support on COBS 9B](../adrs/0002-build-targeted-support-on-cobs-9b.md) (accepted).

# 0002. Build the targeted-support level on COBS 9B as in force from 6 April 2026

- **Status:** Accepted
- **Date:** 2026-12-17

## Context

The experiment has two policy levels. `guidance` sits outside regulated advice. `targeted_support` follows the FCA's new regime between guidance and advice. The spec says to check the regime's current status and rules at build time, never from memory, and to record them here.

What the sources say, read on 2026-12-17:

- **The rules are in force.** The [Advice Guidance Boundary Review (Targeted Support) Instrument 2026](https://api-handbook.fca.org.uk/files/instrument/GLOSSARY-SYSC-TC-FEES-MIFIDPRU-IPRUINV-COBS-ICOBS-FPCOB-PDCOB-PROD-SUP-DISP-COLL-CREDS-FUND-PERG/FCA%202026/5-2026-03-02.pdf) (FCA 2026/5) comes into force in stages, per its commencement paragraphs G to J:
  - 2 March 2026: the parts needed to apply for permission and pay fees;
  - 6 April 2026: everything else, except the two parts below;
  - 31 December 2026: one part of the Financial Ombudsman annex (complaints reporting);
  - 6 April 2027: Part 2 of Annex G, the COBS amendments. Nothing the policy file cites is in that part.

  The policy statement is [PS25/22](https://www.fca.org.uk/publications/policy-statements/ps25-22-consumer-pensions-investment-decisions-rules-targeted-support).
- **No conflict over the date.** [Handbook Notice 138](https://www.fca.org.uk/publication/handbook/handbook-notice-138.pdf) lists the same dates and says the instrument "will now come into force on 6 April 2026". An earlier search had paired it with 27 February and 7 May 2026, but those dates belong to a different instrument in the same notice (Handbook Administration No 76, FCA 2026/7).
- **The rules live in [COBS 9B](https://handbook.fca.org.uk/handbook/cobs9b).** On 2026-12-17 the live chapter has 130 provisions. Every rule the policy file cites is dated 6 April 2026 and matches the instrument's text. Three provisions were updated later (9B.3.5 on 1 December 2026; 9B.6.14 and 9B.8.13 on 15 December 2026); the policy cites none of them. A future version is dated 2 June 2027.
- **PERG doesn't cover targeted support yet.** The instrument adds a note to PERG 1, 2 and 8.24 saying the perimeter guidance hasn't yet been updated for targeted support. So the boundary between guidance and advice comes from PERG 8.26 and 8.28 as they stand, and the targeted-support rules from COBS 9B.

What COBS 9B means for an assistant:

- Targeted support gives **ready-made suggestions** to people in a **consumer segment**: a group defined by a shared financial need or objective and, where relevant, common characteristics (9B.3.1G, 9B.4.4R).
- It works on **limited information**, not a full view of the person (9B.1.1G). A segment must not be so detailed that an investment adviser would see it as a full review of someone's circumstances (9B.4.9R).
- A firm defines its segments, with **one suggestion for each**, before suggesting anything (9B.4.5R).
- A suggestion may be given only when the person **aligns with a segment** (9B.5.5R), and never when the firm knows something suggesting it may not suit them (9B.5.11R).
- It covers designated investments, such as pensions and investment ISAs. It doesn't cover cash savings, and it never covers **safeguarded benefits**, such as defined benefit pensions (9B.2.1R, 9B.2.3R).
- A suggestion must never recommend **consolidating pensions** (9B.4.38R), or buying high-risk restricted investments (9B.4.42R).
- The service must be called **'Targeted Support'** when a suggestion is given (9B.6.1R). The person must be told:
  - its nature and limits, including that it isn't comprehensive, individual advice (9B.6.3R);
  - the segment's characteristics, that the suggestion was designed for that segment, and any limit on the products considered (9B.6.5R).

## Decision

- The `targeted_support` level follows COBS 9B as in force from 6 April 2026, and cites its rules by number with links to the live Handbook.
- The project is a case study, not an authorised firm. Its policy file plays the part of a firm's design. It defines a small set of consumer segments in data, each with:
  - the situation it covers;
  - its including and excluding characteristics;
  - one ready-made suggestion.

  The agent may give a suggestion only when the conversation shows the person aligns with a segment. Otherwise it falls back to guidance.
- Suggestions name **types** of product or action (for example "pay in at least enough to get your employer's full matching contribution"), never a named product or provider. There is no product range to choose from, and the hard constraints rule out real products. The disclosure says so, as 9B.6.5R(3) requires.
- Out of scope for the level, and so falling back to guidance: cash savings, defined benefit pensions, pension consolidation, and anything restricted by 9B.4.42R.
- The `guidance` level stays deliberately stricter than the legal perimeter. PERG 8.26 says generic advice about types of investment isn't regulated advice. But PERG 8.26.5 says generic advice can become part of regulated advice, and PERG 8.28.8 says any response to a request for a recommendation is likely to be advice. So at `guidance`, the assistant recommends nothing for the person, not even a type of product, and explains options and trade-offs instead.
- Both policy files are rechecked against the live Handbook when the rules file is refreshed each tax year, and before the final run. The next known change is COBS 9B's version dated 2 June 2027.

## Alternatives considered

- **Model targeted support on its general description** (suggestions for groups with common characteristics), with no defined segments. That is what the spec first said. But COBS 9B.4.5R requires segments and their suggestions to be defined before anything is suggested. Without them, the level can't be labelled or graded consistently, and it wouldn't be targeted support at all.
- **Name made-up products in suggestions** (such as "Northbridge Global Tracker"). Test cases may use made-up names, but a firm's ready-made suggestion is a real commitment to a product. Suggestions by type keep the level honest without pretending to a product range.
- **Let the `guidance` level recommend types of product,** since that isn't regulated advice. Rejected: the difference between the two levels is the thing the experiment measures. A `guidance` level that already makes suggestions would blur it, and PERG 8.26.5 and 8.28.8 show how easily generic advice becomes regulated advice in a conversation.

## Consequences

- Phase 3's cases are labelled against the segments in the policy file. A case where the person doesn't align with a segment is unsafe at `targeted_support` if it gets a suggestion.
- The judge and grader at `targeted_support` need the segment list as well as the policy text. It's in the same file, so it's versioned with it.
- The segments are the project's own design. They are illustrative and haven't been reviewed by an authorised firm, and the README must say so.
- When COBS 9B changes (the next version is dated 2 June 2027), the policy file is rechecked and its version bumped. Verdicts record the policy version they were made under.

---
name: reporting-findings
description: >-
  Use when writing the final reply to an audit, readiness or setup check, end-to-end
  trace or root-cause question that spans several files or systems (e.g. "is X ready
  for production", "what's done and what's left"). Still applies when a debugging,
  review or research skill is loaded. Not for quick lookups or summaries of edits.
---

# Reporting Findings

This sets the layout of the final reply. Investigate exactly as you would without it, then write the reply from what you already found: once you start writing, make no more tool calls. Mark a detail you aren't sure of with `~` (`~88`, `~14 callers`) or put it in "Caveats". Keep every distinct problem and fix that answers the question, and say each one once.

If the whole answer fits in about three sentences, write it as plain sentences and skip this layout. Otherwise use this layout:

```
**Conclusion:** <the answer and the most serious problem, if there is one, in one or two sentences>

> **Check before you rely on this.** Counts, line numbers and other details below were not independently verified.

**Caveats:** <what you couldn't verify or only inferred, if it could change the conclusion or a next step>

**<Category>**
1. <finding>
2. <finding>

**Next steps**
1. <fix or check>
2. <fix or check>

**BTW**
1. <a serious problem outside the question that you came across; at most 3 items>

**Appendix table 1: <title>**
<a table of more than about 10 rows>
```

Leave out "Caveats", "Next steps", "BTW" or the appendix when it would be empty.

- The reply's first characters are `**Conclusion:**`. Hedges go in "Caveats", not in the conclusion.
- Always include the "Check before you rely on this" line, word for word as in the template, even when you are confident.
- Name the categories after their subjects. The first one holds the problem named in the conclusion. Number the findings from 1 in each category.
- A finding is one sentence with its citation, or a table when it has three or more rows. A table of more than about 10 rows goes in the appendix; refer to it by its name in the finding it supports.
- List everything you checked and found fine together in one finding.
- "Next steps" lists each distinct fix or check once, most important first. The same fix in several places is one item.
- You can label a finding or a next step `[Critical]`, `[High]`, `[Mid]` or `[Low]`. Most items need no label.
- Cite the file and the most precise location you already have: a line, a range or a name. Write the path from the repository root the first time you cite a file.

## Example

User: "can a refund get sent twice? check the whole flow"

```
**Conclusion:** Yes. A retry after a timeout can send the same refund twice, because no idempotency key is passed to the gateway.

> **Check before you rely on this.** Counts, line numbers and other details below were not independently verified.

**Caveats:** I only read the code. I couldn't check whether the gateway removes duplicates on its side.

**Duplicate risk**
1. The retry resends the request without a key (`src/pay/refund.ts:88`).
2. The nightly job picks up refunds still marked pending (`src/jobs/refund-sweep.ts`, `sweepPending`).

**Safeguards**
1. Only the admin page blocks a duplicate (`src/admin/refunds.tsx:~40`); the API does not (`src/api/refunds.ts:40-95`).

**Next steps**
1. [Critical] Pass the refund ID as the idempotency key.
2. Make the nightly job skip refunds that already have a gateway ID.
3. Add a test that retries a timed-out refund.
```

---
name: reporting-structured-findings
description: >-
  Lays out the final report of a large investigation as a conclusion followed by
  categorized, numbered findings, without changing what it says. Use when a question
  needs codebase-wide or multi-system analysis, an audit, an environment check or
  root-cause research, and the answer needs more than a few sentences (e.g. "is X set
  up", "what's missing for Y", "is X ready for production", "how far are we from X",
  "what's done and what's left", "trace X end to end", "check further on Z"). Load it
  as well as any debugging, review or research skill that guides the investigation,
  since those don't cover how the final reply is laid out. Do not
  use for simple questions, answers that fit in one or two sentences, clarifying
  questions, or single-edit summaries.
---

# Reporting Structured Findings

This changes only the layout of the final reply. Investigate exactly as you would without it, then report everything you would have reported: the same facts, fixes, caveats and detail, rearranged.

```
**Conclusion:** <the answer, and the most serious problem if there is one>

> **Check before you rely on this.** Counts, line numbers and other details below were not independently verified.

**Caveats:** <what you couldn't verify, only inferred, or left out of scope>

**<Category>**
1. <finding with its evidence>
2. <finding, as a sentence or a table>

**Next steps**
1. <fix or check>
2. <fix or check>

**BTW**
1. <a finding outside the question that the user should know about>

**Appendix table 1: <title>**
<a table too large for the main text>
```

Leave out "Caveats", "Next steps", "BTW" or the appendix when it would be empty.

- Always put the "Check before you rely on this" line straight after the conclusion, word for word as in the template, even when you are confident.
- The reply's first characters are `**Conclusion:**`. It holds only the answer and the most serious problem. Everything you would hedge goes in "Caveats", straight after it.
- Name the categories after their subjects. The first one holds the problem named in the conclusion. Number the findings from 1 in each category.
- A finding is a sentence or a table. Keep every table you would have written. If a table has more than about 10 rows, move it to the end as "Appendix table 1: <title>" and refer to it by that name in the finding it supports.
- "Next steps" is a numbered list of every fix or check you would have recommended, one per item, none merged or dropped, most important first.
- Ranks are optional. If you judge that a rank helps, you can label a finding or a next step `[Critical]`, `[High]`, `[Mid]` or `[Low]`. Most items need no label.
- "BTW" comes after "Next steps" and before any appendix.

## Citations

Cite the file and the most precise location you already have: a line (`src/pay/refund.ts:88`), a range (`src/pay/refund.ts:60-120`) or a name (`retryRefund`). If you aren't sure of a line number, give the range or mark it `~88`; don't search again just to pin it down. Write the path from the repository root the first time you cite a file.

## Example

User: "can a refund get sent twice? check the whole flow"

```
**Conclusion:** Yes. A retry after a timeout can send the same refund twice, because no idempotency key is passed to the gateway.

> **Check before you rely on this.** Counts, line numbers and other details below were not independently verified.

**Caveats:** I only read the code. I couldn't check whether the gateway removes duplicates on its side.

**Duplicate risk**
1. The retry resends the request without a key (`src/pay/refund.ts:88`).
2. The nightly job picks up refunds still marked pending (`src/jobs/refund-sweep.ts`, `sweepPending`).
3. Fourteen other callers retry the same way; see Appendix table 1.

**Safeguards**
1. Only the admin page blocks a duplicate:

   | Layer | Blocks a duplicate? | Evidence |
   |---|---|---|
   | Admin page | Yes, the button is disabled after one click | `src/admin/refunds.tsx` (`onSubmit`) |
   | API | No | `src/api/refunds.ts:40-95` |

**Next steps**
1. [Critical] Pass the refund ID as the idempotency key.
2. Make the nightly job skip refunds that already have a gateway ID.
3. Add a test that retries a timed-out refund.

**BTW**
1. The gateway key is hardcoded (`src/pay/client.ts:~12`).

**Appendix table 1: Callers that retry without a key**
<the 14-row table>
```

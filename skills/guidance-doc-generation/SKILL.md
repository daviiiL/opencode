---
name: guidance-doc-generation
description: >-
  Use when a user wants to create or revise a step-by-step guidance document,
  interactive HTML walkthrough, ADHD-friendly setup guide, or technical runbook
  with phases, checkable steps, saved progress or shared Markdown notes.
---

# Guidance document generation

Give the reader **one complete scrolling page per checklist step, in every phase**.
Use the bundled generator for a standalone HTML guide. Each step supplies its own article, navigation entry and checkbox. Keep the calm charcoal and mint palette, generous spacing and readable line length.

## Write the guide

1. Read the source material and any existing guide JSON. Carry configured facts forward as settled. Start at the next unfinished action. If a missing fact changes the procedure, check authoritative sources or ask one focused question. Never invent product labels, settings or outputs.
2. Group by outcomes. Give each step a short verb-led title and a durable unique `id`. Keep the guide ID and surviving step IDs across rewrites, moves and renames. Give a different task a new ID. Use lowercase ASCII slugs starting with a letter, up to 64 characters. Avoid personal identifiers.
3. Name the **product and interface** on every page (for example, “LibreOffice Calc → Data → AutoFilter”). Identify each switch of window, device, account role or shell in the numbered actions. Give exact menu paths, controls, values, commands, working directory and expected screen changes. Keep technical detail in view. Split long procedures at useful checkpoints.
4. Verify the **new result** with observable evidence. Describe a likely failure, safe recovery or rollback, and where to resume or stop. Explain risk before irreversible actions. Skip rechecking settled configuration.
5. Review all inputs for secrets, private URLs and personal data. Use placeholders and point readers to their password manager when needed. Keep secrets out of files, commands, logs, cookies and notes. The generator validates structure; the author reviews accuracy and sensitivity.

## Build and revise

Keep editable JSON and generated HTML together in the user's project, outside the skill. Use plain text throughout; `code` is optional literal text displayed beneath its action. Include at least two concrete actions per step. Here is a complete `guide.json`:

```json
{
  "id": "calc-inventory",
  "title": "Inspect inventory",
  "phases": [{
    "title": "Review stock",
    "steps": [{
      "id": "show-empty-stock",
      "title": "Show out-of-stock rows",
      "interface": "LibreOffice Calc → Inventory sheet",
      "goal": "Use the existing header filters to isolate items with zero units.",
      "actions": [
        {"text": "On the Inventory sheet, click the dropdown arrow in the Units header."},
        {"text": "Clear All in the value list. Tick 0 and click OK."},
        {"text": "Read the Item column for the remaining rows. Leave the quantities unchanged."}
      ],
      "verify": "Every visible Units cell below the header shows 0. Gaps in row numbers indicate hidden rows.",
      "recovery": "If 0 is missing, cancel the dropdown. Choose Data → More Filters → Reset Filter and reopen Units. If 0 is still absent, report that no numeric zero is listed."
    }]
  }]
}
```

Run from the guide directory. Set `SKILL` to this skill's base directory.

```sh
python3 "$SKILL/scripts/build.py" guide.json guide.html
```

| Situation | Action |
| --- | --- |
| Local preview requested | Reuse the guide's existing local preview. If absent, run `python3 "$SKILL/scripts/preview.py" guide.html --port 8765` on an available dedicated port. Record the exact URL for revisions. It serves only `/` on loopback. |
| First view | Use the existing tab or provide the URL. Open once only when requested. Respect headless-only work. |
| Revision | Rebuild to the same path. Refresh that same tab once, preserving the hash. If browser control is unavailable, tell the reader to refresh. Never repeat launches or restart a working preview. Protect unsaved notes before refreshing. |
| Storage | Use the same browser profile, host and port. A one-year cookie holds completed IDs; one localStorage key per guide holds Markdown on input. Browser limits, clearing site data and `file:` can prevent persistence. Notes are plain text, local to this browser origin, shared across steps. |

## Check before delivery

- Visit the first, middle and last phases, including every late step. Check for copied procedures, vague directions and missing failure paths. Each checklist link must show its own substantive page. The [template](assets/guide.html) derives all counts and routes from JSON.
- Test both selectors, direct hashes, previous/next across phases, browser Back, and check/uncheck from both controls. Page scroll percentage and completion are independent.
- Inspect narrow and wide views. Keep the grouped checklist visible in the sticky desktop sidebar and inline below the article on mobile. Avoid slides, overlays, disclosures and hidden technical details.
- In an isolated browser, test reload and revision with a changed title. Check notes across steps and storage failure warnings. Preview supports headings, lists, quotes, emphasis, code and HTTPS links. Raw HTML and image syntax stay text. Preserve DOM text rendering and the network restrictions.
- Return the source and HTML paths, preview status, checks run and any unverified instructions. Never publish or deploy a guide implicitly.

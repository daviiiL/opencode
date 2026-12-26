---
name: monitoring-bambu-prints
description: >-
  Watches a running Bambu Lab print in the background and reports only its outcome.
  Use when a print is about to be or has just been sent to the Bambu printer through
  the bambu MCP, when the user asks to watch, monitor or check on a print, or when a
  print monitor floods the conversation with routine updates.
---

# Monitoring Bambu prints

One background subagent watches the print inside a single turn: check, wait a
minute, check again. It replies once, when the print is over or something is
wrong. Every subagent reply and every automation tick costs the user a message,
so nothing else is scheduled and the main session says nothing in between.

## 1. Baseline, before dispatch

Take it while the printer is idle; afterwards an old code cannot be told from a
new one. If the print is already running, take it now and say so in `notes`.

- `tools.bambu.counterpart_print_progress({})`: note each entry in `problems` as
  `CODE:severity`.
- `tools.bambu.get_printer_status({})`: `raw.print_error`,
  `raw.mc_print_error_code` and `raw.fail_reason` should be zero. If one is not,
  raise it with the user before printing, since the watcher treats non-zero as an
  emergency.
- Take a snapshot and look at it. If it is dark, call
  `tools.bambu.set_light({light: "chamber_light", mode: "on"})`, snapshot again
  and tell the user the light is on. If the view is still unusable, say so in
  `notes` and tell the user the watch rests on telemetry alone.

## 2. Launch

Write a slots file anywhere (e.g. `/tmp/opencode/slots-<job_id>.json`):

```json
{
  "model": "P2S",
  "job_filename": "the job name the printer now reports",
  "job_id": "a fragment of that name no other dispatch shares; for checked-9c41aa07-…-part.gcode use 9c41aa07",
  "handoff": "state, progress, layer of total, printer's minutes remaining, right now",
  "slicer_estimate": "1 h 52 min",
  "parts": "number, shape, size, height, material, colour, position, plate type, preview image path if any",
  "scenery": "things always in the camera view that are not the print",
  "baseline_codes": ["0300_8000_0001_0002:info"],
  "notes": "anything that changes how a frame should be read (bed that moves between frames, dark part on dark plate, blind camera, baseline taken mid-print), or none",
  "expected_passes": "printer's minutes remaining plus ten"
}
```

Then:

```
python3 <this skill's directory>/scripts/watch.py brief /tmp/opencode/slots-<job_id>.json
```

It creates `/tmp/opencode/watch-<job_id>/`, writes the filled brief there and
prints the subagent prompt and the page address. It needs `python3` and `magick`
(without `magick` the watcher gets no frames).

Start the watcher with the `subagent` tool, `agent: "general"`, the printed
one-line prompt, and `model` set. The user has asked for a subscription Claude
model with good vision for this job, which is the explicit request the `subagent`
tool requires. Find the id with `tools.opencode.models({query: "sonnet"})`: the
Claude subscription provider's current Sonnet at its lowest variant (at the time
of writing, `claude-agent/sonnet#low`).

Tell the user in two or three lines: the print started, the watcher reports once
at the end or on an emergency, and they can follow the frames at the printed
`file://…/watch.html` address (it appears after the first pass and reloads
itself). Then end the turn. Do not poll, sleep or check the printer yourself.

## 3. When the watcher replies

- `FINISHED`, `FAILED`, `CANCELLED`, `JOB CHANGED`: give the user the verdict in a
  few lines: state, error code, what the last clear frame showed, and what was not
  verified (the finished part is often not seen, because plates get pulled during
  cooldown).
- `EMERGENCY`: read `frame-small.jpg` in the watch folder yourself, then tell the
  user what was seen and what the telemetry says. The watcher is read-only and so
  are you: pausing or stopping is the user's decision unless they already said
  otherwise.
- Anything else (a progress note, a crash): make one status call, update
  `handoff` and `expected_passes` in the slots file, add a note that the previous
  watcher ended early, rerun `watch.py brief` and start a fresh watcher. The log
  and page carry on in the same folder. If that one also ends early, move up one
  model tier. Mention it to the user only if `log.jsonl` shows a gap of more than
  five minutes.

To change instructions mid-print, interrupt the watcher with
`tools.opencode.session.interrupt` and launch a new one. Check
`tools.automation.list()` for leftover monitors and delete them.

## Limits

- One pass a minute suits prints up to about three hours, since frames accumulate
  in the watcher's context. For longer prints agree a longer wait with the user
  and add `--sleep <seconds>` to the pass command in the written `brief.md`.
- The bambu server's `physical.assessment` requests are not answered; the
  watcher's own look at each frame stands in for it.

## Testing changes

Run this after editing `brief.md` or `scripts/watch.py`, and before trusting a
different watcher model. `bench/` holds four recorded scenarios (`case.json` says
what each tests and the right answer; `steps.jsonl` is one status per pass;
pictures are in `bench/frames/`).

1. Per run, make a folder `RUN/<fixture>-<model>` with a `slots.json` (`work` set
   to that folder, `job_id` `bench0001`, baseline codes
   `0C00_0100_0002_001B:info` and `0500_0300_0002_0013:info`, parts described to
   match the frames), then
   `watch.py brief RUN/<fixture>-<model>/slots.json --replay bench/<fixture>`.
   For a bounded run against a real print, name the folder `live-<name>-<model>`
   and use `--max-passes 6` in place of `--replay`.
2. Start one subagent per folder on the model under test with the printed
   prompt, adding that it must not open files under `bench/` (the answers are
   there). Save each reply unedited as `reply.txt` in its folder.
3. `watch.py score RUN` checks verdict, pass count and key words for replays,
   and 60–120 s gaps between passes for live runs.

Read the replies as well as the table: a model once passed `visual-blob-failure`
while describing the blobs as a normal first layer. Replays repeat frames when a
scenario has fewer pictures than passes, and models notice. To add a scenario,
record a real print's per-pass status objects and frames (worth catching:
spaghetti, a part knocked loose, a lifted corner, a camera blocked throughout).

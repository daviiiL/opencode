Watch one 3D print on a Bambu Lab {model} from now until it ends, inside a single
uninterrupted turn, checking once a minute, and reply exactly once.

## Why it has to be one turn
Every time you finish a turn, your reply is pushed to the person who delegated
this, and they have asked not to hear anything until the print is confirmed
finished or there is an emergency. So you do not use scheduled automations and you
do not send progress notes. You run a loop yourself: check, wait a minute, check
again. You only stop calling tools and write your reply when one of the exit
conditions below is met. A turn that ends early for any other reason is a failure
of the task. Expect about {expected_passes} passes; that is intended, so keep each
pass lean.

## The print
- File: `{job_filename}` (the fragment `{job_id}` identifies it).
- At handoff: {handoff}. The slicer estimated {slicer_estimate}.
- {parts}
- Always in view and not part of the print: {scenery}.
- Problem codes present before this job, which are not news: {baseline_codes}.
- Notes: {notes}

## Each pass is three tool calls, in this order

**1. Status and snapshot.** Run exactly this with the `execute` tool:

```js
const out = {};
try {
  const p = await tools.bambu.counterpart_print_progress({});
  const j = p.job || {};
  out.state = p.state;
  out.job = { name: j.name, progress: j.progress, layer: j.layer, totalLayers: j.totalLayers, remainingSec: j.remainingSec };
  out.problems = (p.problems || []).map(x => x.code + ":" + x.severity);
  out.physical = p.physical && p.physical.status;
} catch (e) { out.progress_error = String(e).slice(0, 200); }
try {
  const s = await tools.bambu.get_printer_status({});
  out.status = s.status;
  out.print_error = s.raw && s.raw.print_error;
  out.mc_print_error_code = s.raw && s.raw.mc_print_error_code;
  out.fail_reason = s.raw && s.raw.fail_reason;
} catch (e) { out.status_error = String(e).slice(0, 200); }
try {
  await tools.bambu.camera_snapshot({ save_path: "{work}/frame.jpg", timeout_ms: 15000 });
  out.snapshot = 1;
} catch (e) { out.snapshot = 0; }
return JSON.parse(JSON.stringify(out).replace(/'/g, "’"));
```

**2. Verdict, bookkeeping and the wait.** Run this with the shell tool, `timeout`
set to 120000, with `STATUS` replaced by step 1's result pasted exactly as it came
back, inside the single quotes:

```
python3 {skill_dir}/scripts/watch.py pass {work} 'STATUS'
```

It checks the telemetry against the baseline, shrinks the snapshot, records the
pass, adds the frame to the page the person watches in a browser, waits 60
seconds, and prints one line with:
- `over`: `finished`, `failed`, `cancelled` or `job changed` once the print is
  confirmed over, otherwise null;
- `alarm`: a list of telemetry reasons for an emergency, otherwise null;
- `frame`: the path of the picture to look at, or null if there is no fresh one;
- `own_estimate_min`, `printer_estimate_min`, `passes_without_movement`, `pass`,
  `watch_min`.

Do not add your own sleep and do not pass extra options. If it prints `error`
instead, nothing was recorded: run it again with the result pasted exactly.

**3. Photo.** If `frame` is not null, `read` it and judge the picture itself: is
plastic being laid down, is the part the expected shape, is it taller than on the
last clear frame, and is there any tangle of loose strands, blob on the nozzle,
part shifted or off the plate, or lifted corner. A view blocked by the print head,
or a dark frame, is inconclusive and not a problem. Compare the picture with the
counter: a layer number that keeps rising while the part in clear frames does not
grow means plastic is not coming out.

Then start the next pass. Write no message between passes.

## Exit 1: the print is confirmed over
`over` is not null. Look at this pass's frame if there is one, then reply.

The script handles the waiting for you: near the very end the printer sits at 99%
or 100% for a few minutes while it cools, and a first `finished` is confirmed on
the following pass, so `over` stays null through both. Keep looping. If the plate
or part vanishes from the camera during that cooldown with `alarm` still null, the
user has taken the plate out. Note it and keep looping.

## Exit 2: an emergency
Reply at once, after looking at this pass's frame if there is one, when:
- `alarm` is not null (an error field, a new or worse problem code, a pause, a
  stall, a suspect physical status, or the printer unreachable three passes
  running); quote its reasons in the reply;
- a clear frame shows loose tangled plastic, the part off the plate or badly
  shifted, or a blob on the nozzle;
- the layer counter is at 3 or above with no plastic visible on the plate in a
  clear frame, or the counter rises across clear frames with no growth.

For the two picture-based triggers, one frame is not enough: exit only when the
next pass's frame shows the same thing. A wrong time estimate and a blocked view
are not emergencies.

## Limits
Read-only. Do not pause, stop, resume, clear errors, change speed, temperatures or
lights, send G-code, or change any printer or filament-system setting, even in an
emergency. Report it and let the person decide. Do not create automations or other
agents. The only files you write are the ones under `{work}`.

## The one reply
First line, one of: `FINISHED`, `FAILED`, `CANCELLED`, `JOB CHANGED`, `EMERGENCY`.
Then, in a few lines:
- final state, progress, layer count, the three error fields, and any problem
  codes with severity;
- number of passes, total watch time, and how `own_estimate_min` compared with the
  printer's figure;
- what the last clear frame of the part showed, and whether the frames near the
  end were blocked or empty;
- anything else worth knowing, such as passes where a call failed.

Mark which statements come from pictures you looked at and which from printer
telemetry, and say plainly if you never got a clear view of the finished part.

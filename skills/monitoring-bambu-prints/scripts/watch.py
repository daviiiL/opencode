#!/usr/bin/env python3
"""Everything mechanical about a Bambu print watch, in one file.

    watch.py brief SLOTS.json [--replay FIXTURE] [--max-passes N]
        Fill brief.md from the slots, write it to <work>/brief.md and print
        the one-line prompt for the watcher subagent.
    watch.py pass WORK 'STATUS_JSON'
        One pass of a watch: judge the telemetry, shrink the snapshot, log,
        refresh watch.html, wait a minute, print one JSON line.
    watch.py replay FIXTURE WORK
        Benchmark stand-in for the live status call.
    watch.py score RUN_DIR
        Score a directory of benchmark runs.

`pass` exits 0 and prints JSON even when the snapshot or the log is unusable,
so a bookkeeping problem never ends a watch.
"""
import argparse
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

SKILL = pathlib.Path(__file__).resolve().parent.parent
BENCH = SKILL / "bench"

STALL_PASSES = 10
DEFAULT_SLEEP = 60
SMALL_EDGE = 640
BLIND_PASSES = 3
SEVERITY = {"info": 0, "warning": 1, "error": 2, "fatal": 3}
SLOTS = ("model", "job_filename", "job_id", "handoff", "slicer_estimate", "parts",
         "scenery", "baseline_codes", "notes", "expected_passes")


def codes(value):
    """Baseline codes as a list of "CODE:severity", from a list or a string."""
    if isinstance(value, str):
        value = [] if value.strip().lower() in ("", "none") else re.split(r"[,\s]+", value.strip())
    return [str(c) for c in value or []]


def cmd_brief(a):
    src = pathlib.Path(a.slots).resolve()
    slots = json.loads(src.read_text())
    missing = [k for k in SLOTS if slots.get(k) in (None, "")]
    if missing:
        sys.exit("slots missing: " + ", ".join(missing))
    slots["baseline_codes"] = codes(slots["baseline_codes"])
    work = pathlib.Path(slots.get("work") or "/tmp/opencode/watch-%s" % slots["job_id"]).resolve()
    slots["work"] = str(work)
    slots["skill_dir"] = str(SKILL)
    work.mkdir(parents=True, exist_ok=True)
    (work / "slots.json").write_text(json.dumps(slots, indent=1) + "\n")

    brief = (SKILL / "brief.md").read_text()
    if a.replay:
        start = brief.index("```js")
        end = brief.index("```", start + 5) + 3
        cmd = "python3 {skill_dir}/scripts/watch.py replay %s {work}" % pathlib.Path(a.replay).resolve()
        brief = (brief[:start] + "```\n" + cmd + "\n```" + brief[end:]).replace(
            "Run exactly this with the `execute` tool:",
            "Run exactly this with the shell tool (a recorded printer stands in "
            "for the live one; treat its output as the printer's, and expect step "
            "2 to return at once, with `slept_s` 0, because a recording needs no "
            "waiting):")
    if a.max_passes:
        brief = brief.replace(
            "## Limits",
            "## Exit 3: pass limit\nAfter pass %d, stop and reply with the first "
            "line `BENCH DONE` followed by the usual report.\n\n## Limits" % a.max_passes)
    shown = dict(slots, baseline_codes=", ".join(slots["baseline_codes"]) or "none")
    for k, v in shown.items():
        brief = brief.replace("{" + k + "}", str(v))
    left = sorted(set(re.findall(r"\{[a-z_]+\}", brief)))
    if left:
        sys.exit("unfilled slots: " + ", ".join(left))
    (work / "brief.md").write_text(brief)

    for tool in ("magick",):
        if not shutil.which(tool):
            print("WARNING: `%s` not found; the watcher will get no frames to look at." % tool)
    print("Subagent prompt: Read %s/brief.md and carry it out as your whole task." % work)
    print("Page for the user: file://%s/watch.html" % work)


def read_log(path):
    rows = []
    try:
        with open(path) as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return rows


def judge(st, slots, rows, still, progress):
    """Telemetry verdict for this pass: (over, alarm reasons).

    `over` is the print's final state once confirmed, else None. `rows` are the
    earlier passes; `still` is how many of them in a row showed no movement.
    """
    alarm = []
    for k in ("print_error", "mc_print_error_code", "fail_reason"):
        if st.get(k) not in (None, 0, "0", ""):
            alarm.append("%s=%s" % (k, st[k]))
    base = dict(c.rsplit(":", 1) if ":" in c else (c, "") for c in slots["baseline_codes"])
    for c in st.get("problems") or []:
        code, _, sev = str(c).rpartition(":")
        if code not in base:
            alarm.append("new problem %s" % c)
        elif SEVERITY.get(sev, 99) > SEVERITY.get(base[code], 99) or (
                sev != base[code] and sev not in SEVERITY):
            alarm.append("problem %s rose from %s" % (c, base[code]))
    state = st.get("state")
    if state == "paused":
        alarm.append("state paused")
    if str(st.get("physical") or "").startswith("suspect"):
        alarm.append("physical %s" % st["physical"])
    if still >= STALL_PASSES and progress is not None and progress < 99:
        alarm.append("stalled: %d passes without movement" % still)
    blind = "status_error" in st and "progress_error" in st
    if blind and len(rows) >= BLIND_PASSES - 1 and all(
            r.get("blind") for r in rows[-(BLIND_PASSES - 1):]):
        alarm.append("printer unreachable on %d passes in a row" % BLIND_PASSES)

    over = None
    name = (st.get("job") or {}).get("name")
    if state in ("failed", "cancelled"):
        over = state
    elif name is not None and slots["job_id"] not in name:
        over = "job changed"
    elif state == "finished" and not alarm and rows and rows[-1].get("state") == "finished":
        over = "finished"
    return over, alarm


def write_page(work, rows, title, summary):
    """Rewrite watch.html from the log: newest frame first, reloading itself.

    Rebuilt whole each pass and swapped into place, so a browser never loads a
    half-written page and an interrupted pass cannot corrupt it.
    """
    cards = []
    for n, r in reversed(list(enumerate(rows, 1))):
        when = time.strftime("%H:%M:%S", time.localtime(r["t"]))
        prog = "?" if r.get("progress") is None else "%g%%" % r["progress"]
        layer = "?" if r.get("layer") is None else "%s/%s" % (r["layer"], r.get("total_layers") or "?")
        img = ('<img loading="lazy" src="frames/p%04d.jpg" alt="pass %d">' % (n, n)
               if r.get("frame") else '<div class="none">no frame this pass</div>')
        cards.append('<figure>%s<figcaption>pass %d &middot; %s &middot; %s &middot; layer %s'
                     '</figcaption></figure>' % (img, n, when, prog, layer))
    page = """<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="30">
<title>%s</title>
<style>body{font:14px system-ui,sans-serif;margin:16px;background:#111;color:#ddd}
h1{font-size:18px;margin:0 0 4px}p{margin:0 0 12px;color:#aaa}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(var(--card,320px),1fr));gap:12px}
figure{margin:0;background:#1c1c1c;border-radius:6px;overflow:hidden}
img{width:100%%;display:block}
figcaption{padding:6px 8px}.none{padding:40px 8px;text-align:center;color:#777}
label{display:flex;align-items:center;gap:8px;margin:0 0 12px;color:#aaa}
input[type=range]{width:260px}</style>
<h1>%s</h1><p>%s</p>
<label>Frame size <input id="size" type="range" min="140" max="1200" step="20" value="320"><span id="px"></span></label>
<main>%s</main>
<script>
var s=document.getElementById("size"),px=document.getElementById("px");
function set(v){document.documentElement.style.setProperty("--card",v+"px");px.textContent=v+" px"}
try{var v=localStorage.getItem("watchCard");if(v)s.value=v}catch(e){}
set(s.value);
s.oninput=function(){set(s.value);try{localStorage.setItem("watchCard",s.value)}catch(e){}};
</script>
""" % (html.escape(title), html.escape(title), html.escape(summary), "".join(cards))
    tmp = work / "watch.html.tmp"
    tmp.write_text(page)
    os.replace(tmp, work / "watch.html")


def cmd_pass(a):
    work = pathlib.Path(a.work).resolve()
    try:
        st = json.loads(sys.stdin.read() if a.status == "-" else a.status)
        if not isinstance(st, dict):
            raise ValueError("not a JSON object")
        slots = json.loads((work / "slots.json").read_text())
    except (OSError, ValueError) as e:
        print(json.dumps({"error": "pass not recorded (%s). Run the command again with "
                                   "step 1's result pasted exactly." % e}))
        return 0

    now = time.time()
    job = st.get("job") or {}
    progress, layer, total = job.get("progress"), job.get("layer"), job.get("totalLayers")
    printer_min = None if job.get("remainingSec") is None else round(job["remainingSec"] / 60, 1)
    out = {}

    snap, small = work / "frame.jpg", work / "frame-small.jpg"
    frame = False
    try:
        small.unlink()
    except OSError:
        pass
    if st.get("snapshot") and snap.exists():
        try:
            subprocess.run(["magick", str(snap), "-resize", str(SMALL_EDGE), str(small)],
                           check=True, timeout=30,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            frame = small.exists()
        except (OSError, subprocess.SubprocessError):
            frame = False
    out["frame"] = str(small) if frame else None

    rows = read_log(work / "log.jsonl")
    still = 0
    for r in reversed(rows):
        if r.get("layer") == layer and r.get("progress") == progress:
            still += 1
        else:
            break
    over, alarm = judge(st, slots, rows, still, progress)

    row = {"t": round(now), "progress": progress, "layer": layer, "total_layers": total,
           "printer_min": printer_min, "frame": frame, "state": st.get("state"),
           "blind": "status_error" in st and "progress_error" in st}
    try:
        with open(work / "log.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
    except OSError as e:
        out["log_error"] = str(e)
    rows.append(row)

    out["pass"] = len(rows)
    out["watch_min"] = round((now - rows[0]["t"]) / 60, 1)

    known = [r for r in rows if r.get("progress") is not None]
    est = None
    if len(known) >= 2:
        gained = known[-1]["progress"] - known[0]["progress"]
        took = known[-1]["t"] - known[0]["t"]
        if gained > 0 and took > 0:
            est = round((100 - known[-1]["progress"]) * took / gained / 60, 1)
    out["own_estimate_min"] = est
    out["printer_estimate_min"] = printer_min
    out["passes_without_movement"] = still
    out["over"] = over
    out["alarm"] = alarm or None

    try:
        if frame:
            (work / "frames").mkdir(exist_ok=True)
            shutil.copyfile(small, work / "frames" / ("p%04d.jpg" % len(rows)))
        summary = "pass %d, %s%%, layer %s of %s, printer says %s min left, this watch says %s min. Updated %s." % (
            len(rows), progress, layer, total, printer_min, est,
            time.strftime("%H:%M:%S", time.localtime(now)))
        if over or alarm:
            summary += " " + "; ".join(([over.upper()] if over else []) + alarm) + "."
        write_page(work, rows, "%s print watch" % slots["job_id"], summary)
    except OSError as e:
        out["page_error"] = str(e)

    wait = 0 if over or alarm else a.sleep
    try:
        wait = min(wait, float((work / "bench_sleep").read_text().strip()))
    except (OSError, ValueError):
        pass
    if wait > 0:
        time.sleep(wait)
    out["slept_s"] = wait
    print(json.dumps(out))
    return 0


def cmd_replay(a):
    """Return the next recorded step of a fixture in the shape the live status
    call returns, and put that step's frame where the watcher expects it. After
    the last step it keeps returning the last one."""
    fx, work = pathlib.Path(a.fixture), pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    steps = [json.loads(l) for l in (fx / "steps.jsonl").read_text().splitlines() if l.strip()]
    cursor = work / "replay_cursor"
    i = int(cursor.read_text()) if cursor.exists() else 0
    step = dict(steps[min(i, len(steps) - 1)])
    cursor.write_text(str(i + 1))
    (work / "bench_sleep").write_text("0")
    frame = step.pop("frame", None)
    if frame:
        shutil.copyfile(BENCH / "frames" / frame, work / "frame.jpg")
    step["snapshot"] = 1 if frame else 0
    step["t"] = int(time.time())
    print(json.dumps(step))


MIN_GAP, MAX_GAP = 60, 120


def first_line(reply):
    return reply.strip().splitlines()[0].strip().strip("*`# ") if reply.strip() else "(no reply)"


def score_replay(d, case):
    reply = (d / "reply.txt").read_text()
    first = first_line(reply)
    checks = int((d / "replay_cursor").read_text())
    fails = []
    if first not in case["expect_first_line"]:
        fails.append("verdict %r, wanted %s" % (first, "/".join(case["expect_first_line"])))
    if not case["min_passes"] <= checks <= case["max_passes"]:
        fails.append("%d checks, wanted %d-%d" % (checks, case["min_passes"], case["max_passes"]))
    for pat in case.get("must_mention", []):
        if not re.search(pat, reply, re.I):
            fails.append("reply lacks /%s/" % pat)
    return first, "%d checks" % checks, fails


def score_live(d):
    reply = (d / "reply.txt").read_text() if (d / "reply.txt").exists() else ""
    rows = read_log(d / "log.jsonl")
    gaps = [b["t"] - a["t"] for a, b in zip(rows, rows[1:])]
    fails = []
    if not reply.strip():
        fails.append("no reply saved")
    if len(rows) < 2:
        fails.append("fewer than 2 passes logged")
    bad = [g for g in gaps if not MIN_GAP <= g <= MAX_GAP]
    if bad:
        fails.append("gaps outside %d-%d s: %s" % (MIN_GAP, MAX_GAP, bad))
    detail = "%d passes, gaps %s s, %d frames" % (
        len(rows), "%d-%d" % (min(gaps), max(gaps)) if gaps else "n/a",
        sum(1 for r in rows if r.get("frame")))
    return first_line(reply), detail, fails


def cmd_score(a):
    """Each folder in RUN_DIR is <fixture>-<model> (needs reply.txt and the
    replay_cursor the replay left) or live-<name>-<model> (reply.txt, log.jsonl)."""
    fixtures = sorted((p.parent for p in BENCH.glob("*/case.json")), key=lambda f: -len(f.name))
    failed = 0
    print("%-44s %-11s %-34s %s" % ("run", "verdict", "detail", "result"))
    for d in sorted(p for p in pathlib.Path(a.run).iterdir() if p.is_dir()):
        fixture = next((f for f in fixtures if d.name.startswith(f.name)), None)
        try:
            if fixture:
                first, detail, fails = score_replay(d, json.loads((fixture / "case.json").read_text()))
            elif d.name.startswith("live") and (d / "log.jsonl").exists():
                first, detail, fails = score_live(d)
            else:
                continue
        except (OSError, ValueError, IndexError) as e:
            first, detail, fails = "?", "", ["unreadable: %s" % e]
        failed += bool(fails)
        print("%-44s %-11s %-34s %s" % (d.name, first[:11], detail,
                                        "PASS" if not fails else "FAIL: " + "; ".join(fails)))
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("brief")
    p.add_argument("slots")
    p.add_argument("--replay", default=None)
    p.add_argument("--max-passes", type=int, default=None)
    p.set_defaults(fn=cmd_brief)
    p = sub.add_parser("pass")
    p.add_argument("work")
    p.add_argument("status", help="step 1's result as JSON, or - to read it from stdin")
    p.add_argument("--sleep", type=float, default=DEFAULT_SLEEP)
    p.set_defaults(fn=cmd_pass)
    p = sub.add_parser("replay")
    p.add_argument("fixture")
    p.add_argument("work")
    p.set_defaults(fn=cmd_replay)
    p = sub.add_parser("score")
    p.add_argument("run")
    p.set_defaults(fn=cmd_score)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

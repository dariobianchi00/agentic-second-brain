"""Regression tests for gate.py. Run: python3 -I agents/scheduler/test_gate.py"""
import json, os, subprocess, sys, tempfile

GATE = os.environ.get("GATE_PY") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate.py")

def due(schedule, last, now, state=None, env=None):
    """state: dict written to a temp attempts.json (None = no state file)."""
    reg = f"# reg\n\n### t\n- **Schedule:** `{schedule}`\n- **Enabled:** true\n- **Last run:** {last}\n"
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(reg)
    st = os.path.join(tempfile.mkdtemp(), "attempts.json")
    if state is not None:
        with open(st, "w") as s:
            json.dump(state, s)
    run_env = dict(os.environ, **(env or {}))
    run_env.pop("SCHED_STATE_FILE", None)
    out = subprocess.run([sys.executable, GATE, f.name, now, "--state", st],
                         capture_output=True, text=True, env=run_env).stdout
    os.unlink(f.name)
    return out.strip() == "t"

# 2026-10-12 = Monday, 10-13 Tue, 10-17 Sat, 10-18 Sun, 11-01 Sun
CASES = [
    # weekdays 1-5: the bug — must fire Tue-Fri, not only Mon
    ("0 9 * * 1-5", "2026-10-12T09:09:00+08:00", "2026-10-13T09:07:00+08:00", True),
    ("0 9 * * 1-5", "2026-10-12T09:09:00+08:00", "2026-10-16T10:07:00+08:00", True),
    ("0 9 * * 1-5", "2026-10-13T09:07:00+08:00", "2026-10-13T15:07:00+08:00", False),  # once per day
    ("0 9 * * 1-5", "2026-10-13T09:07:00+08:00", "2026-10-14T08:07:00+08:00", False),  # before slot
    ("0 9 * * 1-5", "2026-10-16T09:07:00+08:00", "2026-10-17T09:07:00+08:00", False),  # Saturday
    # single weekday
    ("0 8 * * 1", "2026-10-05T08:07:00+08:00", "2026-10-12T08:07:00+08:00", True),
    ("0 8 * * 1", "2026-10-12T08:07:00+08:00", "2026-10-13T08:07:00+08:00", False),
    # daily
    ("0 7 * * *", "2026-10-15T07:07:00+08:00", "2026-10-16T07:07:00+08:00", True),
    ("0 7 * * *", "2026-10-16T08:21:36+08:00", "2026-10-16T12:07:00+08:00", False),
    # weekend list
    ("0 10 * * 0,6", "2026-10-17T10:07:00+08:00", "2026-10-18T10:07:00+08:00", True),
    # monthly
    ("0 9 1 * *", "never", "2026-11-01T09:07:00+08:00", True),
    ("0 9 1 * *", "2026-11-01T09:07:00+08:00", "2026-11-01T18:07:00+08:00", False),
    ("0 9 1 * *", "never", "2026-11-02T09:07:00+08:00", True),  # 7-day look-back catches up 11-01
    # never run, before / after slot
    ("0 9 * * 1-5", "never", "2026-10-13T08:07:00+08:00", True),  # never-run catches up Mon 10-12 slot
    ("0 9 * * 1-5", "never", "2026-10-13T09:07:00+08:00", True),
    # two slots a day: each fires once
    ("0 9,14 * * *", "2026-10-13T09:07:00+08:00", "2026-10-13T14:07:00+08:00", True),
    ("0 9,14 * * *", "2026-10-13T14:07:00+08:00", "2026-10-13T16:07:00+08:00", False),
    # look-back: missed slots within 7 days (today included) are caught up
    ("0 8 * * 1", "2026-10-05T08:07:00+08:00", "2026-10-13T10:07:00+08:00", True),   # Mon missed, Tue
    ("0 8 * * 1", "2026-10-05T08:07:00+08:00", "2026-10-14T07:07:00+08:00", True),   # Mon missed, Wed
    ("0 8 * * 1", "2026-10-13T10:07:00+08:00", "2026-10-14T07:07:00+08:00", False),  # already caught up
    ("0 9 1 * *", "2026-10-01T09:07:00+08:00", "2026-11-07T09:07:00+08:00", True),   # 6 days after
    ("0 9 1 * *", "2026-10-01T09:07:00+08:00", "2026-11-08T09:07:00+08:00", False),  # 7 days after: out of window
    ("0 7 * * *", "2026-10-15T07:07:00+08:00", "2026-10-17T06:07:00+08:00", True),   # yesterday missed, before today's slot
    ("0 7 * * *", "2026-10-17T06:07:00+08:00", "2026-10-17T06:37:00+08:00", False),  # caught up, no refire
    ("0 7 * * *", "2026-10-17T06:07:00+08:00", "2026-10-17T07:07:00+08:00", True),   # today's slot is a distinct slot
    ("0 9 * * 1-5", "2026-10-15T09:07:00+08:00", "2026-10-17T11:07:00+08:00", True),  # Sat, Fri missed
    ("0 9 * * 1-5", "2026-10-16T12:07:00+08:00", "2026-10-18T11:07:00+08:00", False), # Sun, Fri done
]

# retry cap: (schedule, last, now, state, env, want). Slot keys are ISO minutes.
SLOT = "2026-10-17T07:00+08:00"
CAP_CASES = [
    ("0 7 * * *", "2026-10-16T07:07:00+08:00", "2026-10-17T07:37:00+08:00", {"t": {"slot": SLOT, "attempts": 3}}, None, False),  # cap hit
    ("0 7 * * *", "2026-10-16T07:07:00+08:00", "2026-10-17T07:37:00+08:00", {"t": {"slot": SLOT, "attempts": 5}}, None, False),  # over cap
    ("0 7 * * *", "2026-10-16T07:07:00+08:00", "2026-10-17T07:37:00+08:00", {"t": {"slot": SLOT, "attempts": 2}}, None, True),   # under cap
    ("0 7 * * *", "2026-10-16T07:07:00+08:00", "2026-10-18T07:07:00+08:00", {"t": {"slot": SLOT, "attempts": 3}}, None, True),   # next slot: fresh
    ("0 7 * * *", "2026-10-16T07:07:00+08:00", "2026-10-17T07:37:00+08:00", {"t": {"slot": SLOT, "attempts": 0, "done": True}}, None, False),  # done
    ("0 7 * * *", "2026-10-16T07:07:00+08:00", "2026-10-17T07:37:00+08:00", {"other": {"slot": SLOT, "attempts": 9}}, None, True),  # other task
    ("0 7 * * *", "2026-10-16T07:07:00+08:00", "2026-10-17T07:37:00+08:00", {"t": {"slot": SLOT, "attempts": 3}}, {"SCHED_MAX_ATTEMPTS": "5"}, True),  # cap override
    ("0 7 * * *", "2026-10-16T07:07:00+08:00", "2026-10-17T07:37:00+08:00", "corrupt", None, True),  # bad state fails open
    ("0 7 * * 1", "2026-10-05T08:07:00+08:00", "2026-10-14T07:07:00+08:00", {"t": {"slot": "2026-10-12T07:00+08:00", "attempts": 3}}, None, False),  # caught-up weekly slot capped
    ("0 7 * * *", "2026-10-17T07:09:00+08:00", "2026-10-17T07:37:00+08:00", {"t": {"slot": SLOT, "attempts": 1}}, None, False),  # Last run wins
]

fails = 0
for sched, last, now, want in CASES:
    got = due(sched, last, now)
    if got != want:
        fails += 1
        print(f"FAIL  {sched!r:16} last={last} now={now}: want {want}, got {got}")
for sched, last, now, state, env, want in CAP_CASES:
    got = due(sched, last, now, state, env)
    if got != want:
        fails += 1
        print(f"FAIL  cap {sched!r:16} now={now} state={state} env={env}: want {want}, got {got}")
# `Only if: open-handoff <Agent>` — a temp workspace with HANDOFFS.md + inbox
def due_only_if(handoffs, inbox, cond="`open-handoff Writer`", flat=False):
    """flat=False: multi-domain (`_commons/work/`, `work/writer/`); flat=True: single-domain."""
    base = tempfile.mkdtemp()
    commons = os.path.join(base, "_commons") if flat else os.path.join(base, "_commons", "work")
    agent = os.path.join(base, "writer") if flat else os.path.join(base, "work", "writer")
    os.makedirs(commons)
    os.makedirs(os.path.join(agent, "memory", "scheduled"))
    if handoffs is not None:
        open(os.path.join(commons, "HANDOFFS.md"), "w").write(handoffs)
    open(os.path.join(agent, "memory", "scheduled", "inbox.md"), "w").write(inbox)
    reg = os.path.join(base, "scheduled-tasks.md")
    open(reg, "w").write(f"# reg\n\n### t\n- **Schedule:** `0 9-19 * * 1-5`\n- **Only if:** {cond}\n- **Enabled:** true\n- **Last run:** never\n")
    env = dict(os.environ); env.pop("SCHED_STATE_FILE", None)
    out = subprocess.run([sys.executable, GATE, reg, "2026-10-13T10:07:00+08:00", "--state", os.path.join(base, "a.json")],
                         capture_output=True, text=True, env=env).stdout
    return out.strip() == "t"

H_OPEN = "# H\n\n## Open\n\n## 2026-10-23 — Planner → Writer — HANDOFF — Playbook v1   [STATUS: open]\nbody\n\n## Closed (fortnight)\n"
ONLY_IF_CASES = [
    (H_OPEN, "", "`open-handoff Writer`", True),                                   # open handoff, nothing drafted
    (H_OPEN, "- UNPROCESSED — draft RETURN — Playbook v1", "`open-handoff Writer`", False),  # RETURN already drafted
    (H_OPEN.replace("[STATUS: open]", "[STATUS: closed 2026-10-24 by Planner]"), "", "`open-handoff Writer`", False),
    (H_OPEN.replace("→ Writer", "→ Builder"), "", "`open-handoff Writer`", False),  # addressed to someone else
    ("# H\n\n## Open\n\n## Closed\n\n## 2026-10-01 — Planner → Writer — HANDOFF — Old   [STATUS: open]\n", "", "`open-handoff Writer`", False),  # under Closed
    (H_OPEN.replace("[STATUS: open]", "[STATUS: open — Writer to start Mon]"), "", "`open-handoff Writer`", True),  # text after open
    (None, "", "`open-handoff Writer`", False),                                    # no HANDOFFS.md = fail closed
    (H_OPEN, "", "`something-else`", False),                                       # unknown condition = fail closed
    ("# H\n\n## 2026-11-15 — Planner → Writer — HANDOFF — X   [STATUS: open]\n", "", "`open-handoff Writer`", True),   # no Open/Closed sections
    ("# H\n\n## 2026-11-15 — Planner → Writer — HANDOFF — X   [STATUS: closed 2026-11-15]\n", "", "`open-handoff Writer`", False),
]
for flat in (False, True):  # multi-domain and single-domain layouts
    for h, inbox, cond, want in ONLY_IF_CASES:
        got = due_only_if(h, inbox, cond, flat)
        if got != want:
            fails += 1
            print(f"FAIL  only-if flat={flat} cond={cond} inbox={inbox[:20]!r}: want {want}, got {got}")
import importlib.util
sys.dont_write_bytecode = True
_s = importlib.util.spec_from_file_location("g", GATE); _g = importlib.util.module_from_spec(_s); _s.loader.exec_module(_g)
for val, want in [("true", True), ("true (approved 2026-11-01)", True), ("True", True), ("false", False), ("false (staged)", False), ("", False), ("truely", False)]:
    if _g.enabled(f"- **Enabled:** {val}\n") != want:
        fails += 1; print(f"FAIL  enabled({val!r}) want {want}")
# `Created:` — a slot on a day before it does not count (2026-11-01 Sun; Fri slot 10-30)
CREATED_CASES = [
    ("0 9-19 * * 1-5", "2026-11-01 (new pickup)", "2026-11-01T16:11:00+08:00", False),  # Sunday: only Friday's slot exists
    ("0 9-19 * * 1-5", "2026-11-01 (new pickup)", "2026-11-02T09:07:00+08:00", True),   # first real slot
    ("30 7 * * 1", "2026-11-01", "2026-11-01T16:11:00+08:00", False),                       # weekly: last Monday's slot
    ("0 9 * * *", "2026-11-01", "2026-11-01T16:11:00+08:00", True),                         # same-day slot still counts
    ("0 9-19 * * 1-5", "", "2026-11-01T16:11:00+08:00", True),                              # no date = old behaviour
    ("0 9-19 * * 1-5", "soon", "2026-11-01T16:11:00+08:00", True),                          # bad date = old behaviour
]
for sched, created, now, want in CREATED_CASES:
    nowd = _g.datetime.datetime.fromisoformat(now)
    text = f"### t\n- **Schedule:** `{sched}`\n- **Enabled:** true\n- **Last run:** never\n- **Created:** {created}\n"
    got = bool(_g.due_tasks(text, nowd, {}))
    if got != want:
        fails += 1; print(f"FAIL  created={created!r} {sched} now={now}: want {want}, got {got}")
# Wake + debates + any scope
def wake_ws(scope="Personal", handoffs=H_OPEN, debates="", enabled="true", cond="`open-handoff Writer or open-debate Writer`"):
    base = tempfile.mkdtemp()
    os.makedirs(os.path.join(base, "_commons", scope))
    os.makedirs(os.path.join(base, scope, "writer", "memory", "scheduled"))
    if handoffs is not None:
        open(os.path.join(base, "_commons", scope, "HANDOFFS.md"), "w").write(handoffs)
    open(os.path.join(base, "_commons", scope, "DEBATES.md"), "w").write(debates)
    open(os.path.join(base, scope, "writer", "memory", "scheduled", "inbox.md"), "w").write("")
    reg = os.path.join(base, "scheduled-tasks.md")
    open(reg, "w").write(f"# reg\n\n### writer-handoff-pickup\n- **Schedule:** `0 9-19 * * 1-5`\n- **Only if:** {cond}\n- **Enabled:** {enabled}\n- **Last run:** 2026-11-15T16:00:00+08:00\n")
    return base, reg

def run_wake(base, reg, agent="Writer", now="2026-11-15T22:30:00+08:00"):
    env = dict(os.environ); env.pop("SCHED_STATE_FILE", None)
    r = subprocess.run([sys.executable, GATE, reg, "--wake", agent, now, "--state", os.path.join(base, "state", "a.json")],
                       capture_output=True, text=True, env=env)
    return r.stdout.strip(), r.returncode

D_OPEN = "# D\n\n## D-001 — who owns the paywall test\n- **Status:** open\n- **Turn:** Writer\n"
WAKE_CASES = []
b, r = wake_ws(); WAKE_CASES.append(("open handoff, Sunday night, ran today", run_wake(b, r), ("writer-handoff-pickup", 0)))
b, r = wake_ws(handoffs=H_OPEN.replace("→ Writer", "→ Builder")); WAKE_CASES.append(("nothing for Writer", run_wake(b, r), ("", 0)))
b, r = wake_ws(handoffs=None, debates=D_OPEN); WAKE_CASES.append(("debate turn only", run_wake(b, r), ("writer-handoff-pickup", 0)))
b, r = wake_ws(handoffs="", debates=D_OPEN.replace("Turn:** Writer", "Turn:** Builder")); WAKE_CASES.append(("debate, other's turn", run_wake(b, r), ("", 0)))
b, r = wake_ws(handoffs="", debates=D_OPEN.replace("open", "decided")); WAKE_CASES.append(("debate decided", run_wake(b, r), ("", 0)))
b, r = wake_ws(enabled="false"); WAKE_CASES.append(("pickup disabled", run_wake(b, r), ("", 0)))
b, r = wake_ws(); WAKE_CASES.append(("no pickup task", run_wake(b, r, agent="Zed"), ("", 4)))
b, r = wake_ws(); [run_wake(b, r) for _ in range(3)]; WAKE_CASES.append(("4th wake same day", run_wake(b, r), ("", 3)))
b, r = wake_ws(); [run_wake(b, r) for _ in range(3)]; WAKE_CASES.append(("next day resets", run_wake(b, r, now="2026-11-16T08:00:00+08:00"), ("writer-handoff-pickup", 0)))
b, r = wake_ws(scope="Work"); WAKE_CASES.append(("Work scope", run_wake(b, r), ("writer-handoff-pickup", 0)))
MASTER = "# D\n\n## Open\n\n## 2026-11-15 — paywall test owner\n**Opened by:** Planner\n**Turn:** Writer\n**Planner:** me\n**Status:** open\n\n## Decided (rolling 30 days)\n\n_(none)_\n"
b, r = wake_ws(handoffs="", debates=MASTER); WAKE_CASES.append(("master debate format", run_wake(b, r), ("writer-handoff-pickup", 0)))
b, r = wake_ws(handoffs="", debates=MASTER.replace("**Status:** open", "**Status:** decided (2026-11-15, Sam: Writer)")); WAKE_CASES.append(("master format decided", run_wake(b, r), ("", 0)))
# single-domain layout: Agents/<agent>/memory/... ; a drafted RETURN in that inbox stops the pickup
b = tempfile.mkdtemp(); os.makedirs(os.path.join(b, "_commons", "Ops")); os.makedirs(os.path.join(b, "writer", "memory", "scheduled"))
open(os.path.join(b, "_commons", "Ops", "HANDOFFS.md"), "w").write(H_OPEN)
open(os.path.join(b, "writer", "memory", "scheduled", "inbox.md"), "w").write("- UNPROCESSED — draft RETURN — Playbook v1")
WAKE_CASES.append(("single-domain inbox read", (str(_g.pending_handoffs(b, "Writer")), 0), ("[]", 0)))
for content, want in [(None, False), ("", False), ("[]\n", False), ('[{"q": 1}]', True)]:
    b = tempfile.mkdtemp(); os.makedirs(os.path.join(b, "v"))
    if content is not None:
        open(os.path.join(b, "v", "c.json"), "w").write(content)
    WAKE_CASES.append((f"nonempty {content!r}", (_g.only_if("`nonempty v/c.json`", b), 0), (want, 0)))
for name, got, want in WAKE_CASES:
    if got != want:
        fails += 1; print(f"FAIL  wake {name}: want {want}, got {got}")
total = len(CASES) + len(CAP_CASES) + 2 * len(ONLY_IF_CASES) + 7 + len(CREATED_CASES) + len(WAKE_CASES)
print(f"{total - fails}/{total} passed")
sys.exit(1 if fails else 0)

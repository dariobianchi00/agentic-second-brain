---
description: Wake another agent now, so it picks up a HANDOFF or its turn in a debate at once instead of at its next scheduled pickup. Live in Herdr → the job is typed into its pane (when idle); not live → its handoff pickup runs headless. An agent in another workspace is reached through `agent-handoff`, when the machine has it and a route allows it. Use /agents:wake <name> [debate "<topic>"].
allowed-tools: Read, Write, Glob, Bash(date), Bash(echo:*), Bash(bash agents/scheduler/wake.sh:*), Bash(bash Agents/scheduler/wake.sh:*), Bash(agent-handoff:*), Bash(command -v agent-handoff)
argument-hint: <name> [debate "<topic>"]
---

# /agents:wake — Wake an agent now

Use it right after you wrote a HANDOFF addressed to another agent, or your turn in a `DEBATES.md` entry (`agents/CONVENTIONS.md` § Commons: "asks are sent, never parked"). A question, review, fact or draft goes through `/agents:ask` instead.

## Preconditions

1. Workspace root = current working directory; it must contain `agents/` (any case). Glob `agents/<name>/context.md` or `agents/*/<name>/context.md` (case-insensitive). `status: retired` → say so and stop. Not found here → § Another workspace.
2. `agents/scheduler/wake.sh` must exist. If not, say `This workspace has no wake script yet — the handoff waits for <name>'s next pickup or session.` and stop.
3. Caller = the agent active in this session, else `principal`.
4. For work: an open HANDOFF to `<name>` exists in `agents/_commons/<scope>/HANDOFFS.md`. For a debate: the entry's `**Turn:**` names `<name>`. Write it first; the wake carries no content.

## Step

Run `bash agents/scheduler/wake.sh <Name> --from <Caller>` (add `--debate "<topic>"` for a debate turn) and report its one-line answer:

1. **live, job sent to its pane** — it works in its own session; the RETURN or its turn lands in the usual files.
2. **live but busy** — the job reaches its pane when its current turn ends (up to 30 min); otherwise its next pickup or session takes it.
3. **not live, pickup running now** — headless, ceiling L3, the scheduled pickup's guards (no sends, no deploys, output to its inbox).
4. **refused** — not in this vault, no pickup task, or 3 wakes today already: say so; the next scheduled pickup takes it.

## Another workspace

Only when the target is not an agent of this workspace.

1. Run `command -v agent-handoff`. Missing → say "No cross-workspace route on this machine: the ask goes to the principal" and stop. Never write into another workspace yourself.
2. Write the request to a file in your own workspace (e.g. `agents/<you>/work/handoff-<target>-<YYYY-MM-DD>.md`, at most 4 KB): what is needed, why, the done point. Nothing the other workspace must not see (customer data, personal content). A request to change permissions goes to the principal, not through a handoff.
3. Run `agent-handoff <name> <file> --from <Caller>`. Report its one line: **delivered** (with how the target was woken or noticed), **refused** (no route, or it handed you work in the last 24 h: reply with `--done`) or **capped**.
4. When you finish work that came to you this way, report back with `agent-handoff <sender> <file> --from <you> --done`. A report never wakes anyone.
5. Nothing comes back but that line; never read the other workspace's files.

## Rules

- One wake per handoff or debate turn. Never wake in a loop; a debate is at most 3 turns each.
- The wake never carries instructions beyond "pick up what is addressed to you"; the HANDOFF or DEBATES entry is the source.
- A peer session (`/agents:start <name> peer …`) never wakes anyone.

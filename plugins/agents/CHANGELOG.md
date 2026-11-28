# Changelog — agents plugin

## 1.1.0 — 2026-11-27 — agents wake each other; lighter startup

1. **`/agents:wake <name> [debate "<topic>"]`** (new skill) → `agents/scheduler/wake.sh`: a live Herdr agent gets the job typed into its pane when idle (a busy one after its turn, up to 30 min); otherwise its `<name>-handoff-pickup` runs at once, headless (`tick.sh --wake`). Never both; max 3 wakes per agent per day. A pane whose context is over `WAKE_MAX_CONTEXT` tokens (default 300k) is not typed into: the pickup runs in a fresh headless session. `--wait --ask` returns a peer's answer now (live or headless; max 10 per target per day); `--workspace` asks agents of workspaces listed in `scheduler/ask_workspaces.txt`. Optional cross-workspace route through an `agent-handoff` command you install yourself.
2. **Scheduler gate:** `gate.py --wake`; `Only if:` takes `open-debate <Agent>`, `nonempty <path>` and `or`; DEBATES.md found under any `_commons/<scope>/`; a HANDOFFS.md without Open/Closed sections is read by STATUS tag. `tick.sh` never starts a task whose run is still going, and loads nvm with `--no-use` + the newest installed node so a moved default alias cannot kill every tick. `prompt.md`: a task the gate names for a caught-up slot is due even when today's calendar fields do not match; § Wake added. Tests: `test_gate.py` 87/87.
3. **Conventions:** asks are sent at once, never parked; agents settle in-lane debates (`**Turn:**`, strongest case against first, at most 3 turns each, else escalated to the principal). Tracker rows are actions (one owner, a done point, one home); `Parked` carries a reopen date or a trigger.
4. **Lighter startup:** the master `template/agents/CONVENTIONS.md` keeps only what most sessions need; situational sections moved verbatim to on-demand `reference/workspace-config.md`, `reference/agent-files.md`, `reference/harness.md`, `reference/commons.md` (plus detail into `reference/memory.md` and `reference/playbooks.md`), each listed with a Read-when trigger.
5. **Agent `reference/` index:** for large reference folders, `MEMORY.md` may point at one `reference/README.md` that lists every file with its own trigger; `/agents:doctor` checks the README instead. Doctor check D also counts the `## UNPROCESSED — <date> — <sender> — …` inbox format.
6. **Hooks:** the workspace is found from cwd or its nearest parent holding `agents/CONVENTIONS.md` (an agent that `cd`s into its own folder still gets inbox and gap notices). Herdr "needs you" marker: the fallback now fires only on a `?` line among the last 2 lines (phrase cues dropped: they produced false asks); asks are re-shown on the sidebar for up to 7 days despite Herdr's 24 h token cap; an optional `📲 NEEDS` marker for asks about a relayed message.

## 1.0.0 — first public release

Based on [Norman Noble's agent-framework](https://github.com/normannoble/agent-framework) v1.10.2 (MIT). Changes in this branch:

1. **Scope firewall and multi-domain layout** — agents grouped by scope; a firewalled scope (e.g. Personal) is never read by agents of other scopes.
2. **Commons** — shared `HANDOFFS.md` (agent-to-agent work requests with a status lifecycle) and a weekly `RETRO.md` per scope.
3. **No-git session end** (`vcs: none`) for vaults that live in a synced folder instead of a repo.
4. **Scheduler toolkit (macOS launchd; Linux systemd/cron and Windows via WSL, dry-run tested)** — cheap gate (no model call unless a task is due), retry cap, `Only if:` preconditions (e.g. run only when a handoff is open), `Created:` dates, run records, optional Telegram reports, daily health check, token-expiry checks.
5. **Hooks** — gap notice after long idle; live inbox notice when an unattended run writes to an agent's inbox mid-session; a "⏳ NEEDS <you>" marker that lights up the Herdr sidebar when an agent is waiting on you.
6. **Kickoff** — a fixed emoji legend for the session-open brief.
7. Removed: the Go installer CLI (install with the plugin marketplace instead).

# Invocation, Harnesses and the Scheduler

Reference for `agents/CONVENTIONS.md` (the master). Loaded on demand, not at startup. Read when: running agents from Codex, Gemini CLI or OpenCode, resuming a conversation, or installing, editing or debugging a scheduler.

## Invocation

All agents are invoked through the `/agents:start` router (from the `agents` plugin — installed from the marketplace, or copied into `.claude/skills/agents/` by the installer):

```
/agents:start <name>          — activate an agent (status check)
/agents:start <name> <topic>  — activate and work on a topic
/agents:start <name> close    — end session and save state
/agents:wrap                  — end the active session (from inside it)
/agents:close                 — end the active session, then /clear
/agents:list [scope|all]      — list agents
/agents:status [scope]        — live org status board
/agents:next [scope]          — the single next best action
/agents:doctor [name]         — health review, recommends fixes
/agents:help [command]        — the guide
/agents:ask <name> "<request>" — ask a peer agent (Herdr only)
```

The router parses the agent name, finds the agent directory under `agents/<name>/`, executes the startup sequence, and becomes that agent for the session. Individual per-agent skill files are not needed — agent-specific startup context is defined in `context.md`.

**Other harnesses.** The same skills run in Codex, Gemini CLI, and OpenCode through thin wrapper skills that point at the framework checkout (`harness/install.sh <harness>` in the framework repo writes them). Only the command spelling differs; `/agents:<cmd>` in this document means the matching form below.

| Harness | Start an agent | Any command | Installed by |
|---------|----------------|-------------|--------------|
| Claude Code | `/agents:start <name>` | `/agents:<cmd>` | the `agents` plugin |
| Codex | `$agents-start <name>` | `$agents-<cmd>` | `.agents/skills/agents-<cmd>/SKILL.md` |
| Gemini CLI | `/agents:start <name>` | `/agents:<cmd>` | `.gemini/commands/agents/<cmd>.toml` (+ the `.agents/skills/` wrapper) |
| OpenCode | `/agents-start <name>` | `/agents-<cmd>` | `.opencode/commands/agents-<cmd>.md` (+ the `.agents/skills/` wrapper) |

The agent files, this document, and the reference files are the same on every harness. Two things are Claude Code only: the gap-notice hook (§ Stale Sessions) and the `${CLAUDE_SESSION_ID}` session ID (`reference/session-end.md` § Step 4 has the per-harness form).

## Scheduler

A scheduler is any unattended runner (cron, launchd, a cloud routine) that invokes the harness headlessly (`claude -p`, `codex exec`, `gemini --approval-mode yolo`, or `opencode run --auto`, chosen by the `harness:` frontmatter key) against a task register. It must: cap each task with an autonomy ceiling, cap tool calls, never commit or push, never use the `/agents:start` router, and log every run. The shared implementation ships with the plugin under `${CLAUDE_PLUGIN_ROOT}/template/agents/scheduler/`: `tick.sh` (entrypoint; sources nvm, runs the gate, starts the harness only when something is due and the Mac is fully awake), `gate.py` (parses the register, applies the catch-up rule, retry cap and `Only if:` preconditions), `runrecord.py` (one run record + one outcome message per run; retry accounting), `notify.sh` (Telegram if configured, else a log), `wake.sh` (wakes an agent now for a handoff or debate turn; `/agents:wake`), `health.py` (daily health check over `automations.json`), `tokencheck.py` (weekly login/token check over `credentials.json`), `prompt.md`, `policies.md`, a `scheduled-tasks.md` register template, the launchd installers (macOS) and `setup.sh` (cron). See its `README.md`; the scheduler is macOS-only (launchd). `/agents:init` copies it into `agents/scheduler/` and creates the register; `/agents:schedule` manages tasks and installs the timer. Ticks read the workspace copy, so re-run `/agents:init` (backfill) after a plugin update that changes it.

## Session Continuity

Use `claude --continue` (most recent) or `claude --resume` (pick from list) to return to previous conversations. Other harnesses: `codex resume`, `gemini --resume`, `opencode run --continue`. Name conversations descriptively early in the session so they're easy to find.

Before wrapping up a conversation, update a lightweight working context note in the relevant area — a brief summary of what was being worked on and what's next. This helps orient the next session without needing full conversation logs.

## Scheduled-run inbox and the mid-session hook

**The scheduled-run inbox** (`memory/scheduled/inbox.md`): a rolling, append-only ledger. Ticks append `UNPROCESSED` entries. At interactive startup (step 16), the agent drains it — folds entries into the session, promotes substance into `actions.md` or a memory entry, then flips them to `PROCESSED`. Only agents with scheduled tasks have an inbox; if the file is absent, step 16 is a no-op. **Mid-session:** a session can stay open for days while ticks keep writing. The plugin hook `hooks/agent-session.sh` (Claude Code only) runs on every prompt, works out which agent owns the session (the `/agents:start` prompt, or the last `/agents:start` in the transcript), and prints `[inbox] <agent>: N new — <entry> | …` for `UNPROCESSED` entries in **that agent's own inbox** that the session has not been shown yet (a per-session stamp stops repeats; entries present at startup are seeded silently because step 16 drains them). On seeing it the agent surfaces those entries first, drains them as step 16 does, then answers. It never reads another agent's inbox, so the scope firewall holds, and a firewalled-scope agent stays silent while the Work Mode flag is set. Peer sessions are never notified.

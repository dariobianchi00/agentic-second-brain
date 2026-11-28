# Agent Framework (agents plugin)

> Part of [agentic-second-brain](../../README.md). This plugin is a branch of [Norman Noble's agent-framework](https://github.com/normannoble/agent-framework) (MIT), extended with a scope firewall, commons and handoffs, a scheduler toolkit (macOS), live inbox notices and a "needs you" marker for Herdr. The framework design below is Norman's.

A convention-based system for building persistent AI collaboration partners in [Claude Code](https://docs.anthropic.com/en/docs/claude-code). Agents that challenge your thinking, drive the agenda, and hold you accountable — not task runners that wait for instructions.

## Why This Approach

Most AI agent setups build obedient assistants. You tell them what to do, they do it, they report back. That works for repeatable tasks with clear playbooks. It fails for the work that actually needs a collaborator — strategy, prioritisation, synthesis, judgment under ambiguity.

This framework takes the opposite position. Agents are **drivers, not passengers.** At session start, the agent reviews its action tracker, checks for inbound communications, and declares what it thinks the priorities are. You agree, redirect, or override — but the agent sets the agenda. When conversation drifts from declared priorities, the agent notices and names it. Not rigidly, but consciously. Drift becomes a decision, not an accident.

The autonomy model isn't about delegation. It's about **calibrating collaboration.** An agent at L3 (Intend) doesn't just do more stuff unsupervised — it exercises more judgment independently. You do different work as autonomy rises: steering instead of deciding, correcting instead of approving. The collaboration gets richer, not thinner.

See [PHILOSOPHY.md](PHILOSOPHY.md) for the full position.

## Quick Start

### Install as a plugin (recommended)

Inside Claude Code:

```
/plugin marketplace add dariobianchi00/agentic-second-brain
/plugin install agents@agentic-second-brain
```

Or from the shell:

```bash
claude plugin marketplace add dariobianchi00/agentic-second-brain
claude plugin install agents@agentic-second-brain
```

This gives every project these skills:

| Skill | What it does |
|-------|--------------|
| `/agents:help` | The guide: commands, the flow, what an agent is, common fixes |
| `/agents:init` | Set up the current repo as a workspace (run once) |
| `/agents:new` | Design and create an agent |
| `/agents:start <name>` | Run an agent (`<name> <topic>` to work on something, `<name> close` to end) |
| `/agents:list` | List agents (`<scope>` to filter, `all` to include retired) |
| `/agents:status` | Live org status board |
| `/agents:next` | The single next best action across the org |
| `/agents:doctor` | Health review: startup cost, tracker and memory hygiene, staleness. Read-only, recommends the next commands |
| `/agents:ask` | Ask another agent in the same workspace (Herdr only): fresh pane, peer session, written reply, pane closed |
| `/agents:wake` | Wake another agent now for a HANDOFF or its debate turn: typed into its live Herdr pane when idle, else its handoff pickup runs headless (max 3 wakes per agent per day). Optional cross-workspace route through an `agent-handoff` command you install |
| `/agents:schedule` | Unattended tasks: `add`, `list`, `remove`, `enable`, `disable`, `status`, `install` the scheduler timer (launchd, systemd/cron, or Windows Task Scheduler via WSL). A gate script runs Claude only when a task is due |

Then, in the repo where you want agents:

```
/agents:init
/agents:new
/agents:start <name>
```

`/agents:init` asks for your name and a naming tradition, then writes a short `agents/CONVENTIONS.md` that `extends: plugin`. The full conventions ship inside the plugin; the workspace file holds only your overrides and wins on conflict. Update the plugin later with:

```bash
claude plugin marketplace update agentic-second-brain && claude plugin update agents@agentic-second-brain
```

### Use it from Codex, Gemini CLI, or OpenCode

The agents are markdown; only the command layer is harness-specific. From a clone of this repo:

```bash
bash harness/install.sh codex    /path/to/workspace   # or gemini, or opencode
bash harness/install.sh gemini   /path/to/workspace --user          # user-level commands for every repo
bash harness/install.sh opencode /path/to/workspace --set-default   # ticks and peer panes use this CLI too
```

It writes thin wrapper skills into `.agents/skills/agents-<cmd>/` (the Agent Skills folder all three read), native slash commands where the harness has them (`.gemini/commands/agents/*.toml`, `.opencode/commands/agents-*.md`), and the `## Agents` block in `AGENTS.md` or `GEMINI.md`. Each wrapper points at this checkout, so `git pull` updates every harness at once. Nothing under `.claude/` is touched; Claude Code keeps using the plugin.

| Harness | Start an agent | Any command |
|---------|----------------|-------------|
| Claude Code | `/agents:start <name>` | `/agents:<cmd>` |
| Codex | `$agents-start <name>` | `$agents-<cmd>` |
| Gemini CLI | `/agents:start <name>` | `/agents:<cmd>` |
| OpenCode | `/agents-start <name>` | `/agents-<cmd>` |

`harness: <name>` in the workspace's `agents/CONVENTIONS.md` frontmatter picks which CLI the scheduler (`tick.sh`) and `/agents:ask` peer panes use: `claude -p`, `codex exec`, `gemini --approval-mode yolo`, or `opencode run --auto`. Default `claude`. Not ported: the gap-notice hook (Claude Code hooks only) and `${CLAUDE_SESSION_ID}` in session memories (each harness has its own resume command; see `template/agents/reference/session-end.md`).

## What Gets Installed

The framework installs two layers of conventions and the runtime skills:

### Workspace Layer

- **`CONVENTIONS.md`** — Workspace structure: folder layout (thinking, work, knowledge, outputs, agents), INDEX.md patterns, knowledge system, deliverables vs. reports, lifecycle flows
- **`PHILOSOPHY.md`** — The principles behind the framework
- **Standard directories** — `thinking/`, `work/projects/`, `work/operations/`, `knowledge/` (with categories), `outputs/`, `agents/`

### Agent Layer

- **`agents/CONVENTIONS.md`** — The agent framework: structure, autonomy model, session lifecycle, tooling, playbooks. Organized into 4 parts:
  1. **Agent Structure** — file reference, naming, directory layout
  2. **Autonomy** — L1-L5 authority ladder, promotion/demotion, intent-based communication
  3. **Session Lifecycle** — startup sequence, priority declaration, compass check, drift management, session end protocol
  4. **Supporting Systems** — memory, skills, tooling (3-level architecture), INDEX.md maintenance, playbooks
- **`agents/tools/INDEX.md`** — Shared tool index (credential types, status, references)

### Runtime Skills

- **`skills/start/SKILL.md`** — Router skill that activates agents (`/agents:start <name>`)
- **`skills/list/SKILL.md`**, **`skills/status/SKILL.md`**, **`skills/next/SKILL.md`** — Org views (`/agents:list`, `/agents:status`, `/agents:next`)
- **`skills/help/SKILL.md`** — In-product guide (`/agents:help`)
- **`skills/doctor/SKILL.md`** — Health review (`/agents:doctor`); thresholds mirror the master conventions
- **`skills/ask/SKILL.md`** — Peer request (`/agents:ask`); protocol in `template/agents/reference/peer.md`
- **`skills/wake/SKILL.md`** — Wake an agent now (`/agents:wake`); runs `template/agents/scheduler/wake.sh`
- **`skills/schedule/SKILL.md`** — Scheduled tasks (`/agents:schedule`); edits `agents/scheduled-tasks.md` and installs the timer from `template/agents/scheduler/`
- **`skills/new/SKILL.md`** — Builder skill for interactive agent creation (`/agents:new`)
- **`skills/init/SKILL.md`** — Workspace setup (`/agents:init`; marketplace plugin only — the installer does this job in copied mode)

In plugin mode the skills come from the plugin and are namespaced (`/agents:help`, `/agents:start`, `/agents:list`, `/agents:status`, `/agents:next`, `/agents:doctor`, `/agents:schedule`, `/agents:ask`, `/agents:wake`, `/agents:new`, `/agents:init`). In copied mode the installer writes a small in-repo plugin at `.claude/skills/agents/` (manifest plus the `help`, `start`, `list`, `status`, `next`, `doctor`, `schedule`, `ask`, and `new` skills). Claude Code loads it as `agents@skills-dir` once the folder is trusted, so the commands are the same. Browsing copies are synced to `agents/skills/`. Do not also install the marketplace plugin in that repo, or both will answer to the same names.

The master conventions load a lean core at every agent start. Long procedures (session end, memory consolidation, tooling admin, playbook format, and so on) live in `template/agents/reference/` and are read only when needed.

## How It Works

### Agents Are Files

Each agent is a directory of markdown files under `agents/`:

```
agents/<name>/
├── role.md          What the agent does — purpose, outcomes, boundaries
├── soul.md          How it communicates — voice, temperament, values
├── name.md          The historical figure behind the name and why it fits
├── autonomy.md      Authority levels — what it owns vs. what it flags
├── tools.md         Agent-specific tool overrides (references agents/tools/)
├── actions.md       Standing to-do list, updated every session
├── actions-archive.md  Completed actions older than 30 days
├── context.md       Startup file paths and project references
├── MEMORY.md        Index of standing knowledge and session logs
├── memory/
│   ├── standing/    Durable rules, decisions, baselines (all loaded on startup)
│   └── sessions/    Per-session logs (most recent 2 loaded on startup)
└── playbooks/       Repeatable procedures with defined execution modes
```

No database, no API, no runtime. Just markdown in your git repo. Works with any workspace — personal wiki, knowledgebase, codebase, or multi-project monorepo. Compatible with Obsidian for browsing, linking, and tagging.

### The Autonomy Model

Based on *Turn the Ship Around* by L. David Marquet. Agents operate on a five-level authority ladder:

| Level | Agent Says | Meaning |
|-------|-----------|---------|
| **L5 — Own** | *(in summary)* | Acts independently, reports at close |
| **L4 — Act & Inform** | "I've done X." | Acts, then flags |
| **L3 — Intend** | "I intend to..." | States intent, proceeds unless redirected |
| **L2 — Recommend** | "I recommend..." | Presents analysis, waits for approval |
| **L1 — Flag** | "I see a problem..." | Surfaces for you to decide |

New agents start conservative (mostly L2). Authority moves up the ladder as trust is demonstrated — "good call, just do that next time" promotes an action type; "check with me first" demotes it. All changes are logged with dates and context.

The signature behaviour: agents default to **"I intend to..."** rather than **"What should I do?"** — keeping you in the loop without making you the bottleneck.

### Three-Level Tooling

Tool configuration is split to avoid duplication and support multiple agents:

1. **`agents/tools/INDEX.md`** — shared index of all available tools (credential type, status, reference)
2. **`agents/tools/<tool>.md`** — per-tool reference files (setup, commands, scope constraints, autonomy defaults)
3. **`<agent>/tools.md`** — agent-specific overrides (identity, scoped commands)

Per-tool reference files are loaded on demand, not at startup. Agents read the shared index and their own overrides at startup; they consult the per-tool files when they need to use a specific tool.

### Playbooks

Agents codify repeatable procedures as playbooks — markdown files that capture the trigger, steps, tool commands, and execution mode for tasks they've done multiple times. Each playbook declares one of four execution modes:

| Mode | Label | Human Involvement |
|------|-------|----|
| **P1** | **Autopilot** | Agent runs end-to-end, reports output |
| **P2** | **Maker-Checker** | Agent pauses at review gates for approval |
| **P3** | **Exception-Based** | Agent runs independently, escalates when stuck |
| **P4** | **Paired** | Agent and human alternate contributions |

Playbooks are lazy-loaded on startup (frontmatter only) and fully read only when triggered. The trigger check at startup flags any cadenced playbooks due this session.

### Session Mechanics

Every session follows a pattern:

1. **Startup** — Agent loads conventions, soul, role, autonomy, shared tools, agent tools, action tracker, memories, and playbook index
2. **Trigger check** — Agent evaluates playbook triggers against current context
3. **Priority declaration** — Agent proposes up to 3 focus items (including triggered playbooks), checks inbound communications, gets your agreement
4. **Work** — Compass checks make drift conscious rather than accidental
5. **Close** — Agent reviews the session, updates tracker, saves memory, commits and pushes

Session focus prevents recency bias — the agent won't silently let conversation momentum displace declared priorities.

Startup is quiet: the agent batches its reads and says nothing until the load is done, then prints one block (pane label, any hygiene warning, the priority declaration).

### Stale Sessions

Leave a session open for two days and the agent still thinks it is two days ago. The plugin ships a hook that runs on every prompt and, when the idle gap passes a limit (`gap-notice:` in `agents/CONVENTIONS.md`, default `2h`, `off` to disable), tells the agent the current time and how long passed. The agent then states the gap and offers to wrap the old session first. Nothing runs while you are away, and nothing wraps without you.

A second hook (`hooks/agent-session.sh`) surfaces scheduled-tick results inside a session that is already open: on each prompt it prints `[inbox] <agent>: N new — …` for `UNPROCESSED` entries in the session's own agent inbox that it has not shown yet, and the agent handles them before answering. It reads only that agent's inbox (so the scope firewall holds) and is silent for peer sessions and for a firewalled-scope agent while Work Mode is on. On a close prompt for a session that crossed midnight it injects the `spans: <first day> → <today>` line the session memory must carry. Tests: `python3 hooks/test_agent_session.py`.

### Three Session Types

| Type | Who starts it | Context | May write |
|------|---------------|---------|-----------|
| **Session** | You, with `/agents:start` | Full | Memory, tracker, commits |
| **Tick** | The scheduler timer | Trimmed | `memory/scheduled/inbox.md` only |
| **Peer** | Another agent, with `/agents:ask` | Trimmed plus the request file | The reply section of one file in `peer/` |

Ticks and peer sessions never commit, never send anything, and stay at autonomy L3. A human session drains the inbox and glances at `peer/` at its next start.

### Scheduler

`/agents:init` copies `agents/scheduler/` and a task register `agents/scheduled-tasks.md` into the workspace. `/agents:schedule add` writes a task (agent, cron-style time, mode, instructions); `/agents:schedule install` starts an hourly launchd (macOS) or cron timer. Each hour `tick.sh` runs a gate that checks the register and starts Claude only when a task is due, so an idle hour costs nothing. Results land in the agent's inbox.

### Herdr

Inside [Herdr](https://herdr.dev) (`HERDR_ENV=1`) the agent names its pane and tab `<Name> - <Role>`, so the sidebar shows who is live. Scope is the repo root: `/agents:list`, `/agents:status`, and `/agents:doctor` show only live agents under the same root. `/agents:ask <name> "<request>"` opens a fresh pane, runs the target as a peer session, waits for its written reply in `agents/<Name>/peer/`, and closes the pane. Protocol: `template/agents/reference/peer.md`. Outside Herdr everything degrades to a no-op.

### Memory

Two types:
- **Standing** (durable) — baselines, decisions, stakeholder feedback. All loaded on startup.
- **Sessions** (temporal) — per-session logs. Most recent 2 loaded on startup.

Session memories reference `actions.md` instead of duplicating action items. When entries accumulate (>5 standing or >10 sessions), the agent consolidates into a new baseline.

### Workspace Structure

The framework installs a standard workspace layout:

```
your-repo/
├── CONVENTIONS.md          # Workspace structure conventions
├── PHILOSOPHY.md           # Framework principles
├── thinking/               # Unstructured capture — ideas, notes, backlog
├── work/
│   ├── projects/           # Time-bounded initiatives
│   └── operations/         # Ongoing responsibilities
├── knowledge/
│   ├── systems/            # Platform architecture, technical concepts
│   ├── people/             # People you work with
│   ├── processes/          # Operational processes and standards
│   ├── company/            # Org structure, strategy, context
│   └── MOC.md              # Map of Content — conceptual relationships
├── outputs/                # Audience-facing artifacts
├── agents/
│   ├── CONVENTIONS.md      # Agent framework conventions
│   ├── tools/              # Shared tool configuration
│   │   ├── INDEX.md        # Tool index (credential types, status)
│   │   └── <tool>.md       # Per-tool reference files
│   ├── skills/             # Browsing copies of .claude/skills/
│   └── <name>/             # One directory per agent
│       ├── role.md
│       ├── soul.md
│       ├── name.md
│       ├── autonomy.md
│       ├── tools.md
│       ├── actions.md
│       ├── actions-archive.md
│       ├── context.md
│       ├── MEMORY.md
│       ├── memory/
│       │   ├── standing/
│       │   └── sessions/
│       └── playbooks/
└── .claude/
    └── skills/
        └── agents/         # Copied mode only: an in-repo plugin (agents@skills-dir)
            ├── .claude-plugin/plugin.json
            └── skills/
                ├── help/SKILL.md
                ├── start/SKILL.md
                ├── list/SKILL.md
                ├── status/SKILL.md
                ├── next/SKILL.md
                ├── doctor/SKILL.md
                ├── schedule/SKILL.md
                ├── ask/SKILL.md
                └── new/SKILL.md
```

Lifecycle flows connect the areas: thinking → work (when ideas become active), thinking → knowledge (when notes crystallize), work → knowledge (when insights emerge), work → outputs (when artifacts are produced).

## Setup Details

### Prerequisites

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) installed and configured
- A git repository where you want agents — personal wiki, knowledgebase, codebase, anything


### Creating Your First Agent

In your target repository:

```
/agents:new
```

This walks you through 7 phases: scope, role definition, autonomy levels, soul/personality, naming, file creation, and verification. No files are created until phase 6 — the first five phases are pure design conversation.

## Developing the framework without the plugin (symlinks)

To see edits instantly without a release, symlink the checkout itself into your user skills folder. The repo root already has the plugin layout, so it loads as `agents@skills-dir` with the same `/agents:*` commands:

```bash
ln -s /path/to/agent-framework ~/.claude/skills/agents
```

Uninstall the marketplace copy first (`claude plugin uninstall agents@agentic-second-brain`), or both will answer to the same names.

In each workspace, set `extends:` in `agents/CONVENTIONS.md` to the absolute path of `template/agents/CONVENTIONS.md` instead of `plugin`.

## Customisation

### Tool Permissions

The `/agents:start` skill includes tool permissions in its frontmatter:

```yaml
allowed-tools: Read, Write, Edit, Glob, Grep, Bash(date), Bash(ls), AskUserQuestion
```

Edit `skills/start/SKILL.md` (or the copied `.claude/skills/agents/skills/start/SKILL.md`) to match your toolchain. If your agents need database access, API calls, or CLI tools, add the relevant permissions here.

### Adding Tools

The three-level tooling architecture makes it easy to add new tools:

1. Create `agents/tools/<tool>.md` with setup, commands, and autonomy defaults
2. Add a row to `agents/tools/INDEX.md`
3. Add the tool to each agent's `tools.md` with agent-specific config
4. Update each agent's `autonomy.md` with the tooling actions

### Workspace Layout

The framework auto-detects two layouts:
- **Single-domain** (`agents/<name>/`) — one project per repo (most common)
- **Multi-domain** (`agents/<scope>/<name>/`) — multiple projects per repo

No configuration needed. The router globs for both patterns and uses whichever matches.

### Custom Naming Pool

Edit the **Naming** section of `agents/CONVENTIONS.md` to use any naming convention. The only requirements are:
- Names should not signal the agent's domain
- The pool should be deep enough to scale (20+ names)
- Each name should carry an archetype — a historical or mythological figure that gives the agent identity beyond its role

### Obsidian Integration

The workspace is fully compatible with Obsidian:
- System files use UPPERCASE names for visual distinction
- INDEX.md files use `type: index` frontmatter for Dataview exclusion
- Wiki-links (`[[entry-name]]`) connect knowledge entries
- Skills are synced to `agents/skills/` for vault browsing
- MOC.md provides a conceptual relationship map

## Background

The autonomy model is inspired by *Turn the Ship Around* by L. David Marquet — specifically the idea that people (and agents) perform better when they state intent and drive execution rather than waiting for instructions. The five-level authority ladder gives you granular control over how much independence each agent has, with a built-in mechanism for that independence to grow (or shrink) based on demonstrated judgment.

The session mechanics — priority declaration, compass checks, drift management — exist because AI agents have a strong recency bias. Without explicit structure, conversation momentum displaces strategic priorities. These mechanics make drift conscious rather than accidental.

The memory system is designed around the constraint that Claude Code sessions don't share context. Standing memories give agents institutional knowledge; session logs give them continuity. The consolidation rules prevent context bloat while preserving what matters.

The two-tier conventions — workspace structure and agent framework — separate concerns cleanly. Workspace conventions govern how the workspace is organized; agent conventions govern how agents behave. Both evolve independently.

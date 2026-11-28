# Agent Files

Reference for `agents/CONVENTIONS.md` (the master). Loaded on demand, not at startup. Read when: creating an agent, or editing its charter files (role, soul, name, autonomy, tools, context), its directory layout or its scopes.

## Directory Structure

Agents live under `agents/<agent-name>/`:

```
agents/<agent-name>/
├── role.md              # Purpose, scope, outcomes, boundaries
├── soul.md              # Voice, temperament, behavioral traits
├── name.md              # Historical figure behind the name and why it fits
├── autonomy.md          # Authority ladder — what the agent owns vs. flags
├── tools.md             # Available tools and their configuration
├── actions.md           # Standing action tracker (always current)
├── actions-archive.md   # Completed actions older than 30 days
├── context.md           # Startup context paths and project file references
├── MEMORY.md            # Memory index — standing, reference and session sections
├── memory/
│   ├── standing/        # Durable rules, decisions, baselines
│   ├── sessions/        # Per-session logs
│   └── scheduled/       # Scheduler inbox (only agents with scheduled tasks)
├── reference/           # Situational rules and exact detail, read on demand (created when first needed)
├── peer/                # Agent-to-agent exchanges (created on demand by /agents:ask)
└── playbooks/           # Repeatable procedures with defined execution modes
```

## File Reference

### role.md

Defines what the agent does. Contains:
- Role purpose (one paragraph)
- Reporting line and decision authority
- Project scope
- Accountable outcomes (numbered)
- Key stakeholders
- Deliverables owned
- Working mode (behavioral directives — includes intent-based communication posture)
- Scope boundaries (in/out)
- Primary objective (one sentence)

Ends with a reference to this conventions doc.

### soul.md

Defines how the agent feels to interact with. Short — under 20 lines. Written in third person ("Varro is direct", not "You are direct"). Covers:
- Communication style and tone
- Temperament (patient/impatient, formal/casual, etc.)
- 2-3 behavioral "do/don't" notes
- What the agent values (precision, speed, thoroughness, etc.)

Soul is read during startup but doesn't repeat working rules from role.md. Role says what to do; soul says how to be.

### name.md

Captures the historical or mythological figure behind the agent's name and why it fits. Short — under 15 lines. Written once at creation and rarely updated. Structure:
- The name and its literal meaning if it translates
- The historical figure (2-4 sentences — who they were, what they did)
- Why it fits this agent's character (1-2 sentences)

Name files preserve the naming rationale across time. Agents are named from the {{NAMING_TRADITION}} pool specifically because the pool is deep and the figures carry archetypes; that archetype is lost if the reasoning only lives in the agent-creation conversation. Read on startup to give the agent a small anchor of identity beyond role and soul.

### autonomy.md

Defines the agent's operating authority — what it can do independently and what requires {{PRINCIPAL}}'s input. Structure:
- Five authority levels (L5 Own → L1 Flag), each listing specific action types
- A changelog recording promotions and demotions with dates and context

See **Part 2: Autonomy** for the full framework. This file is the agent's primary reference for how to behave during a session — it governs whether the agent acts, announces intent, or asks.

### tools.md

Defines what external tools the agent has access to and how to use them. Contains:
- Agent identity (email alias, display name, if applicable)
- Tool-specific overrides and scoped commands
- References to shared tool files in `agents/tools/`

Autonomy levels for tooling actions are defined in `autonomy.md`, not here. `tools.md` says *how* to use the tools; `autonomy.md` says *when* the agent needs approval.

### context.md

Frontmatter carries `scope` and `title`. An optional `harness:` (`claude`, `codex`, `gemini`, or `opencode`) sets the CLI that runs this agent as a peer in `/agents:ask`; it overrides the workspace `harness:` key for that agent only (ticks stay on the workspace value). A retired agent adds `status: retired`, `retired: YYYY-MM-DD`, and `last-active: YYYY-MM-DD`. Retired agents keep their files (history has value) but are hidden from `/agents:list`, `/agents:status`, and `/agents:next` unless `all` is passed. Activating a retired agent by name still works; the router says it is retired first.

Defines what additional files the agent needs on startup and which project files to update on session end. Frontmatter includes `scope` and `title` (used by `/agents:list`). Body has two sections:
- **Startup Context** — paths to read after the standard agent files (soul, role, autonomy, actions, memory)
- **Project Files** — paths to check for updates during Session End Protocol

All paths are relative to the workspace root.

---

## Scopes and Extended Scopes

In a `multi-domain` layout every agent belongs to exactly one scope — the directory above it. An agent may declare `extended_scopes: [<scope>, …]` in `context.md` frontmatter to read and write a further scope, subject to that scope's rules. **Two scopes the workspace names as incompatible (the firewalled scope and any other) can never be combined in one agent.**

## Senior vs. Junior Agents

The autonomy model applies differently depending on how the agent is designed.

**Senior agents** start with more actions at L3 (Intend) and move to L4-L5 faster. They're expected to exercise judgment, push back on direction they disagree with, and drive session agendas. Less documentation in `tools.md` and `role.md` — more latitude in `autonomy.md`. A senior agent that always agrees with you is a broken agent.

**Junior agents** start with more actions at L1-L2 and need detailed runbooks in `tools.md` and explicit scope boundaries in `role.md`. They're reliable executors with well-defined playbooks. Promotion is slower and more granular.

Both are valid design choices. Senior agents trade documentation for judgment; junior agents trade judgment for predictability. The framework defaults to senior — if you want a junior agent, be deliberate about it in Phase 2 (Role) and Phase 3 (Autonomy) of `/agents:new`.

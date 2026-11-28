# Memory Entry Types, Consolidation and Workspace Memory

Reference for `agents/CONVENTIONS.md` (the master). Loaded on demand, not at startup.

### Memory Entry Types

Use these in the `type` frontmatter field:
- `session` — session summary (default) → `memory/sessions/`
- `decision` — key decision with rationale and context → `memory/standing/`
- `baseline` — project state snapshot → `memory/standing/`
- `stakeholder-feedback` — stakeholder positions, alignment/divergence → `memory/standing/`

### Baseline Consolidation

When the agent has accumulated more than 5 standing entries, more than 10 session entries, or any single standing file over ~15 KB, consolidate:
- Create a new baseline entry in `memory/standing/` that captures **every** durable rule, decision, path, ID, and threshold from the existing standing entries (losing a rule is the failure mode). **Keep the baseline itself under ~15 KB (≈ one page)** — it holds rules, decisions, IDs and thresholds, not raw data. If it would still be over after that, sort what remains:
  - **Situational rules and exact detail** (IDs, command recipes, incident playbooks, per-surface facts the agent needs only when the work touches them) move to the agent's `reference/` folder (§ Agent reference below). Keep the short rule in the baseline and end it with a pointer: `Full detail: reference §N`. Add or update the file's `Read when` line under `## Reference` in MEMORY.md.
  - **Source detail** (logs, inventories, scan output, long transcripts) moves to `work/` or `knowledge/`, and the baseline keeps a one-line pointer to it.

  A standing file over 15 KB is what `/agents:doctor` fails on.
- Move the superseded standing entries to `memory/archive/standing/`
- Keep the 10 most recent session entries; move the rest to `memory/archive/sessions/`
- Write `memory/archive/INDEX.md` listing every archived file with its one-line summary
- Rewrite MEMORY.md so Standing lists the baseline (plus anything genuinely new since), Reference lists each `reference/` file with its Read when trigger (if any), and Sessions lists the kept 10, one line each, ≤40 words
- Check every `reference §N` pointer in the new baseline lands on a heading that exists

Wiki-links resolve by filename, so moving files does not break `[[...]]` references.

**Why this matters:** everything in `memory/standing/` and all of MEMORY.md is read at every startup. A 40-entry standing memory costs ~60k tokens before the agent says hello. Large data files (exports, scans, dumps) never belong in `memory/standing/` — put them under `work/` or `knowledge/` and leave a one-page summary that points to them.

### Workspace Memory File Format

Workspace-level memories (shared operational knowledge, distinct from agent memories) use this frontmatter:

```yaml
---
title: <Description>
type: memory
category: operational | learning | personal
scope: workspace | project
tags: [<1-3 tags>]
created: YYYY-MM-DD
updated: YYYY-MM-DD
---
```

**Naming:** lowercase hyphenated slugs. No date prefix — updated in place.

When you discover operational knowledge worth persisting — a tool config, a workaround, a convention the user corrects you on — write it to your own `memory/standing/`.

### Agent reference (`reference/`)

For knowledge that is **load-bearing but situational**: rules the agent must follow when the work touches a topic, and the exact detail behind them (IDs, command recipes, incident playbooks, per-surface product facts). It is kept out of `memory/standing/` so startup stays cheap, and it is **never read at startup** — not listed in `context.md` § Startup Context either.

| Goes in | What |
|---------|------|
| `memory/standing/` | Rules and decisions the agent applies in **most** sessions |
| `reference/` | Rules and detail it needs only when the work touches that area |
| `work/`, `knowledge/` | Data and documents: exports, scans, drafts, reports |

`reference/` is not a place to dump things to get under the standing limit. If nothing in a file is a rule or a fact the agent must get right, it belongs in `work/` or `knowledge/`.

The risk is an agent not noticing that a task needs its reference. Three rules close that gap:

1. **Numbered sections, pointed to from standing memory.** Each reference file uses numbered headings (`## 2. Infrastructure`). The short rule in the baseline ends with a pointer to the detail: `Full detail: reference §2` (with more than one reference file, name it: `ops-reference §2`). Mirroring the baseline's section numbers helps but is not required.
2. **A Read when line in MEMORY.md.** Under `## Reference`, one line per file: `- [engineering-reference.md](reference/engineering-reference.md) — Read when: touching infra IDs, deploys, migrations, incidents.` MEMORY.md is read at every startup, so the triggers always are. **Large folders** (more than about 10 files, or attachments such as PDFs): instead, one line pointing at `reference/README.md` as the index — `- [README.md](reference/README.md) — Read when: <the triggers in one line>` — and the README lists every file with its own Read when trigger (attachments under the note they belong to). This keeps MEMORY.md under its 6 KB limit.
3. **Read the section before acting.** When the work matches a trigger or a pointer, read the relevant section first. Reading one section is cheap; getting an exact ID or recipe wrong is not.

There is no size limit on reference files, since they are only read on demand. `/agents:doctor` checks that pointers resolve, that every file has a Read when line, and that none is on the startup path.

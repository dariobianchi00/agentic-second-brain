# Workspace Configuration

Reference for `agents/CONVENTIONS.md` (the master). Loaded on demand, not at startup. Read when: setting up a workspace, editing the frontmatter of a workspace `agents/CONVENTIONS.md`, or running `/agents:new` (Phase 6 reads § Agent creation).

## Inheritance

This master is shared. A workspace's `agents/CONVENTIONS.md` carries frontmatter (`extends: plugin`, `principal`, `naming`, `naming-examples`, `reserved`, and the optional switches below) and only the rules that differ from, or add to, this file. **The workspace file wins on conflict.** Where this file says `{{PRINCIPAL}}`, `{{NAMING_TRADITION}}`, or `{{NAMING_EXAMPLES}}`, use the workspace frontmatter values. In copied mode (installer) the placeholders are already substituted.

**Optional frontmatter switches** (so common differences need no prose override):

| Key | Default | Effect |
|-----|---------|--------|
| `ticket-column` | `Ticket` | Name of the issue-tracker column in `actions.md` (e.g. `Linear`, `Jira`). The ticket sync rules in § actions.md apply to that tracker. |
| `inbound` | `none` | Channel checked in step 2 of the Session Priority Declaration (`email`, `slack`, `none`). The triage command lives in each agent's `tools.md`. |
| `scheduler` | `none` | `launchd` or `cron` if the workspace runs the shared scheduler (see § Session Types). |
| `gap-notice` | `2h` | Idle gap after which the plugin's hook tells the agent how much time passed (`30m`, `2h`, `1d`, or `off`). See § Stale Sessions. |
| `harness` | `claude` | The coding-agent CLI that runs unattended ticks and peer panes: `claude`, `codex`, `gemini`, or `opencode`. An agent's `context.md` may set its own `harness:` for peer panes (see § context.md). Interactive sessions work from any harness that has the framework commands installed (see § Invocation). |
| `vcs` | `git` | `git` (session end step 7 commits and pushes) or `none` — the workspace is not a repository (e.g. a synced folder): step 7 becomes **log to `<scope>/CHANGELOG.md`** with the agent tag `[<Name>] <summary>`; ticks and peers never write it; a pure read-only session leaves no entry. See § Session End Protocol. |
| `layout` | *(detected)* | `multi-domain` (`agents/<scope>/<name>/`) or `single-domain` (`agents/<name>/`). Scope directory names are the workspace's; the router matches case-insensitively. |
| `firewalled-scope` | `none` | One scope that agents **outside** it can never see — not readable, not discoverable, not listed by any `/agents:*` command — while agents **inside** it may read every other scope (never write). See § Scope Firewall. |
| `shared-scopes` | `[]` | Scopes every agent may read; writes stay in the writer's own scope. |
| `work-mode` | `off` | `on` enables the Work Mode switch: when {{PRINCIPAL}} says `work mode`, firewalled-scope agents refuse to load until `normal mode`. `work-mode-flag:` names the file a scheduler reads to honour it. See § Work Mode. |
| `kickoff` | `none` | A deterministic session-open scan command, run as startup step 13b with the agent's name substituted (e.g. `./scripts/sb kickoff --agent <name>`). Exit 0 = due → run `reference/kickoff.md` with the workspace's overlay file; exit 10 = already ran today. |
| `commons` | `off` | `on` creates `agents/_commons/<scope>/` (DEBATES · JOURNAL · HANDOFFS · RETRO) and the rules in § Commons, § Weekly Retro and § Scheduler. |
| `chief-of-staff` | *(none)* | Map `<scope>: <agent>` — the agent that writes that scope's weekly retro and runs the cross-agent action reconcile at kickoff. |
| `framework-owner` | *(none)* | The agent that runs the monthly upstream review (§ Upstream Review). |
| `l2-resources` | `[]` | Paths (databases, registries) where **every write is L2** regardless of the agent's level, and never schedulable. |

**Optional `## Agent creation` section.** Steps a workspace adds to every agent `/agents:new` creates: files beyond the standard set, a required field, an external setup step. `/agents:new` runs them in Phase 6 after its own steps, and Phase 7 checks they were done. Write each step as an outcome and name where it lands, for example:

```markdown
## Agent creation

- Every agent gets an original logo at `<agent-dir>/logo.svg`, plus a 512px `logo.png`. Record its accent colour in `name.md`.
```

A step that needs {{PRINCIPAL}} outside the session (an account, a key, an upload) goes on the Post-Creation Admin Checklist the skill hands over, not into the agent's files.

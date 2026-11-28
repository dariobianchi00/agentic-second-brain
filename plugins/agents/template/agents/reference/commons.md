# Commons, Retro and Governance

Reference for `agents/CONVENTIONS.md` (the master). Loaded on demand, not at startup. Read when: writing or closing a DEBATES, JOURNAL, HANDOFFS or RETRO entry, writing the weekly retro (chief of staff), retiring an agent, or running the upstream review (framework owner). Applies when `commons: on`; the summary rules stay in the master § Commons.

# Part 5: Shared Deliberation and Governance (when `commons: on`)

## Commons

```
agents/_commons/<scope>/
├── DEBATES.md      # structured deliberations — agents settle in-lane ones, else {{PRINCIPAL}}
├── JOURNAL.md      # one-line observations
├── HANDOFFS.md     # structured agent-to-agent work handovers (open/closed)
└── RETRO.md        # weekly cross-agent retrospective
```

**DEBATES.md entry**
```
## <YYYY-MM-DD> — <topic>
**Opened by:** <agent>
**Turn:** <agent whose move it is>
**Why it matters:** <one line>
**<Agent-A>:** <position>
**<Agent-B>:** <counter>
**Status:** open | decided (<YYYY-MM-DD>, agents: <names> | {{PRINCIPAL}}: <outcome>) | escalated (<YYYY-MM-DD>)
```
**Agents settle in-lane debates**: when the decision sits inside the combined lanes and ceilings of the agents involved (priority order, who does what, method, which of two drafts), they close it by agreement. Each turn starts with the strongest case against the option the agent leans to; after its turn it sets `**Turn:**` to the other agent and wakes it (`bash agents/scheduler/wake.sh <Agent> --from <You> --debate "<topic>"`). At most 3 turns each. Both write `AGREED: <decision>` → `decided (…, agents: …)`; {{PRINCIPAL}} can reverse it. No agreement after 3 turns each → `escalated` with one block for {{PRINCIPAL}} (question, each position in two lines, each recommendation); no tie-break by any agent. Always {{PRINCIPAL}}'s: sends, money, people, legal, anything above either ceiling or reserved. Cross-scope debates need {{PRINCIPAL}}'s mediation. Decided entries archive after 30 days.

**JOURNAL.md entry:** `- **<date> · <agent>:** <observation>` — one line. Anything longer is a handoff.

**HANDOFFS.md entry** — one agent handing work to another:
```
## <YYYY-MM-DD> — <From> → <To> — <TYPE> — <short title>   [STATUS: open | closed]
**Objective:** <what the receiver must accomplish>
**Inputs:** <exact paths/data>
**Division of labour:** <who owns what>
**Deliverable expected:** <the artifact/answer to return>
**Due / SLA:** <date or "none">
**Return-pointer:** <where the result is posted — usually a RETURN HANDOFF here>
**Escalation triggers:** <optional — conditions under which the receiver stops and flags>
```
- **TYPE** ∈ `HANDOFF` (new work) · `RETURN HANDOFF` (completed work sent back) · `ESCALATION` (a triggered stop).
- A `HANDOFF` opens `[STATUS: open]`; its `RETURN HANDOFF` closes it. **The sender closes.** An agent never closes another agent's handoff; superseded entries are amended by their sender or by {{PRINCIPAL}}.
- **Closure is two files:** the sender closes the entry **and** reconciles its own `actions.md` in the same operation. A scan reads HANDOFFS; a stale tracker is invisible to it.
- **A RETURN states the shipped state, not the built state.** "Built, not deployed" is an open handoff with a named blocker and whose gate it is, or an ESCALATION — never a closed one.
- Closed entries move to `HANDOFFS_ARCHIVE.md` after 30 days; only open entries and the last 30 days of closed stay live.
- **Unattended pickup:** a receiving agent's scheduled tick executes open handoffs addressed to it and drafts the RETURN into its inbox; the next interactive session posts and closes. Ticks never edit HANDOFFS.md.

**Peers vs handoffs:** `/agents:ask` is a synchronous read/draft question (ceiling L3, reply in `peer/`) — reviews, facts, drafts. A HANDOFF is asynchronous *work* that outlives the session — use it when the receiver must execute. **Asks are sent, never parked**: an agent that needs another agent asks in the same turn — `/agents:ask` for a question, review, fact or draft; a HANDOFF followed at once by `/agents:wake <agent>` for work; a DEBATES entry plus a wake for a disagreement. A tick that can do none of these writes the ask to its inbox for the next session. A tracker row may read "Waiting on <agent>" only when the ask was sent and the row names it.

## Weekly Retro

Each scope runs a weekly retrospective in `agents/_commons/<scope>/RETRO.md` (last 2 weeks live; older → `RETRO_ARCHIVE.md`), **written by that scope's `chief-of-staff` agent** covering every agent in the scope and never an agent of the firewalled scope. Per agent: (1) autonomy promotion/demotion against real triggers — L2→L3 after 3+ identical approvals, L3→L4 after 5+ non-interventions, L4→L5 after 8+ weeks of zero-error housekeeping; demote on "check with me first" or caught over-reach; promotions always proposed at L2, never self-applied; (2) patterns learned; (3) stale items (>14 days); (4) what went wrong / what to change; (5) handoff health.

**Enforcement:** on the first session of the week on or after Thursday, if the ISO week's entry is unwritten, the chief-of-staff agent **writes it before the session's work begins** — not raised, not offered. A seed written before the week's work happened does not count.

## Scheduler rules with commons

- Ticks pick up open HANDOFFS addressed to their agent (ceiling L3): execute within ceiling, write output + a RETURN draft to `memory/scheduled/inbox.md`. **Never deploy, never send, never write the CHANGELOG, `actions.md` or HANDOFFS.md.** The next interactive session drains and closes.
- With `vcs: none` the master's "no commit/push" reads "no CHANGELOG, no `actions.md`, no HANDOFFS edits".
- Firewalled-scope ticks never run while Work Mode is active (`work-mode-flag`).

## Shared resources

Free-for-all within the allowed scope: read before writing, follow the existing format. **Every path under `l2-resources` is always L2 Recommend** — propose, wait for {{PRINCIPAL}}, no silent writes, not schedulable.

## Deprecation

Retirement is explicit — {{PRINCIPAL}} says "retire <name>". The directory moves to `agents/_archive/<scope>/<name>/`, memory and actions preserved, `context.md` gets `status: retired`; the name stays reserved — no recycling.

## Upstream Review

If your workspace runs its own branch of this framework, keep the original as an upstream repository (`upstream` remote, fetch-only — never push, never open a PR). **Once a month the `framework-owner` agent fetches upstream, reads the delta since the last review, and recommends `adopt` / `adapt` / `skip` for each change**, with one line of reasoning per item. {{PRINCIPAL}} decides; nothing merges without that decision. The review is logged in the repository's `CHANGELOG.md` with the upstream commit range it covered. Adopted changes are cherry-picked (`git cherry-pick -x`) so provenance stays in the history.

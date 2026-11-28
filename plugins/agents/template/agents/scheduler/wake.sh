#!/usr/bin/env bash
# Wake another agent now (/agents:wake). macOS/Linux; live-pane delivery needs Herdr.
# Called by /agents:wake or by an agent right after it writes a HANDOFF or a
# DEBATES.md turn for <Agent>.
#
#   bash agents/scheduler/wake.sh <Agent> [--from <Caller>] [--debate <entry title>]
#   bash agents/scheduler/wake.sh <Agent> --from <Caller> --wait --ask <peer request file> [--timeout <s>]
#
# --wait --ask: for a question
# whose answer the caller needs now. The request file is a peer request
# (`agents/<Target>/peer/…`, reference/peer.md). Live agent → the question goes to
# its pane at once (after its current turn if busy); not live → it runs now as a
# headless peer session. The caller waits (default 600 s) and gets the `## Reply`
# section on stdout. No reply in time → exit 6 (the caller falls back, e.g. a
# draft for the principal). Max 10 asks per target per day.
#
# --workspace <root> (with --wait --ask only): ask an agent of another workspace that is
# listed in scheduler/ask_workspaces.txt (e.g. a monitoring agent consulting another
# workspace's agents before it prepares a reply). The request file sits in that workspace's peer/ folder;
# the caller gets the reply text only, never that workspace's files.
#
# 1. Live in Herdr, in this vault, idle or done → the job is typed into its pane
#    (`herdr agent prompt`); it works in its own session, where the principal can see it.
# 2. Live but busy → wait in the background (up to 30 min) for it to finish, then
#    the same; never typed over a running turn.
# 3. Not live → its handoff pickup runs now, headless (`tick.sh --wake`): same
#    guards as the hourly pickup, max 3 wakes per agent per day.
# Never both: a live agent is never also run headless. Same vault only.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/../.." && pwd)"
LOG="$SCRIPT_DIR/logs/cron.log"
AGENT="${1:?usage: wake.sh <Agent> [--from <Caller>] [--debate <entry>]}"; shift
FROM="another agent"; DEBATE=""; WAIT=false; ASK=""; TIMEOUT=600; OTHER_WS=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --from) FROM="${2:?}"; shift 2 ;;
    --debate) DEBATE="${2:?}"; shift 2 ;;
    --wait) WAIT=true; shift ;;
    --ask) ASK="${2:?}"; shift 2 ;;
    --timeout) TIMEOUT="${2:?}"; shift 2 ;;
    --workspace) OTHER_WS="${2:?}"; shift 2 ;;
    *) echo "unknown option $1" >&2; exit 64 ;;
  esac
done
name="$(printf '%s' "$AGENT" | tr '[:upper:]' '[:lower:]')"
log() { echo "$(date '+%Y-%m-%d %H:%M') wake: $*" >> "$LOG"; }

# --- --wait --ask: immediate question, answer returned to the caller ----------
reply_of() { python3 - "$1" <<'EOF'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
m = re.search(r"^## Reply\s*$(.*)", t, re.M | re.S)
if m and m.group(1).strip():
    print(m.group(1).strip())
EOF
}
if [[ -n "$OTHER_WS" ]]; then
  $WAIT || { echo "--workspace only with --wait --ask" >&2; exit 64; }
  OTHER_WS="$(cd "$OTHER_WS" 2>/dev/null && pwd)" || { echo "no such workspace" >&2; exit 64; }
  grep -qxF "$OTHER_WS" "$SCRIPT_DIR/ask_workspaces.txt" 2>/dev/null \
    || { log "$AGENT ask refused: $OTHER_WS not in ask_workspaces.txt"; echo "workspace not allowed for asks" >&2; exit 5; }
  log "$AGENT ask in $OTHER_WS (listed) from $FROM"
  WORKSPACE="$OTHER_WS"
fi
if $WAIT; then
  [[ -n "$ASK" && -f "$ASK" ]] || { echo "--wait needs --ask <existing peer request file>" >&2; exit 64; }
  case "$(cd "$(dirname "$ASK")" && pwd)/" in
    "$WORKSPACE/"*/peer/*|"$WORKSPACE/"*/peer/) ;;
    *) echo "the request file must sit in the target's peer/ folder in this vault" >&2; exit 64 ;;
  esac
  # cap: 10 asks per target per day
  if ! python3 - "$SCRIPT_DIR/state/asks.json" "$name" <<'EOF'
import json, sys, datetime, os
p, a = sys.argv[1], sys.argv[2]; d = datetime.date.today().isoformat()
try: w = json.load(open(p))
except Exception: w = {}
w = {d: w.get(d, {})}
if w[d].get(a, 0) >= 10: sys.exit(1)
w[d][a] = w[d].get(a, 0) + 1
os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(w, open(p, "w"))
EOF
  then log "$AGENT ask refused: 10 asks today"; echo "$AGENT already answered 10 asks today" >&2; exit 3; fi
  REL="${ASK#"$WORKSPACE"/}"
  deadline=$(( $(date +%s) + TIMEOUT ))
  info=""; command -v herdr >/dev/null 2>&1 && info="$(herdr agent get "$name" 2>/dev/null || true)"
  st="$(printf '%s' "$info" | python3 -c 'import json,sys
try: a=json.load(sys.stdin)["result"]["agent"]; print(a.get("agent_status",""), a.get("cwd",""), sep="\t")
except Exception: pass' || true)"
  cwd="${st#*$'\t'}"; st="${st%%$'\t'*}"
  if [[ -n "$st" ]]; then
    case "$cwd/" in "$WORKSPACE/"*) ;; *) log "$AGENT ask refused: live in another vault"; echo "$AGENT is not in this vault" >&2; exit 5 ;; esac
    if [[ "$st" != idle && "$st" != done ]]; then
      herdr agent wait "$name" --until idle --until done --timeout $(( (deadline - $(date +%s)) * 1000 )) >/dev/null 2>&1 \
        || { log "$AGENT ask: busy until timeout"; echo "no reply: $AGENT stayed busy" >&2; exit 6; }
    fi
    herdr agent prompt "$name" "[ask] $FROM asks you, answer now: read $REL (a peer request), write your answer under its ## Reply section and set status: answered. Ceiling L3, no sends, no other work." >/dev/null
    log "$AGENT live ← ask from $FROM ($REL)"
  else
    log "$AGENT not live ← headless peer ask from $FROM ($REL)"
    CLAUDE_BIN="$(command -v claude 2>/dev/null || echo "$HOME/.local/bin/claude")"
    # Send tools the headless peer may never call; add your own MCP send tools via WAKE_NO_SEND_TOOLS.
    NO_SEND="${WAKE_NO_SEND_TOOLS:-mcp__claude_ai_Slack__slack_send_message,mcp__claude_ai_Slack__slack_schedule_message,mcp__plugin_slack_slack__slack_send_message,mcp__plugin_slack_slack__slack_schedule_message,mcp__claude_ai_Gmail__send_message,mcp__gmail__send_email}"
    ( cd "$WORKSPACE" && printf '%s' "/agents:start $name peer $REL" | env -u HERDR_ENV -u HERDR_PANE_ID -u HERDR_TAB_ID -u HERDR_WORKSPACE_ID "$CLAUDE_BIN" -p --dangerously-skip-permissions --max-turns 40 --disallowedTools "$NO_SEND" > "$SCRIPT_DIR/logs/.ask-$name.out" 2>&1 ) &
    PEER_PID=$!
  fi
  while (( $(date +%s) < deadline )); do
    r="$(reply_of "$ASK")"
    if [[ -n "$r" ]]; then log "$AGENT answered $FROM"; printf '%s\n' "$r"; exit 0; fi
    if [[ -n "${PEER_PID:-}" ]] && ! kill -0 "$PEER_PID" 2>/dev/null; then
      r="$(reply_of "$ASK")"; [[ -n "$r" ]] && { log "$AGENT answered $FROM"; printf '%s\n' "$r"; exit 0; }
      log "$AGENT headless ask ended without a reply"; echo "no reply: $AGENT's peer run ended without one" >&2; exit 6
    fi
    sleep 5
  done
  [[ -n "${PEER_PID:-}" ]] && { pkill -P "$PEER_PID" 2>/dev/null; kill "$PEER_PID" 2>/dev/null; } || true
  log "$AGENT ask timed out after ${TIMEOUT}s"; echo "no reply within ${TIMEOUT}s" >&2; exit 6
fi

if [[ -n "$DEBATE" ]]; then
  JOB="[wake] $FROM: your turn in the debate \"$DEBATE\" (_commons DEBATES.md). Read the entry, add one position (strongest case against the option you lean to first), then wake the other agent or write AGREED / escalate as the debate rules say."
else
  JOB="[wake] $FROM handed you work in HANDOFFS.md § Open. Pick up the open handoff(s) addressed to you now, within your lane and ceiling; reply with a RETURN when done or one question if blocked."
fi

# Live in Herdr? Same vault only (its cwd is inside this workspace).
info=""
command -v herdr >/dev/null 2>&1 && info="$(herdr agent get "$name" 2>/dev/null || true)"
status="$(printf '%s' "$info" | python3 -c 'import json,sys
try: a=json.load(sys.stdin)["result"]["agent"]; print(a.get("agent_status",""), a.get("cwd",""), (a.get("agent_session") or {}).get("value",""), sep="\t")
except Exception: pass' || true)"
st="${status%%$'\t'*}"; rest="${status#*$'\t'}"; cwd="${rest%%$'\t'*}"; sid="${rest#*$'\t'}"

# An oversized pane (context over WAKE_MAX_CONTEXT tokens, default 300k) is not typed into: the job
# runs headless in a fresh session instead (long panes cost the most).
ctx=""
if [[ -n "$status" && -n "$sid" ]]; then
  ctx="$(python3 -I - "$sid" <<'PY' 2>/dev/null || true
import glob, json, os, sys
fs = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sys.argv[1]}.jsonl"))
if fs:
    last = None
    for line in open(fs[0], errors="replace"):
        if '"usage"' in line:
            try:
                u = json.loads(line)["message"]["usage"]
                last = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
            except Exception:
                pass
    if last:
        print(last)
PY
)"
fi
if [[ -n "$ctx" && "$ctx" -gt "${WAKE_MAX_CONTEXT:-300000}" ]]; then
  log "$AGENT live but its pane holds ${ctx} tokens: headless pickup instead of typing into it"
  echo "$AGENT's pane is oversized (${ctx} tokens): running the pickup in a fresh headless session"
  status=""
fi

if [[ -n "$status" ]]; then
  case "$cwd/" in
    "$WORKSPACE/"*) ;;
    *) log "$AGENT refused: live in another vault ($cwd)"; echo "$AGENT is not in this vault: ask the principal"; exit 5 ;;
  esac
  case "$st" in
    idle|done)
      herdr agent prompt "$name" "$JOB" >/dev/null
      log "$AGENT live ($st) ← prompted by $FROM${DEBATE:+ (debate: $DEBATE)}"
      echo "$AGENT is live: job sent to its pane" ;;
    *)
      ( herdr agent wait "$name" --until idle --until done --timeout 1800000 >/dev/null 2>&1 \
          && herdr agent prompt "$name" "$JOB" >/dev/null \
          && log "$AGENT live, was $st ← prompted by $FROM after it finished" \
          || log "$AGENT live but busy 30 min: left for its next pickup or session" ) >/dev/null 2>&1 &
      disown || true
      log "$AGENT live ($st): waiting for it to finish before prompting"
      echo "$AGENT is live but busy: the job goes to its pane when it finishes (up to 30 min)" ;;
  esac
  exit 0
fi

# Not live: run its handoff pickup now, headless.
log "$AGENT not live ← headless pickup requested by $FROM${DEBATE:+ (debate: $DEBATE)}"
nohup env -u HERDR_ENV -u HERDR_PANE_ID -u HERDR_TAB_ID -u HERDR_WORKSPACE_ID bash "$SCRIPT_DIR/tick.sh" --wake "$AGENT" > "$SCRIPT_DIR/logs/.wake-$name.out" 2>&1 &
sleep 2
if [[ -s "$SCRIPT_DIR/logs/.wake-$name.out" ]]; then cat "$SCRIPT_DIR/logs/.wake-$name.out"; else echo "$AGENT is not live: its handoff pickup is running now (output to its inbox)"; fi

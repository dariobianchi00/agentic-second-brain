#!/bin/sh
# agents plugin: "needs <principal>" marker for the Herdr sidebar
# Stop: show the pane's pending ask on the Herdr sidebar (custom token $ask)
#   and play Herdr's needs-attention sound when Claude's final message
#   1. has a line "⏳ NEEDS <principal>: <ask>" (exact marker; an agent that relays
#      messages may use "📲 NEEDS" for an ask about a message, shown with 📲), or
#   2. (fallback, the model forgot the marker; never on a session-close reply
#      with "Session-end checks") has, in its last 2 non-empty lines, a line
#      ending in "?". The last such line wins, "?" prefix. Phrase cues ("your
#      answer", "your call" …) were dropped: a report line that merely
#      mentions them showed a false ask.
#   Otherwise clear the token.
# UserPromptSubmit: clear the token and print a one-line reminder of the
#   marker rule, so it is fresh in context on every turn.
# SessionEnd: clear the token.
# No-op outside Herdr (HERDR_ENV / HERDR_PANE_ID unset). Never blocks.
# Convention: master template/agents/CONVENTIONS.md § Herdr (2026-11-01).

set -u
mode="${1:-stop}"
input="$(cat 2>/dev/null || true)"
[ "${HERDR_ENV:-}" = "1" ] && [ -n "${HERDR_PANE_ID:-}" ] || exit 0
herdr="${HERDR_BIN_PATH:-herdr}"
command -v "$herdr" >/dev/null 2>&1 || exit 0

clear_ask() {
  "$herdr" pane report-metadata "$HERDR_PANE_ID" --source sb:waiting --clear-token ask >/dev/null 2>&1 || true
}

if [ "$mode" = "prompt" ]; then
  clear_ask
  cwd="$(printf '%s' "$input" | sed -n 's/.*"cwd":[[:space:]]*"\([^"]*\)".*/\1/p' | head -1)"
  [ -n "$cwd" ] || cwd="$PWD"
  # The session's cwd follows the agent's own `cd`s (e.g. into Agents/<scope>/<agent>/),
  # so the workspace is cwd or the nearest parent holding agents/CONVENTIONS.md.
  ws="$cwd"
  while [ ! -f "$ws/agents/CONVENTIONS.md" ] && [ ! -f "$ws/Agents/CONVENTIONS.md" ]; do
    [ "$ws" != "/" ] && [ -n "$ws" ] || { ws=""; break; }
    ws=$(dirname "$ws")
  done
  [ -z "$ws" ] || cwd="$ws"
  conv="$cwd/agents/CONVENTIONS.md"
  [ -f "$conv" ] || conv="$cwd/Agents/CONVENTIONS.md"
  principal=""
  [ -f "$conv" ] && principal="$(sed -n '1,/^---$/!d;s/^principal:[[:space:]]*//p' "$conv" | head -1)"
  [ -n "$principal" ] || principal="you"
  echo "[needs-marker] If this reply ends waiting on $principal (a question, approval or choice), make its LAST line: ⏳ NEEDS $principal: <the ask, ≤ 70 chars>. Not on replies that only report work done."
  exit 0
fi

[ "$mode" = "stop" ] || { clear_ask; exit 0; }

# Herdr caps a token at 24 h, so an ask left unanswered for a day vanished from the
# sidebar. Every Stop re-shows the other panes' last asks (from the log below) when
# the pane is not working and shows no ask; asks older than 7 days are let go.
refresh_asks() {
  "$herdr" agent list 2>/dev/null | HERDR_BIN="$herdr" python3 -I -c '
import ast, json, os, re, subprocess, sys, time
try:
    agents = json.load(sys.stdin)["result"]["agents"]
except Exception:
    sys.exit(0)
last = {}
try:
    for l in open(os.path.expanduser("~/.claude/agents-state/herdr-waiting.log"), encoding="utf-8"):
        m = re.match(r"(\S+ \S+) pane=(\S+) .*?(?:icon=(\S*) )?ask=(.*)$", l.rstrip("\n"))
        if m:
            last[m.group(2)] = m.groups()
except Exception:
    sys.exit(0)
me = os.environ.get("HERDR_PANE_ID", "")
for a in agents:
    p = a.get("pane_id", "")
    if p == me or p not in last or a.get("agent_status") == "working" or (a.get("tokens") or {}).get("ask"):
        continue
    when, _, icon, ask = last[p]
    try:
        ask = ast.literal_eval(ask)
        age = time.time() - time.mktime(time.strptime(when, "%Y-%m-%d %H:%M:%S"))
    except Exception:
        continue
    if ask and age < 7 * 86400:
        subprocess.run([os.environ["HERDR_BIN"], "pane", "report-metadata", p, "--source", "sb:waiting",
                        "--token", "ask=" + (icon or "\u23f3") + " " + ask, "--ttl-ms", "86400000"], capture_output=True)
' >/dev/null 2>&1 || true
}
refresh_asks &

ask="$(printf '%s' "$input" | python3 -I -c '
import json, re, sys
try:
    data = json.load(sys.stdin)
except Exception:
    data = {}
msg = data.get("last_assistant_message") or ""
src = "field"
if not msg and data.get("transcript_path"):
    # Older Claude Code builds omit last_assistant_message: read the last
    # assistant text from the session transcript instead.
    src = "transcript"
    try:
        for raw in open(data["transcript_path"], encoding="utf-8"):
            try:
                d = json.loads(raw)
            except Exception:
                continue
            if d.get("type") != "assistant":
                continue
            texts = [c.get("text", "") for c in d.get("message", {}).get("content", []) if isinstance(c, dict) and c.get("type") == "text"]
            if any(texts):
                msg = "\n".join(texts)
    except Exception:
        pass
lines = [" ".join(l.replace("*", "").replace("`", "").split()) for l in msg.splitlines()]
lines = [l for l in lines if l]
hit, icon = "", "⏳"
for s in lines:
    for mark in ("⏳", "📲"):
        if s.startswith(mark + " NEEDS ") and ":" in s:
            hit, icon = s.split(":", 1)[1].strip(), mark
closing = any("session-end checks" in s.lower() for s in lines)
if not hit and not closing:
    cue = re.compile(r"\?\s*\)?$")
    for s in lines[-2:]:
        if cue.search(s):
            hit = "? " + re.sub(r"^(\d+\.|[-*])\s*", "", s)
hit = hit[:74] + ("…" if len(hit) > 74 else "")
try:
    import os, time
    log = os.path.expanduser("~/.claude/agents-state/herdr-waiting.log")
    with open(log, "a", encoding="utf-8") as f:
        f.write("%s pane=%s src=%s msg_chars=%d icon=%s ask=%r\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.environ.get("HERDR_PANE_ID", ""), src, len(msg), icon if hit else "", hit))
except Exception:
    pass
print(icon + " " + hit if hit else "")
' 2>/dev/null)"

if [ -z "$ask" ]; then
  clear_ask
  exit 0
fi

# 24 h is Herdr's maximum TTL; older asks are re-shown by refresh_asks below
"$herdr" pane report-metadata "$HERDR_PANE_ID" --source sb:waiting --token "ask=$ask" --ttl-ms 86400000 >/dev/null 2>&1 || true
"$herdr" notification show "Needs you" --body "$ask" --sound request >/dev/null 2>&1 || true
exit 0

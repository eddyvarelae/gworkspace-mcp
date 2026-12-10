#!/bin/bash
# Register every mailbox in this repo as a user-scoped MCP server, so the tools
# are on hand in EVERY Claude Code session on this machine — not just in
# projects that happen to carry a .mcp.json.
#
# Run once per machine (Mini, MacBook, any future one):
#     ~/Projects/gworkspace-mcp/scripts/register-mcp.sh
#
# ~/.claude.json is per-machine and deliberately not in git (it holds more than
# MCP config), which is why this is a script to re-run rather than a synced file.
# Idempotent: re-running replaces the existing entries.
#
# Prerequisites on a fresh machine, in order:
#   1. git clone git@github.com:eddyvarelae/gworkspace-mcp.git ~/Projects/gworkspace-mcp
#   2. credentials.json + token*.json copied over — mini-server/scripts/sync-secrets.sh
#   3. python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
#      (venvs hardcode absolute paths; rebuild, never copy)
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$REPO/.venv/bin/python"

# server name | token file
# The first two names match the-everything-app/.mcp.json on purpose: inside TEA
# its project-scoped entry shadows the user one instead of double-loading tools.
SERVERS=(
  "gworkspace|token-accounts-digitalporters.json"
  "gworkspace-digitalporters|token-digitalporters.json"
  "gworkspace-personal|token-personal.json"
  "gworkspace-default|token.json"
  "gworkspace-accounts|token-accounts.json"
)

[[ -x "$PY" ]] || { echo "No venv at $PY — build it first (see header)."; exit 1; }

for entry in "${SERVERS[@]}"; do
  name="${entry%%|*}"
  token="$REPO/${entry#*|}"
  if [[ ! -e "$token" ]]; then
    echo "SKIP $name — missing $(basename "$token"); run sync-secrets.sh from the machine that has it"
    continue
  fi
  claude mcp remove --scope user "$name" >/dev/null 2>&1 || true
  claude mcp add --scope user "$name" \
    -e "PYTHONPATH=$REPO" -e "GMAIL_MCP_TOKEN=$token" \
    -- "$PY" -m gmail_mcp >/dev/null
  echo "registered $name -> $(basename "$token")"
done

echo
echo "Verify with:  claude mcp list"
echo "Restart any open Claude Code session to pick them up."

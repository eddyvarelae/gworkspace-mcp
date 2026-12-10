# Setup

Local install on your machine. Works in **Claude Code** and **Claude Desktop**
(stdio MCPs aren't supported in claude.ai web chat).

## Prerequisites

- macOS or Linux
- Python 3.11+
- `git`
- Claude Code or Claude Desktop installed

## One-time setup

### 1. Clone the repo and install dependencies

```bash
git clone <repo-url> ~/Projects/gworkspace-mcp
cd ~/Projects/gworkspace-mcp
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 2. Create a Google OAuth client

In [Google Cloud Console](https://console.cloud.google.com/):

1. Create (or pick) a project.
2. Enable the **Gmail API** and **Google Calendar API** for that project
   (APIs & Services → Library).
3. Go to APIs & Services → Credentials → **Create Credentials → OAuth client ID**.
4. Application type: **Desktop app**. Give it any name.
5. Download the JSON, rename it to `credentials.json`, and drop it at the repo root.

> The OAuth scopes the server requests are listed in `gmail_mcp/auth.py`. If you
> need to add scopes later, edit `SCOPES` and re-run the auth flow.

### 3. Run the OAuth flow

```bash
.venv/bin/python -m gmail_mcp.auth
```

A browser window opens. Sign in with the Google account you want the MCP to manage.
Approve the requested scopes. The script saves a `token.json` at the repo root
when done. You should see:

```
Authorized as <your-email>
Token cached at .../token.json
```

### 4. Register the MCP with Claude Code

```bash
./scripts/register-mcp.sh
```

This registers every `token*.json` in the repo as a **user-scoped** MCP server,
which is what makes the tools available in every project on this machine rather
than only in projects carrying a `.mcp.json`. It is idempotent — re-run it after
adding a mailbox.

Verify:

```bash
claude mcp list
```

Each `gworkspace*` entry should read `✓ Connected`. Restart Claude Code if a
session is open.

> **Per machine, not per account.** `~/.claude.json` is local to one machine and
> not in git, so run this script once on each machine (Mini, MacBook, any new
> one) after the clone + credentials + venv steps above.

### 5. (Optional) Register with Claude Desktop

Edit `~/Library/Application Support/Claude/claude_desktop_config.json` and add
under `mcpServers`:

```json
{
  "mcpServers": {
    "gmail": {
      "command": "/absolute/path/to/.venv/bin/python",
      "args": ["-m", "gmail_mcp"]
    }
  }
}
```

Restart Claude Desktop.

## Smoke test

Open a new Claude session and ask: *"using the gmail MCP, what's my Gmail
profile?"* — the agent should call `get_profile` and reply with your email and
thread count.

Then: *"do I have any calendar events today?"* — should call `calendar_list_events`.

## Multiple accounts

To run the same install against more than one Google account, point
`GMAIL_MCP_TOKEN` at a different path before running the auth flow or the server:

```bash
GMAIL_MCP_TOKEN=$PWD/token-secondary.json .venv/bin/python -m gmail_mcp.auth
```

Then register a second MCP entry pointing at that token (see `claude mcp add`
docs for env var passthrough).

## Troubleshooting

- **`Google Calendar API has not been used in project ... 403`** — the Calendar
  API isn't enabled in your GCP project. Enable it in the Cloud Console under
  APIs & Services → Library.
- **Token expired / invalid** — delete `token.json` and re-run step 3.
- **MCP disconnected in `claude mcp list`** — run the server manually to see
  the error: `.venv/bin/python -m gmail_mcp`. Ctrl-C to exit.

## Safety

- `gmail.modify` lets the MCP **send email** from your account. Sanity-check
  drafts before sending, especially when an agent generates them. Prefer
  `create_draft` over `send_message` until you're comfortable.
- Calendar full scope lets the MCP **create, modify, and delete events**.
  Set `send_updates="none"` on test events so attendees don't get noise.
- `credentials.json` and `token*.json` are secrets — never commit them.
  They are already in `.gitignore`.

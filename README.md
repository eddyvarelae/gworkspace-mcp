# gworkspace-mcp

A local MCP server that gives Claude (Code, Desktop, or any MCP client)
full control over a Gmail mailbox and a Google Calendar.

Runs over stdio with your own OAuth token — no shared backend, no third-party
relay. Works for one Google account by default; supports multiple accounts via
a `GMAIL_MCP_TOKEN` env var.

## Why this exists

Hosted Gmail/Calendar connectors typically authenticate to whatever Google
account the agent host is signed into. If you want an agent to act on
*another* account (a work mailbox, a service account, a co-founder's inbox),
the hosted path doesn't fit. This MCP runs locally with credentials you
control.

## Tools

### Gmail

- `search_messages` — Gmail search syntax (`is:unread in:inbox`, `from:foo newer_than:7d`, …)
- `get_message` / `get_thread` — full body (text + HTML)
- `list_labels`, `create_label`, `delete_label`
- `modify_message_labels`, `modify_thread_labels`
- `mark_read`, `mark_unread`, `archive`
- `trash_message`, `trash_thread`
- `send_message`, `reply`, `create_draft`
- `get_profile`

### Google Calendar

- `calendar_list_events`, `calendar_search_events`, `calendar_get_event`
- `calendar_list_calendars`, `calendar_freebusy`
- `calendar_create_event`, `calendar_update_event`, `calendar_delete_event`
- `calendar_respond_to_event` (RSVP)

## Install

See [SETUP.md](SETUP.md). Setup takes about 10 minutes the first time
(Google OAuth client + browser auth flow).

## Scopes requested

- `https://www.googleapis.com/auth/gmail.modify` — read, label, archive, send
- `https://www.googleapis.com/auth/calendar` — full calendar (read + write)

Edit `gmail_mcp/auth.py` to narrow if you don't need write access.

## License

MIT

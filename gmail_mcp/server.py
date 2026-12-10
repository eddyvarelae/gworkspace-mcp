from mcp.server.fastmcp import FastMCP

from . import gmail_ops as ops
from . import calendar_ops as cal

mcp = FastMCP("gmail")


@mcp.tool()
def search_messages(query: str = "", max_results: int = 20, include_spam_trash: bool = False) -> list[dict]:
    """Search Gmail messages with Gmail query syntax (e.g. 'is:unread in:inbox', 'from:foo@bar.com newer_than:7d').
    Returns message summaries with id, threadId, labelIds, from, to, subject, date, snippet."""
    return ops.search_messages(query=query, max_results=max_results, include_spam_trash=include_spam_trash)


@mcp.tool()
def get_message(message_id: str, include_body: bool = True) -> dict:
    """Get a single message with full body (text and html)."""
    return ops.get_message(message_id, include_body=include_body)


@mcp.tool()
def get_thread(thread_id: str, include_body: bool = True) -> dict:
    """Get a full thread with all messages and bodies."""
    return ops.get_thread(thread_id, include_body=include_body)


@mcp.tool()
def list_labels() -> list[dict]:
    """List all Gmail labels (system + user). Returns id, name, type for each."""
    return ops.list_labels()


@mcp.tool()
def modify_message_labels(message_id: str, add_labels: list[str] | None = None,
                          remove_labels: list[str] | None = None) -> dict:
    """Add and/or remove labels on a single message. Labels can be system IDs (e.g. 'INBOX', 'UNREAD') or user label names/ids."""
    return ops.modify_message(message_id, add_labels=add_labels, remove_labels=remove_labels)


@mcp.tool()
def modify_thread_labels(thread_id: str, add_labels: list[str] | None = None,
                         remove_labels: list[str] | None = None) -> dict:
    """Add and/or remove labels on every message in a thread."""
    return ops.modify_thread(thread_id, add_labels=add_labels, remove_labels=remove_labels)


@mcp.tool()
def mark_read(ids: list[str], target: str = "thread") -> list[dict]:
    """Mark threads (default) or messages as read. target: 'thread' or 'message'."""
    return ops.mark_read(ids, target=target)


@mcp.tool()
def mark_unread(ids: list[str], target: str = "thread") -> list[dict]:
    """Mark threads (default) or messages as unread."""
    return ops.mark_unread(ids, target=target)


@mcp.tool()
def archive(ids: list[str], target: str = "thread") -> list[dict]:
    """Archive threads or messages (removes INBOX label)."""
    return ops.archive(ids, target=target)


@mcp.tool()
def trash_message(message_id: str) -> dict:
    """Move a single message to Trash (recoverable for 30 days)."""
    return ops.trash_message(message_id)


@mcp.tool()
def trash_thread(thread_id: str) -> dict:
    """Move an entire thread to Trash (recoverable for 30 days)."""
    return ops.trash_thread(thread_id)


@mcp.tool()
def create_label(name: str) -> dict:
    """Create a new user label."""
    return ops.create_label(name)


@mcp.tool()
def delete_label(label_id_or_name: str) -> dict:
    """Delete a user label by id or name. System labels cannot be deleted."""
    return ops.delete_label(label_id_or_name)


@mcp.tool()
def send_message(to: str, subject: str, body: str, cc: str | None = None,
                 bcc: str | None = None, html: bool = False,
                 attachments: list[str] | None = None) -> dict:
    """Send an email immediately. Use html=True if body contains HTML.
    attachments: list of absolute file paths to attach."""
    return ops.send_message(to, subject, body, cc=cc, bcc=bcc, html=html, attachments=attachments)


@mcp.tool()
def reply(message_id: str, body: str, reply_all: bool = False, html: bool = False) -> dict:
    """Reply to a message, preserving thread headers. Set reply_all=True to include original To/Cc."""
    return ops.reply_to_message(message_id, body, reply_all=reply_all, html=html)


@mcp.tool()
def create_draft(to: str, subject: str = "", body: str = "", cc: str | None = None,
                 bcc: str | None = None, html: bool = False,
                 in_reply_to_message_id: str | None = None,
                 attachments: list[str] | None = None) -> dict:
    """Create a draft. If in_reply_to_message_id is set, draft is attached to that thread and gets reply headers.
    attachments: list of absolute file paths to attach."""
    return ops.create_draft(to, subject, body, cc=cc, bcc=bcc, html=html,
                            in_reply_to_message_id=in_reply_to_message_id,
                            attachments=attachments)


@mcp.tool()
def get_profile() -> dict:
    """Get the authenticated user's Gmail profile (email address, total messages, total threads)."""
    return ops.get_profile()


# ====================== Calendar tools ======================


@mcp.tool()
def calendar_list_events(time_min: str | None = None, time_max: str | None = None,
                         calendar_id: str = "primary", q: str | None = None,
                         max_results: int = 50) -> list[dict]:
    """List calendar events between time_min and time_max (RFC3339 strings like
    '2026-05-12T00:00:00Z'). time_min defaults to now. Use this to verify if a meeting
    happened, see RSVPs, etc. Recurring events are expanded."""
    return cal.list_events(time_min=time_min, time_max=time_max, calendar_id=calendar_id,
                           q=q, max_results=max_results)


@mcp.tool()
def calendar_search_events(query: str, time_min: str | None = None,
                           time_max: str | None = None, calendar_id: str = "primary",
                           max_results: int = 50) -> list[dict]:
    """Free-text search across event title/description/attendees. Defaults to all history
    if time_min is not given. Useful for 'did the demo with X happen?'"""
    return cal.search_events(query=query, time_min=time_min, time_max=time_max,
                             calendar_id=calendar_id, max_results=max_results)


@mcp.tool()
def calendar_get_event(event_id: str, calendar_id: str = "primary") -> dict:
    """Get full event details by id."""
    return cal.get_event(event_id, calendar_id=calendar_id)


@mcp.tool()
def calendar_list_calendars() -> list[dict]:
    """List all calendars accessible to the authenticated user."""
    return cal.list_calendars()


@mcp.tool()
def calendar_freebusy(time_min: str, time_max: str, calendars: list[str] | None = None) -> dict:
    """Get free/busy windows between time_min and time_max for one or more calendars
    (defaults to ['primary']). Returns busy time ranges per calendar."""
    return cal.freebusy(time_min, time_max, calendars=calendars)


@mcp.tool()
def calendar_create_event(summary: str, start: str, end: str,
                          description: str | None = None, location: str | None = None,
                          attendees: list[str] | None = None,
                          calendar_id: str = "primary",
                          send_updates: str = "none", add_meet: bool = False) -> dict:
    """Create an event. start/end are RFC3339 datetimes. send_updates: 'all'|'externalOnly'|'none'.
    Set add_meet=True to attach a Google Meet link."""
    return cal.create_event(summary=summary, start=start, end=end, description=description,
                            location=location, attendees=attendees, calendar_id=calendar_id,
                            send_updates=send_updates, add_meet=add_meet)


@mcp.tool()
def calendar_update_event(event_id: str, summary: str | None = None,
                          start: str | None = None, end: str | None = None,
                          description: str | None = None, location: str | None = None,
                          attendees: list[str] | None = None,
                          calendar_id: str = "primary", send_updates: str = "none") -> dict:
    """Patch an event. Only provided fields change."""
    return cal.update_event(event_id, summary=summary, start=start, end=end,
                            description=description, location=location, attendees=attendees,
                            calendar_id=calendar_id, send_updates=send_updates)


@mcp.tool()
def calendar_delete_event(event_id: str, calendar_id: str = "primary",
                          send_updates: str = "none") -> dict:
    """Delete an event."""
    return cal.delete_event(event_id, calendar_id=calendar_id, send_updates=send_updates)


@mcp.tool()
def calendar_respond_to_event(event_id: str, response: str,
                              calendar_id: str = "primary",
                              send_updates: str = "none") -> dict:
    """Set the authenticated user's RSVP on an event.
    response: 'accepted' | 'declined' | 'tentative' | 'needsAction'."""
    return cal.respond_to_event(event_id, response, calendar_id=calendar_id,
                                send_updates=send_updates)


def main():
    mcp.run()


if __name__ == "__main__":
    main()

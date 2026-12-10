from datetime import datetime, timezone
from typing import Any

from .auth import get_calendar_service


def _service():
    return get_calendar_service()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _summarize_event(ev: dict, me_email: str | None = None) -> dict:
    """Compact event view with the fields most useful for triage."""
    attendees = ev.get("attendees", []) or []
    my_response = None
    if me_email:
        for a in attendees:
            if a.get("email", "").lower() == me_email.lower():
                my_response = a.get("responseStatus")
                break
    return {
        "id": ev.get("id"),
        "status": ev.get("status"),
        "summary": ev.get("summary"),
        "start": (ev.get("start") or {}).get("dateTime") or (ev.get("start") or {}).get("date"),
        "end": (ev.get("end") or {}).get("dateTime") or (ev.get("end") or {}).get("date"),
        "location": ev.get("location"),
        "htmlLink": ev.get("htmlLink"),
        "organizer": (ev.get("organizer") or {}).get("email"),
        "creator": (ev.get("creator") or {}).get("email"),
        "attendees": [
            {"email": a.get("email"), "responseStatus": a.get("responseStatus"),
             "displayName": a.get("displayName"), "organizer": a.get("organizer", False)}
            for a in attendees
        ],
        "my_response_status": my_response,
        "recurring_event_id": ev.get("recurringEventId"),
        "hangoutLink": ev.get("hangoutLink"),
        "description": ev.get("description"),
    }


def _me_email() -> str | None:
    """Get the authenticated calendar owner's email (primary calendar id == email)."""
    try:
        cal = _service().calendars().get(calendarId="primary").execute()
        return cal.get("id")
    except Exception:
        return None


def list_events(time_min: str | None = None, time_max: str | None = None,
                calendar_id: str = "primary", q: str | None = None,
                max_results: int = 50, single_events: bool = True) -> list[dict]:
    """List events on a calendar between time_min and time_max (RFC3339).
    Defaults: from now forward, expanding recurring events."""
    svc = _service()
    me = _me_email()
    params: dict[str, Any] = {
        "calendarId": calendar_id,
        "maxResults": max_results,
        "singleEvents": single_events,
        "orderBy": "startTime" if single_events else "updated",
    }
    if time_min is None:
        time_min = _now_iso()
    params["timeMin"] = time_min
    if time_max:
        params["timeMax"] = time_max
    if q:
        params["q"] = q
    res = svc.events().list(**params).execute()
    return [_summarize_event(e, me) for e in res.get("items", [])]


def search_events(query: str, time_min: str | None = None, time_max: str | None = None,
                  calendar_id: str = "primary", max_results: int = 50) -> list[dict]:
    """Free-text search across event text fields. time_min defaults to 90d ago to include past meetings."""
    if time_min is None:
        # default: 90 days ago to cover recent past meetings
        time_min = "2000-01-01T00:00:00Z"  # broad — caller can narrow
    return list_events(time_min=time_min, time_max=time_max, calendar_id=calendar_id,
                       q=query, max_results=max_results)


def get_event(event_id: str, calendar_id: str = "primary") -> dict:
    """Get a single event with full detail."""
    ev = _service().events().get(calendarId=calendar_id, eventId=event_id).execute()
    return _summarize_event(ev, _me_email())


def list_calendars() -> list[dict]:
    """List all calendars the user can access."""
    res = _service().calendarList().list().execute()
    return [
        {"id": c.get("id"), "summary": c.get("summary"), "description": c.get("description"),
         "primary": c.get("primary", False), "accessRole": c.get("accessRole"),
         "timeZone": c.get("timeZone")}
        for c in res.get("items", [])
    ]


def freebusy(time_min: str, time_max: str, calendars: list[str] | None = None) -> dict:
    """Check free/busy windows. calendars defaults to ['primary']."""
    body = {
        "timeMin": time_min,
        "timeMax": time_max,
        "items": [{"id": c} for c in (calendars or ["primary"])],
    }
    res = _service().freebusy().query(body=body).execute()
    return res.get("calendars", {})


def create_event(summary: str, start: str, end: str, description: str | None = None,
                 location: str | None = None, attendees: list[str] | None = None,
                 calendar_id: str = "primary", send_updates: str = "none",
                 add_meet: bool = False) -> dict:
    """Create an event. start/end are RFC3339 datetimes. send_updates: 'all'|'externalOnly'|'none'."""
    body: dict[str, Any] = {
        "summary": summary,
        "start": {"dateTime": start},
        "end": {"dateTime": end},
    }
    if description:
        body["description"] = description
    if location:
        body["location"] = location
    if attendees:
        body["attendees"] = [{"email": e} for e in attendees]
    params: dict[str, Any] = {"calendarId": calendar_id, "body": body, "sendUpdates": send_updates}
    if add_meet:
        body["conferenceData"] = {"createRequest": {"requestId": f"meet-{datetime.utcnow().timestamp()}"}}
        params["conferenceDataVersion"] = 1
    res = _service().events().insert(**params).execute()
    return _summarize_event(res, _me_email())


def update_event(event_id: str, summary: str | None = None, start: str | None = None,
                 end: str | None = None, description: str | None = None,
                 location: str | None = None, attendees: list[str] | None = None,
                 calendar_id: str = "primary", send_updates: str = "none") -> dict:
    """Patch an event. Only provided fields are changed."""
    patch: dict[str, Any] = {}
    if summary is not None:
        patch["summary"] = summary
    if start is not None:
        patch["start"] = {"dateTime": start}
    if end is not None:
        patch["end"] = {"dateTime": end}
    if description is not None:
        patch["description"] = description
    if location is not None:
        patch["location"] = location
    if attendees is not None:
        patch["attendees"] = [{"email": e} for e in attendees]
    res = _service().events().patch(
        calendarId=calendar_id, eventId=event_id, body=patch, sendUpdates=send_updates,
    ).execute()
    return _summarize_event(res, _me_email())


def delete_event(event_id: str, calendar_id: str = "primary", send_updates: str = "none") -> dict:
    """Delete an event."""
    _service().events().delete(
        calendarId=calendar_id, eventId=event_id, sendUpdates=send_updates,
    ).execute()
    return {"id": event_id, "deleted": True}


def respond_to_event(event_id: str, response: str, calendar_id: str = "primary",
                     send_updates: str = "none") -> dict:
    """Set the authenticated user's responseStatus on an event.
    response: 'accepted' | 'declined' | 'tentative' | 'needsAction'."""
    valid = {"accepted", "declined", "tentative", "needsAction"}
    if response not in valid:
        raise ValueError(f"response must be one of {valid}")
    me = _me_email()
    if not me:
        raise RuntimeError("Could not determine authenticated user email")
    svc = _service()
    ev = svc.events().get(calendarId=calendar_id, eventId=event_id).execute()
    attendees = ev.get("attendees", []) or []
    found = False
    for a in attendees:
        if a.get("email", "").lower() == me.lower():
            a["responseStatus"] = response
            found = True
            break
    if not found:
        attendees.append({"email": me, "responseStatus": response, "self": True})
    res = svc.events().patch(
        calendarId=calendar_id, eventId=event_id, body={"attendees": attendees},
        sendUpdates=send_updates,
    ).execute()
    return _summarize_event(res, me)

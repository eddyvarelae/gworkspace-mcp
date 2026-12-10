import base64
import mimetypes
import os
import re
from email.message import EmailMessage
from email.utils import parseaddr
from typing import Any

from googleapiclient.errors import HttpError

from .auth import get_service


def _service():
    return get_service()


def _decode_part(data: str) -> str:
    return base64.urlsafe_b64decode(data.encode("utf-8")).decode("utf-8", errors="replace")


def _extract_body(payload: dict) -> dict:
    text, html = None, None

    def walk(part):
        nonlocal text, html
        mime = part.get("mimeType", "")
        body = part.get("body", {})
        data = body.get("data")
        if data:
            if mime == "text/plain" and text is None:
                text = _decode_part(data)
            elif mime == "text/html" and html is None:
                html = _decode_part(data)
        for sub in part.get("parts", []) or []:
            walk(sub)

    walk(payload)
    return {"text": text, "html": html}


def _headers_to_dict(headers: list[dict]) -> dict:
    return {h["name"].lower(): h["value"] for h in headers or []}


def _summarize_message(msg: dict) -> dict:
    headers = _headers_to_dict(msg.get("payload", {}).get("headers", []))
    return {
        "id": msg.get("id"),
        "threadId": msg.get("threadId"),
        "labelIds": msg.get("labelIds", []),
        "snippet": msg.get("snippet", ""),
        "from": headers.get("from"),
        "to": headers.get("to"),
        "cc": headers.get("cc"),
        "subject": headers.get("subject"),
        "date": headers.get("date"),
    }


def search_messages(query: str = "", max_results: int = 20, include_spam_trash: bool = False) -> list[dict]:
    svc = _service()
    resp = svc.users().messages().list(
        userId="me",
        q=query,
        maxResults=min(max_results, 100),
        includeSpamTrash=include_spam_trash,
    ).execute()
    ids = [m["id"] for m in resp.get("messages", [])]
    results = []
    for mid in ids:
        msg = svc.users().messages().get(userId="me", id=mid, format="metadata",
                                         metadataHeaders=["From", "To", "Cc", "Subject", "Date"]).execute()
        results.append(_summarize_message(msg))
    return results


def get_message(message_id: str, include_body: bool = True) -> dict:
    svc = _service()
    fmt = "full" if include_body else "metadata"
    msg = svc.users().messages().get(userId="me", id=message_id, format=fmt).execute()
    summary = _summarize_message(msg)
    if include_body:
        summary["body"] = _extract_body(msg.get("payload", {}))
    return summary


def get_thread(thread_id: str, include_body: bool = True) -> dict:
    svc = _service()
    thread = svc.users().threads().get(userId="me", id=thread_id, format="full").execute()
    messages = []
    for m in thread.get("messages", []):
        item = _summarize_message(m)
        if include_body:
            item["body"] = _extract_body(m.get("payload", {}))
        messages.append(item)
    return {"id": thread.get("id"), "messages": messages}


def list_labels() -> list[dict]:
    svc = _service()
    resp = svc.users().labels().list(userId="me").execute()
    return [{"id": l["id"], "name": l["name"], "type": l.get("type")} for l in resp.get("labels", [])]


def _resolve_label_id(name_or_id: str, labels_cache: list[dict] | None = None) -> str:
    if name_or_id.isupper() and name_or_id in {
        "INBOX", "UNREAD", "STARRED", "IMPORTANT", "SENT", "DRAFT",
        "TRASH", "SPAM", "CATEGORY_PERSONAL", "CATEGORY_SOCIAL",
        "CATEGORY_PROMOTIONS", "CATEGORY_UPDATES", "CATEGORY_FORUMS",
    }:
        return name_or_id
    labels = labels_cache if labels_cache is not None else list_labels()
    for l in labels:
        if l["id"] == name_or_id or l["name"] == name_or_id:
            return l["id"]
    raise ValueError(f"Label not found: {name_or_id}")


def _resolve_labels(names_or_ids: list[str]) -> list[str]:
    if not names_or_ids:
        return []
    labels = list_labels()
    return [_resolve_label_id(n, labels) for n in names_or_ids]


def modify_message(message_id: str, add_labels: list[str] | None = None,
                   remove_labels: list[str] | None = None) -> dict:
    svc = _service()
    body = {
        "addLabelIds": _resolve_labels(add_labels or []),
        "removeLabelIds": _resolve_labels(remove_labels or []),
    }
    msg = svc.users().messages().modify(userId="me", id=message_id, body=body).execute()
    return _summarize_message(msg)


def modify_thread(thread_id: str, add_labels: list[str] | None = None,
                  remove_labels: list[str] | None = None) -> dict:
    svc = _service()
    body = {
        "addLabelIds": _resolve_labels(add_labels or []),
        "removeLabelIds": _resolve_labels(remove_labels or []),
    }
    thread = svc.users().threads().modify(userId="me", id=thread_id, body=body).execute()
    return {"id": thread.get("id"), "labelIds": thread.get("messages", [{}])[0].get("labelIds", [])}


def mark_read(ids: list[str], target: str = "thread") -> list[dict]:
    return [modify_thread(i, remove_labels=["UNREAD"]) if target == "thread"
            else modify_message(i, remove_labels=["UNREAD"]) for i in ids]


def mark_unread(ids: list[str], target: str = "thread") -> list[dict]:
    return [modify_thread(i, add_labels=["UNREAD"]) if target == "thread"
            else modify_message(i, add_labels=["UNREAD"]) for i in ids]


def archive(ids: list[str], target: str = "thread") -> list[dict]:
    return [modify_thread(i, remove_labels=["INBOX"]) if target == "thread"
            else modify_message(i, remove_labels=["INBOX"]) for i in ids]


def trash_message(message_id: str) -> dict:
    svc = _service()
    msg = svc.users().messages().trash(userId="me", id=message_id).execute()
    return _summarize_message(msg)


def trash_thread(thread_id: str) -> dict:
    svc = _service()
    thread = svc.users().threads().trash(userId="me", id=thread_id).execute()
    return {"id": thread.get("id"), "messages_trashed": len(thread.get("messages", []))}


def create_label(name: str, visibility: str = "labelShow") -> dict:
    svc = _service()
    body = {"name": name, "labelListVisibility": visibility, "messageListVisibility": "show"}
    label = svc.users().labels().create(userId="me", body=body).execute()
    return {"id": label["id"], "name": label["name"]}


def delete_label(label_id_or_name: str) -> dict:
    svc = _service()
    label_id = _resolve_label_id(label_id_or_name)
    svc.users().labels().delete(userId="me", id=label_id).execute()
    return {"deleted": label_id}


def _build_mime(to: str, subject: str, body: str, cc: str | None = None,
                bcc: str | None = None, html: bool = False,
                headers: dict | None = None,
                attachments: list[str] | None = None) -> str:
    msg = EmailMessage()
    msg["To"] = to
    if cc:
        msg["Cc"] = cc
    if bcc:
        msg["Bcc"] = bcc
    msg["Subject"] = subject
    for k, v in (headers or {}).items():
        msg[k] = v
    if html:
        msg.set_content(re.sub(r"<[^>]+>", "", body))
        msg.add_alternative(body, subtype="html")
    else:
        msg.set_content(body)
    for path in (attachments or []):
        if not os.path.isfile(path):
            raise FileNotFoundError(f"attachment not found: {path}")
        ctype, _ = mimetypes.guess_type(path)
        maintype, subtype = (ctype.split("/", 1) if ctype else ("application", "octet-stream"))
        with open(path, "rb") as f:
            msg.add_attachment(f.read(), maintype=maintype, subtype=subtype,
                               filename=os.path.basename(path))
    return base64.urlsafe_b64encode(msg.as_bytes()).decode()


def send_message(to: str, subject: str, body: str, cc: str | None = None,
                 bcc: str | None = None, html: bool = False,
                 attachments: list[str] | None = None) -> dict:
    svc = _service()
    raw = _build_mime(to, subject, body, cc=cc, bcc=bcc, html=html, attachments=attachments)
    sent = svc.users().messages().send(userId="me", body={"raw": raw}).execute()
    return {"id": sent["id"], "threadId": sent["threadId"], "labelIds": sent.get("labelIds", [])}


def reply_to_message(message_id: str, body: str, reply_all: bool = False, html: bool = False) -> dict:
    svc = _service()
    original = svc.users().messages().get(userId="me", id=message_id, format="metadata",
                                          metadataHeaders=["From", "To", "Cc", "Subject", "Message-Id", "References"]
                                          ).execute()
    h = _headers_to_dict(original.get("payload", {}).get("headers", []))
    from_addr = parseaddr(h.get("from", ""))[1]
    to = from_addr
    cc = None
    if reply_all:
        existing_to = [parseaddr(a)[1] for a in (h.get("to") or "").split(",") if parseaddr(a)[1]]
        existing_cc = [parseaddr(a)[1] for a in (h.get("cc") or "").split(",") if parseaddr(a)[1]]
        me = svc.users().getProfile(userId="me").execute()["emailAddress"]
        cc_list = [a for a in (existing_to + existing_cc) if a and a.lower() != me.lower() and a != from_addr]
        cc = ", ".join(dict.fromkeys(cc_list)) or None

    subject = h.get("subject", "")
    if not subject.lower().startswith("re:"):
        subject = f"Re: {subject}"

    msg_id_header = h.get("message-id")
    references = h.get("references", "")
    headers = {}
    if msg_id_header:
        headers["In-Reply-To"] = msg_id_header
        headers["References"] = f"{references} {msg_id_header}".strip()

    raw = _build_mime(to, subject, body, cc=cc, html=html, headers=headers)
    sent = svc.users().messages().send(
        userId="me", body={"raw": raw, "threadId": original["threadId"]}
    ).execute()
    return {"id": sent["id"], "threadId": sent["threadId"]}


def create_draft(to: str, subject: str, body: str, cc: str | None = None,
                 bcc: str | None = None, html: bool = False,
                 in_reply_to_message_id: str | None = None,
                 attachments: list[str] | None = None) -> dict:
    svc = _service()
    headers = {}
    thread_id = None
    if in_reply_to_message_id:
        original = svc.users().messages().get(userId="me", id=in_reply_to_message_id, format="metadata",
                                              metadataHeaders=["Message-Id", "References", "Subject"]).execute()
        h = _headers_to_dict(original.get("payload", {}).get("headers", []))
        msg_id_header = h.get("message-id")
        if msg_id_header:
            headers["In-Reply-To"] = msg_id_header
            headers["References"] = f"{h.get('references', '')} {msg_id_header}".strip()
        if not subject:
            subject = h.get("subject", "")
            if not subject.lower().startswith("re:"):
                subject = f"Re: {subject}"
        thread_id = original["threadId"]

    raw = _build_mime(to, subject, body, cc=cc, bcc=bcc, html=html, headers=headers, attachments=attachments)
    body_payload: dict[str, Any] = {"message": {"raw": raw}}
    if thread_id:
        body_payload["message"]["threadId"] = thread_id
    draft = svc.users().drafts().create(userId="me", body=body_payload).execute()
    return {"id": draft["id"], "messageId": draft["message"]["id"]}


def get_profile() -> dict:
    svc = _service()
    return svc.users().getProfile(userId="me").execute()

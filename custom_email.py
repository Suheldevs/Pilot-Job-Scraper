"""Custom emails: a hand-written email for one company, optionally with a send time.

Stored by the dashboard under the per-profile settings key `custom_emails`:

    {"<company id>": {"subject": "...", "body": "...", "send_at": <epoch ms or null>}}

The text is sent exactly as written: no template tokens, no added signature. The
resume PDF is still attached. With a send time, `auto_apply.py --custom` (cron,
every 5 minutes) sends it; the send time alone queues it, whatever the lead's
grade. Without one, the text simply replaces the template whenever a normal batch
emails that company. The sender never writes this key, so it cannot overwrite an
edit made in the dashboard; "sent" is read from the send log and the stage.
"""

# A server that was down must not send yesterday's email today. Past this, the
# email is "missed" and waits for a new time. Keep in step with index.html.
LATE_LIMIT_MS = 3 * 3600 * 1000


def clean(raw) -> dict:
    """Only the usable entries: each needs a subject and a body."""
    out = {}
    for key, e in (raw.items() if isinstance(raw, dict) else ()):
        if not isinstance(e, dict):
            continue
        subject = " ".join(str(e.get("subject") or "").split())    # a newline would break the header
        body = str(e.get("body") or "").strip()
        if not subject or not body:
            continue
        at = e.get("send_at")
        at = int(at) if isinstance(at, (int, float)) and not isinstance(at, bool) and at > 0 else None
        out[key] = {"subject": subject, "body": body, "send_at": at}
    return out


def timing(entry, now_ms: int) -> str:
    """'untimed' | 'waiting' | 'due' | 'missed'"""
    at = (entry or {}).get("send_at")
    if not at:
        return "untimed"
    if now_ms < at:
        return "waiting"
    return "due" if now_ms - at <= LATE_LIMIT_MS else "missed"

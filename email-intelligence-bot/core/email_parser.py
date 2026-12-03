import re
from email import policy
from email.parser import BytesParser


def parse_email(raw_bytes):
    if isinstance(raw_bytes, str):
        raw_bytes = raw_bytes.encode("utf-8", errors="replace")

    msg = BytesParser(policy=policy.default).parsebytes(raw_bytes)

    headers = {
        "from": msg.get("From", ""),
        "to": msg.get("To", ""),
        "subject": msg.get("Subject", ""),
        "date": msg.get("Date", ""),
    }

    body = _extract_body(msg)
    mentions = _extract_mentions(body)
    priority = _determine_priority(body, msg.get("Subject", ""), mentions)
    attachments = _extract_attachments(msg)

    return {
        **headers,
        "body": body,
        "mentions": mentions,
        "priority": priority,
        "attachments": [a.get("filename") for a in attachments if a.get("filename")],
        "has_attachments": len(attachments) > 0,
    }


def _extract_body(msg):
    body_parts = []
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset("utf-8")
                    body_parts.append(payload.decode(charset, errors="replace"))
            elif content_type == "text/html" and not body_parts:
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset("utf-8")
                    try:
                        html_text = payload.decode(charset, errors="replace")
                        body_parts.append(_strip_html(html_text))
                    except Exception:
                        pass
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset("utf-8")
            body_parts.append(payload.decode(charset, errors="replace"))

    return "\n".join(body_parts).strip()


def _extract_mentions(text):
    mention_pattern = r'@(\w[\w.-]*@\w+\.\w+)'
    return list(set(re.findall(mention_pattern, text or "")))


def _determine_priority(body, subject, mentions):
    text = f"{subject} {body}".lower()

    priority_keywords = {
        "urgent": ["срочно", "urgent", "asap", "immediately", "critical"],
        "high": ["важно", "important", "deadline", "дедлайн", "due"],
        "normal": [],
        "low": ["fwiw", "for your info", "справка"],
    }

    escalation_keywords = [
        "эскалация", "escalat", "руководитель", "manager",
        "проблема", "issue", "проблем", "error", "failure",
    ]

    has_escalation = any(kw in text for kw in escalation_keywords)

    if mentions:
        return "urgent"

    # Check low priority keywords first — if found, skip further checks
    if any(kw in text for kw in priority_keywords.get("low", [])):
        return "normal"

    # Check escalation keywords before priority_keywords to avoid false-positives
    if has_escalation:
        return "high"

    for level in ["urgent", "high"]:
        if any(kw in text for kw in priority_keywords.get(level, [])):
            return level

    return "normal"


def _extract_attachments(msg):
    attachments = []
    if not msg.is_multipart():
        return attachments
    for part in msg.walk():
        content_disposition = part.get("Content-Disposition", "")
        if content_disposition and "attachment" in content_disposition.lower():
            filename = part.get_filename()
            if filename:
                attachments.append({"filename": filename, "size": part.get_size()})
    return attachments


def _strip_html(html_text):
    result = []
    in_tag = False
    for ch in html_text:
        if ch == "<":
            in_tag = True
        elif ch == ">":
            in_tag = False
        elif not in_tag and ch not in ("\n", "\r"):
            result.append(ch)
    return "".join(result).strip()

"""RADAR deterministic extraction: deadlines, events and action requests (no AI, no network).

Port of RADAR's backend/app/services/rule_extraction.py (rules.v1). Self-contained: standard
library only, reads nothing but the input file.

Usage: python radar_extract.py emails.json   (UTF-8 JSON, format in references/output-formats.md)
Prints JSON: {"rules_version", "results": [{"id", "action_required", "action_evidence",
"tasks": [...], "events": [...]}]}.
Rules: only explicit dates become timestamps; numeric dates like 10/12 stay vague; a missing year
is the next occurrence on or after (email date - 7 days); evidence is a <=300-char quote with
one-time codes masked.
"""

import json
import re
import sys
from datetime import date, datetime, time, timedelta, timezone

RULES_VERSION = "rules.v1"
UTC = timezone.utc

_OTP = re.compile(r"\b\d{4,8}\b(?=[^\n]{0,40}\b(code|otp|pin|verification)\b)|(?<=code is )\d{4,8}", re.I)
_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4,
    "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9,
    "sept": 9, "september": 9, "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12,
    "december": 12,
}
_WEEKDAYS = {
    "monday": 0, "mon": 0, "tuesday": 1, "tue": 1, "tues": 1, "wednesday": 2, "wed": 2,
    "thursday": 3, "thu": 3, "thurs": 3, "friday": 4, "fri": 4, "saturday": 5, "sat": 5,
    "sunday": 6, "sun": 6,
}
_MONTH_RE = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
_DAY_RE = r"(\d{1,2})(?:st|nd|rd|th)?"
_YEAR_RE = r"(?:,?\s+(\d{4}))?"
_WD_RE = r"(?:(?:mon|tue|tues|wed|thu|thurs|fri|sat|sun)[a-z]*,?\s+)?"
_MDY = re.compile(rf"\b{_WD_RE}{_MONTH_RE}\s+{_DAY_RE}\b{_YEAR_RE}", re.I)
_DMY = re.compile(rf"\b{_WD_RE}{_DAY_RE}\s+(?:of\s+)?{_MONTH_RE}\b{_YEAR_RE}", re.I)
_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_NUMERIC = re.compile(r"\b(\d{1,2})[/.](\d{1,2})(?:[/.](\d{2,4}))?\b")
_RELATIVE = re.compile(r"\b(today|tonight|tomorrow)\b", re.I)
_NEXT_WEEK = re.compile(r"\b(next week|this week|end of (?:the )?week)\b", re.I)
_ON_WEEKDAY = re.compile(r"\b(?:on|by|this|next|until|before)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", re.I)
_TIME = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)|\b([01]?\d|2[0-3]):([0-5]\d)\b", re.I)
_TIME_RANGE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*(?:-|–|to|until)\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", re.I)
_DEADLINE = re.compile(
    r"\b(deadline|due|closes?|closing|close on|ends? on|no later than|last day|expires?|"
    r"expiring|submit|submission|register|registration|enrol(?:l|ment)?|apply|application|"
    r"pay(?:ment)?|invoice|renew(?:al)?|rsvp|respond by|reply by|by (?:the )?end of)\b", re.I)
_EVENT = re.compile(
    r"\b(meeting|call|interview|webinar|conference|appointment|event|session|workshop|"
    r"seminar|lecture|class|ceremony|orientation|exam|scheduled for|will be held|takes place|"
    r"join us|invit(?:e|ation)|zoom|google meet|teams meeting)\b", re.I)
_ACTION = re.compile(
    r"\b(please (?:reply|respond|confirm|review|sign|submit|send|complete|fill|let us know|"
    r"advise|approve|update|upload|provide|register|pay|schedule)|let me know|"
    r"can you|could you|would you|kindly|action required|action needed|required:|"
    r"rsvp|awaiting your|we need you to|you need to|you must|make sure to|don't forget to|"
    r"remember to)\b", re.I)
_LOCATION = re.compile(r"(?:\blocation|\bvenue|\bwhere|\baddress|\broom)\s*:\s*([^\n]{3,80})", re.I)
_ONLINE = re.compile(r"(zoom\.us|meet\.google\.com|teams\.microsoft\.com|webex\.com)", re.I)
_QUOTE_START = re.compile(r"^(>|on .{4,80} wrote:$|-----original message-----|from: .+@)", re.I)
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])|\n+")
_INVITE_SUBJECT = re.compile(r"^(?:updated )?invitation:\s*(.+?)\s+@\s+(.+)$", re.I)
_SUBJECT_PREFIX = re.compile(r"^\s*((re|fw|fwd|aw|tr)\s*:\s*)+", re.I)
_CATEGORIES = (
    ("registration", re.compile(r"\b(regist(?:er|ration)|enrol(?:l|ment)?|sign[- ]?up|rsvp)\b", re.I)),
    ("application", re.compile(r"\b(apply|applications?|candidacy)\b", re.I)),
    ("assignment", re.compile(r"\b(assignment|homework|coursework|project submission|essay|quiz)\b", re.I)),
    ("payment", re.compile(r"\b(pay(?:ment)?|invoice|bill|balance due|amount due|fee|tuition|renewal)\b", re.I)),
    ("document", re.compile(r"\b(documents?|forms?|transcripts?|certificate|passport|id card|upload|attach)\b", re.I)),
    ("meeting", re.compile(r"\b(meeting|call|interview|appointment)\b", re.I)),
    ("event", re.compile(r"\b(event|conference|webinar|workshop|seminar|ceremony|session)\b", re.I)),
    ("follow_up", re.compile(r"\b(follow[- ]?up|get back to|reply|respond|confirm)\b", re.I)),
)
_BULK_GMAIL = {"CATEGORY_PROMOTIONS", "CATEGORY_SOCIAL", "CATEGORY_FORUMS", "SPAM"}


def mask_secrets(text):
    return _OTP.sub("••••", text)


def clean_subject(subject):
    return _SUBJECT_PREFIX.sub("", subject or "").strip()


def norm_title(title):
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def _strip_quoted(text):
    lines = []
    for line in text.splitlines():
        if _QUOTE_START.match(line.strip()):
            break
        lines.append(line)
    return "\n".join(lines)


def _sentences(text):
    parts = [p.strip() for p in _SENTENCE.split(text)]
    return [p for p in parts if 8 <= len(p) <= 600]


def _infer_year(month, day, received):
    for year in (received.year - 1, received.year, received.year + 1):
        try:
            candidate = date(year, month, day)
        except ValueError:
            return None
        if candidate >= received - timedelta(days=7):
            return candidate
    return None


def _month_date(month_s, day_s, year_s, received):
    month = _MONTHS.get(month_s.lower().rstrip("."))
    if month is None:
        return None
    day = int(day_s)
    if year_s:
        try:
            return date(int(year_s), month, day)
        except ValueError:
            return None
    return _infer_year(month, day, received)


def find_dates(sentence, received):
    """Return (day, precision, text, confidence, start) tuples sorted by position."""
    found, taken = [], []

    def add(d, precision, m, confidence):
        if any(m.start() < e and m.end() > s for s, e in taken):
            return
        taken.append((m.start(), m.end()))
        if d is not None:
            found.append((d, precision, m.group(0).strip(), confidence, m.start()))

    for m in _MDY.finditer(sentence):
        add(_month_date(m.group(1), m.group(2), m.group(3), received), "date", m, 0.9 if m.group(3) else 0.85)
    for m in _DMY.finditer(sentence):
        add(_month_date(m.group(2), m.group(1), m.group(3), received), "date", m, 0.9 if m.group(3) else 0.85)
    for m in _ISO.finditer(sentence):
        try:
            add(date(int(m.group(1)), int(m.group(2)), int(m.group(3))), "date", m, 0.9)
        except ValueError:
            continue
    for m in _RELATIVE.finditer(sentence):
        offset = 1 if m.group(1).lower() == "tomorrow" else 0
        add(received + timedelta(days=offset), "date", m, 0.6)
    for m in _ON_WEEKDAY.finditer(sentence):
        target = _WEEKDAYS[m.group(1).lower()]
        delta = (target - received.weekday()) % 7 or 7
        if m.group(0).lower().startswith("next"):
            delta += 7 if delta < 7 else 0
        add(received + timedelta(days=delta), "date", m, 0.55)
    for m in _NEXT_WEEK.finditer(sentence):
        base = received + timedelta(days=7 if m.group(1).lower() == "next week" else 0)
        add(base + timedelta(days=6 - base.weekday()), "week", m, 0.45)
    for m in _NUMERIC.finditer(sentence):
        if any(m.start() < e and m.end() > s for s, e in taken):
            continue  # 10/12 could be 10 Dec or Oct 12: never an exact date
        taken.append((m.start(), m.end()))
        found.append((received, "vague", m.group(0), 0.3, m.start()))
    return sorted(found, key=lambda f: f[4])


def _hour(h, minute, ampm):
    hour, mins = int(h), int(minute or 0)
    if ampm:
        a = ampm.lower().replace(".", "")
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if a == "pm" else 0)
    if hour > 23 or mins > 59:
        return None
    return time(hour, mins)


def find_times(sentence):
    r = _TIME_RANGE.search(sentence)
    if r:
        end_ampm = r.group(6)
        start = _hour(r.group(1), r.group(2), r.group(3) or end_ampm)
        end = _hour(r.group(4), r.group(5), end_ampm)
        if start and end and end > start:
            return start, end
    for m in _TIME.finditer(sentence):
        t = _hour(m.group(1), m.group(2), m.group(3)) if m.group(1) else _hour(m.group(4), m.group(5), None)
        if t:
            return t, None
    return None, None


def category_for(text):
    for name, pattern in _CATEGORIES:
        if pattern.search(text):
            return name
    return "action"


def _object_after(sentence, verb):
    m = re.search(
        rf"\b{verb}\s+(?:for|to|in|on|of)\s+(?:the\s+|your\s+|our\s+)?(.+?)"
        r"(?:\s+(?:closes?|ends?|is due|are due|deadline|by|before|until|on|will|is|are)\b|[,.;:!?]|$)",
        sentence, re.I)
    if not m:
        return None
    obj = m.group(1).strip(" '\"")
    return obj if 2 <= len(obj) <= 80 else None


def task_title(sentence, category, subject):
    templates = {
        "registration": ("regist(?:ration|er)", "Register for {}"),
        "application": ("appl(?:ication|ications|y)", "Apply for {}"),
        "assignment": ("(?:submit|submission|assignment)", "Submit {}"),
        "payment": ("(?:payment|pay)", "Pay {}"),
    }
    if category in templates:
        verb, fmt = templates[category]
        obj = _object_after(sentence, verb)
        if obj:
            return fmt.format(obj)[:200]
    fallback = {"registration": "Register", "application": "Submit application",
                "assignment": "Submit assignment", "payment": "Make payment",
                "document": "Send required documents", "follow_up": "Reply"}.get(category, "Action needed")
    return f"{fallback}: {subject}"[:200] if subject else fallback


def _to_dt(d, t, tz):
    return datetime.combine(d, t or time(23, 59), tzinfo=tz).astimezone(UTC)


def _evidence(sentence):
    return mask_secrets(re.sub(r"\s+", " ", sentence).strip())[:300]


def extract(subject, text, received, gmail_labels=(), bulk=False, tz=UTC):
    result = {"action_required": False, "action_evidence": None, "tasks": [], "events": []}
    subj = clean_subject(subject)
    received_local = received.astimezone(tz).date()
    promotional = bulk or bool(_BULK_GMAIL & set(gmail_labels))
    body = _strip_quoted(text or "")
    invite = _INVITE_SUBJECT.match(subj)
    sentences = _sentences(f"{subj}.\n{body}") if subj else _sentences(body)
    if invite:
        sentences.insert(0, f"{invite.group(1)} {invite.group(2)}")
    seen_tasks, seen_events = set(), set()
    for sentence in sentences[:200]:
        if _ACTION.search(sentence) and not promotional and not result["action_required"]:
            result["action_required"] = True
            result["action_evidence"] = _evidence(sentence)
        dates = find_dates(sentence, received_local)
        if not dates:
            continue
        exact = next((d for d in dates if d[1] != "vague"), None)
        is_deadline = bool(_DEADLINE.search(sentence))
        is_invite = bool(invite and sentence == sentences[0])
        is_event = bool(_EVENT.search(sentence)) or is_invite
        if is_event and is_deadline and not is_invite and find_times(sentence)[0] is None:
            is_event = False  # the date belongs to the deadline, not to the event
        if is_event and exact and exact[1] == "date" and not (promotional and not invite):
            start_t, end_t = find_times(sentence)
            kind = ("interview" if re.search(r"\binterview\b", sentence, re.I)
                    else "appointment" if re.search(r"\bappointment\b", sentence, re.I)
                    else "meeting" if re.search(r"\b(meeting|call|teams|zoom|meet)\b", sentence, re.I)
                    else "event")
            title = (invite.group(1) if invite and sentence == sentences[0] else subj) or kind.title()
            starts = _to_dt(exact[0], start_t or time(0, 0), tz)
            ends = _to_dt(exact[0], end_t, tz) if end_t else (starts + timedelta(hours=1) if start_t else None)
            loc_m = _LOCATION.search(body) or _LOCATION.search(sentence)
            location = loc_m.group(1).strip()[:120] if loc_m else None
            if location is None and _ONLINE.search(body):
                location = "Online"
            confidence = min(0.9, exact[3] + (0.05 if start_t else -0.1) + (0.05 if invite else 0))
            key = f"{norm_title(title)}|{exact[0]}"
            if key not in seen_events:
                seen_events.add(key)
                result["events"].append({
                    "title": title[:200], "kind": kind, "starts_at": starts.isoformat(),
                    "ends_at": ends.isoformat() if ends and ends >= starts else None,
                    "all_day": start_t is None, "location": location,
                    "evidence": _evidence(sentence), "confidence": round(confidence, 2)})
            if not is_deadline:
                continue
        if is_deadline and not promotional:
            when = exact or dates[0]
            category = category_for(sentence)
            title = task_title(sentence, category, subj)
            start_t, _ = find_times(sentence)
            if when[1] == "date":
                due_at, precision = _to_dt(when[0], start_t, tz), ("datetime" if start_t else "date")
            elif when[1] == "week":
                due_at, precision = _to_dt(when[0], None, tz), "week"
            else:
                due_at, precision = None, "vague"
            confidence = when[3] - (0.15 if precision == "vague" else 0)
            if "CATEGORY_UPDATES" in gmail_labels:
                confidence -= 0.1
            key = norm_title(title)
            if key in seen_tasks:
                continue
            seen_tasks.add(key)
            result["action_required"] = True
            result["action_evidence"] = result["action_evidence"] or _evidence(sentence)
            result["tasks"].append({
                "title": title, "description": None, "category": category,
                "due_at": due_at.isoformat() if due_at else None, "due_precision": precision,
                "due_text": when[2][:200], "evidence": _evidence(sentence),
                "confidence": round(max(0.1, min(0.9, confidence)), 2)})
        if len(result["tasks"]) >= 5 and len(result["events"]) >= 5:
            break
    result["tasks"] = result["tasks"][:5]
    result["events"] = result["events"][:5]
    return result


def parse_dt(value, fallback):
    if not value:
        return fallback
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return fallback
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def user_tz(data, now):
    name = data.get("timezone")
    if name:
        try:
            from zoneinfo import ZoneInfo
            return ZoneInfo(name)
        except Exception:
            pass  # Windows often has no tz database: use the offset of "now"
    return now.tzinfo or UTC


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "usage: radar_extract.py <emails.json>"}))
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        print(json.dumps({"error": f"cannot read input: {exc}"}))
        return 1
    now = parse_dt(data.get("now"), datetime.now(UTC))
    tz = user_tz(data, now)
    results = []
    for e in data.get("emails", []):
        bulk = bool(e.get("list_unsubscribe")) or (e.get("precedence") or "").lower() in ("bulk", "list")
        r = extract(e.get("subject"), e.get("body", ""), parse_dt(e.get("date"), now),
                    e.get("gmail_labels") or (), bulk, tz)
        results.append({"id": e.get("id"), **r})
    out = json.dumps({"rules_version": RULES_VERSION, "results": results}, ensure_ascii=False, indent=1)
    sys.stdout.buffer.write(out.encode("utf-8") + b"\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

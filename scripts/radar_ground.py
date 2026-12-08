"""RADAR grounding check (no AI, no network). Port of backend/app/ai/grounding.py.

Drops every fact, task and job update whose evidence quote does not occur in the email, refuses
exact deadlines that the email does not state, and masks one-time codes.

Usage: python radar_ground.py analyses.json
Input:  {"now": "ISO datetime", "emails": [{"id", "subject", "body"}],
         "analyses": [{"id", "summary", "facts": [...], "tasks": [...], "job": {...} | null}]}
        (analysis fields as in references/output-formats.md)
Output: {"results": [{"id", "summary", "facts", "tasks", "job", "dropped", "dropped_items"}]}
"""

import json
import re
import sys
from datetime import date, datetime, time, timedelta, timezone

UTC = timezone.utc
_WS = re.compile(r"\s+")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})
_OTP = re.compile(r"\b\d{4,8}\b(?=[^\n]{0,40}\b(code|otp|pin|verification)\b)|(?<=code is )\d{4,8}", re.I)


def _norm(text):
    return _WS.sub(" ", text).strip().lower().translate(_QUOTES)


def occurs(quote, source):
    q = _norm(quote or "")
    return len(q) >= 3 and q in _norm(source)


def mask_secrets(text):
    return _OTP.sub("••••", text or "")


def parse_due(task, source, now):
    """(due_at ISO or None, precision). Week -> end of the week; vague -> no timestamp."""
    precision = task.get("due_precision") or "none"
    if precision in ("none", "vague"):
        return None, precision
    if task.get("due_text") and not occurs(task["due_text"], source):
        return None, "vague"  # the claimed phrase isn't in the email
    if precision == "week":
        end = (now + timedelta(days=6 - now.weekday())).replace(hour=23, minute=59, second=0, microsecond=0)
        return end.isoformat(), "week"
    iso = task.get("due_iso")
    if not iso:
        return None, "vague"
    try:
        if precision == "date" or len(iso) == 10:
            d = date.fromisoformat(iso[:10])
            return datetime.combine(d, time(23, 59), tzinfo=UTC).isoformat(), "date"
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return (dt if dt.tzinfo else dt.replace(tzinfo=UTC)).isoformat(), "datetime"
    except ValueError:
        return None, "vague"


def ground(analysis, source, now):
    out = {"id": analysis.get("id"), "summary": mask_secrets(analysis.get("summary", ""))[:300],
           "facts": [], "tasks": [], "job": None, "dropped": 0, "dropped_items": []}

    def drop(kind, item):
        out["dropped"] += 1
        out["dropped_items"].append({"kind": kind, "evidence": mask_secrets(str(item.get("evidence", "")))[:120]})

    for fact in (analysis.get("facts") or [])[:20]:
        if occurs(fact.get("evidence"), source):
            out["facts"].append({**fact, "statement": mask_secrets(fact.get("statement", ""))[:500],
                                 "evidence": mask_secrets(fact.get("evidence", ""))[:300]})
        else:
            drop("fact", fact)
    for task in (analysis.get("tasks") or [])[:10]:
        if not occurs(task.get("evidence"), source) or not str(task.get("title", "")).strip():
            drop("task", task)
            continue
        due_at, precision = parse_due(task, source, now)
        out["tasks"].append({**task, "due_at": due_at, "due_precision": precision,
                             "evidence": mask_secrets(task.get("evidence", ""))[:300]})
    job = analysis.get("job")
    if job:
        if occurs(job.get("evidence"), source) and str(job.get("company", "")).strip():
            out["job"] = job
        else:
            drop("job", job)
    return out


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "usage: radar_ground.py <analyses.json>"}))
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        print(json.dumps({"error": f"cannot read input: {exc}"}))
        return 1
    try:
        now = datetime.fromisoformat(str(data.get("now")).replace("Z", "+00:00"))
        now = now if now.tzinfo else now.replace(tzinfo=UTC)
    except ValueError:
        now = datetime.now(UTC)
    sources = {e.get("id"): f"{e.get('subject', '')}\n{e.get('body', '')}" for e in data.get("emails", [])}
    results = []
    for a in data.get("analyses", []):
        if a.get("id") not in sources:
            results.append({"id": a.get("id"), "error": "no email with this id in the input"})
            continue
        results.append(ground(a, sources[a["id"]], now))
    sys.stdout.buffer.write(json.dumps({"results": results}, ensure_ascii=False, indent=1).encode("utf-8") + b"\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

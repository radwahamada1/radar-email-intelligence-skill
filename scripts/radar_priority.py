"""RADAR priority scoring (no AI, no network). Port of backend/app/services/priority.py.

Usage: python radar_priority.py emails.json
Input: the common script input (references/output-formats.md). Each email also carries
  "categories": [...]                  RADAR category ids (from the classification step)
  "category_scores": {id: 0..1}        optional model scores
  "action_required": true|false        optional (from radar_extract.py or the analysis)
  "due_at": "ISO datetime" | null      optional earliest real deadline
  "sender_rule": "important"|"muted"   optional, only if the user said so
Gmail labels STARRED and IMPORTANT are read from "gmail_labels".
Prints JSON: {"results": [{"id", "score", "level", "reasons": [{"factor", "points"}]}]}.
"""

import json
import sys
from datetime import datetime, timezone

UTC = timezone.utc
LABEL_POINTS = {
    "job_application": 18, "finance": 12, "security_account": 12, "travel": 10,
    "customer_support": 8, "reminders": 8, "business": 8, "events": 6, "personal": 8,
    "newsletters": -12, "promotions": -18,
}
LEVELS = ((70, "critical"), (45, "high"), (25, "medium"))
BASE = 25


def level_for(score):
    for threshold, name in LEVELS:
        if score >= threshold:
            return name
    return "low"


def score(labels, label_scores, direct_to_user, bulk, sender_rule=None, action_required=False,
          due_at=None, gmail_important=False, starred=False, now=None):
    now = now or datetime.now(UTC)
    reasons = []

    def add(points, factor):
        if points:
            reasons.append({"factor": factor, "points": points})

    if sender_rule == "important":
        add(30, "Sender marked important")
    elif sender_rule == "muted":
        add(-30, "Sender muted")
    if starred:
        add(20, "Starred in Gmail")
    if gmail_important:
        add(12, "Marked important by Gmail")
    if bulk:
        add(-10, "Bulk or mailing-list email")
    elif direct_to_user:
        add(5, "Sent directly to you")
    for label in labels:
        pts = round(LABEL_POINTS.get(label, 0) * min(1.0, label_scores.get(label, 1.0) + 0.2))
        add(pts, f"Category: {label.replace('_', ' ')}")
    if action_required:
        add(15, "Asks you to do something")
    if due_at is not None:
        hours = (due_at - now).total_seconds() / 3600
        if hours < -168:
            pass  # passed over a week ago: no longer urgent
        elif hours < 0:
            add(35, "Deadline passed")
        elif hours <= 24:
            add(25, "Due within 24 hours")
        elif hours <= 72:
            add(15, "Due within 3 days")
        elif hours <= 168:
            add(8, "Due this week")
    total = max(0, min(100, BASE + sum(int(r["points"]) for r in reasons)))
    return {"score": total, "level": level_for(total), "reasons": reasons}


def parse_dt(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def addresses(values):
    out = set()
    for v in values or []:
        v = str(v)
        out.add((v.split("<")[-1].rstrip(">") if "<" in v else v).strip().lower())
    return out


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "usage: radar_priority.py <emails.json>"}))
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        print(json.dumps({"error": f"cannot read input: {exc}"}))
        return 1
    now = parse_dt(data.get("now")) or datetime.now(UTC)
    user = (data.get("user_address") or "").strip().lower()
    results = []
    for e in data.get("emails", []):
        labels = [c for c in e.get("categories", []) if c in LABEL_POINTS]
        gl = set(e.get("gmail_labels") or [])
        bulk = bool(e.get("list_unsubscribe")) or (e.get("precedence") or "").lower() in ("bulk", "list")
        r = score(labels, e.get("category_scores") or {}, bool(user) and user in addresses(e.get("to")),
                  bulk, e.get("sender_rule"), bool(e.get("action_required")), parse_dt(e.get("due_at")),
                  "IMPORTANT" in gl, "STARRED" in gl, now)
        results.append({"id": e.get("id"), **r})
    sys.stdout.buffer.write(json.dumps({"results": results}, ensure_ascii=False, indent=1).encode("utf-8") + b"\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

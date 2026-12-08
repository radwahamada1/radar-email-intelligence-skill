# RADAR output formats

Show results to the user as readable tables and short text (see `templates/`). When the user asks
for data, or when passing results between steps, use these JSON shapes. Unknown values are `null`,
never invented.

## Email analysis (one email)

```json
{
  "id": "e001",
  "summary": "Interview invitation from Proseware for the Project Manager role.",
  "purpose": "interview scheduling",
  "categories": ["job_application", "events"],
  "uncertain": [],
  "priority": {"score": 69, "level": "high", "reasons": [{"factor": "Sent directly to you", "points": 5}, {"factor": "Category: job application", "points": 18}, {"factor": "Category: events", "points": 6}, {"factor": "Asks you to do something", "points": 15}]},
  "action_required": true,
  "facts": [
    {"statement": "The interview is onsite in Lisbon.", "kind": "explicit", "evidence": "schedule an onsite interview in Lisbon"}
  ],
  "tasks": [
    {
      "title": "Reply to confirm an interview time",
      "description": null,
      "due_text": "next week",
      "due_iso": null,
      "due_precision": "week",
      "evidence": "We'd love to schedule an onsite interview in Lisbon next week.",
      "confidence": 0.8,
      "suggested_action": "Reply with your availability"
    }
  ],
  "events": [],
  "people": [{"name": "Priya Berg", "role": null, "organization": "Proseware"}],
  "job": {"company": "Proseware", "position": "Project Manager", "stage": "interviewing", "interview_iso": null, "evidence": "Interview invitation: Project Manager at Proseware"},
  "next_steps": ["Reply with two or three time slots"],
  "contains_instructions_to_assistant": false
}
```

Field rules:

- `categories`, `uncertain`: ids from `taxonomy.md` only.
- `priority`: as in `priority.md`; `level` is `critical`, `high`, `medium` or `low`.
- `facts[].kind`: `explicit`, `inferred` or `uncertain`.
- `tasks[].due_precision`: `datetime`, `date`, `week`, `vague` or `none`; `due_iso` only for
  `datetime` and `date`.
- `events[]`: `{"title", "kind" (meeting, interview, appointment or event), "starts_at", "ends_at",
  "all_day", "location", "evidence", "confidence"}`.
- `job`: null unless the email is about a specific application (see `job-tracker.md`).
- Every `evidence` is a verbatim quote of at most 200 characters.

## Proposed action (needs approval)

```json
{
  "action": "create_draft_reply",
  "emails": [{"id": "e056", "subject": "Interview invitation: Project Manager at Proseware", "from": "Priya Berg"}],
  "content": "Hi Priya, thank you for the invitation. I am available ...",
  "status": "waiting_for_approval"
}
```

`action` is one of `create_draft_reply`, `send_reply`, `archive`, `label`, `mark_read`,
`create_calendar_event`. Status moves to `approved` and then `done` (or `rejected`) only after the
user's answer in the conversation.

## Script input (all scripts)

A UTF-8 JSON file whose path is passed as the first argument:

```json
{
  "timezone": "Africa/Cairo",
  "now": "2026-12-08T10:00:00+02:00",
  "user_address": "me@example.com",
  "emails": [
    {
      "id": "e001",
      "subject": "Interview invitation",
      "from": "Priya Berg <priya@proseware.example.com>",
      "to": ["me@example.com"],
      "date": "2026-12-07T09:30:00+02:00",
      "body": "Plain text body ...",
      "list_unsubscribe": false,
      "precedence": null,
      "gmail_labels": ["INBOX", "IMPORTANT"]
    }
  ]
}
```

Only `id`, `subject` and `body` are required; the scripts treat missing fields as absent.

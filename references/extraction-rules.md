# RADAR evidence-based extraction

These are RADAR's accuracy rules for summaries, facts, deadlines and tasks. They exist so that the
user can trust every item: if it is not in the email, it is not in the answer.

## Evidence

- Every fact, task, deadline and job update needs an `evidence` field: a short **verbatim** quote
  (copied exactly, at most 200 characters) from the email subject or body.
- An item without a real quote is discarded, not softened. `scripts/radar_ground.py` checks quotes
  and drops the ones that do not occur in the email.
- Mark each fact `explicit` (stated directly), `inferred` (a reasonable reading) or `uncertain`
  (ambiguous).

## Deadlines and dates

- Copy the deadline phrase verbatim into `due_text`.
- Fill `due_iso` **only** when the email gives an unambiguous calendar date or date and time
  ("December 5, 2026", "5 Dec at 17:00", "2026-12-05").
- Relative or vague timing ("next week", "soon", "by Friday" with no date, "end of month") gets
  `due_iso: null` and precision `week` or `vague`. Never compute a date yourself.
- Numeric dates such as 10/12 are ambiguous (10 December or October 12): precision `vague`.
- A month and day without a year means the next occurrence on or after (email date - 7 days).
- "today", "tomorrow" and weekday names can be resolved against the email's date, with lower
  confidence; say that you did.
- `scripts/radar_extract.py` applies these rules deterministically and finds dates, deadlines,
  meetings and action requests without any AI.

Precision values: `datetime`, `date`, `week`, `vague`, `none`.

## Tasks

- A task is something the **recipient** must do: reply, pay, register, attend, submit, confirm,
  sign, upload.
- Do not invent tasks for informational or promotional email. Return `tasks: []` when there are
  none. Promotional or bulk email never produces tasks.
- "Registration for the conference closes on Dec 10": the date belongs to the deadline
  (a task), not to the conference. Only a stated time makes it an event as well.
- `confidence` (0 to 1) is how sure you are that the task is real and correctly described.
- At most 5 tasks and 5 events per email.

## Summary style

- `summary`: one or two plain sentences, at most 300 characters: what the email is and why it
  matters.
- `purpose`: a few words ("interview scheduling", "invoice", "newsletter").
- `next_steps`: at most 3 short suggestions for the recipient, or none.

## Secrets

Never repeat one-time codes, passwords, full card or account numbers. Write "a verification code".
Codes of 4 to 8 digits near the words code, OTP, PIN or verification are masked as `••••`.

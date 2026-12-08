# RADAR job tracker

RADAR follows each job application through its stages, using only emails the user has.

## Which emails count

- Only emails with the `job_application` category about a **specific** application or
  opportunity: confirmations, assessments, interview invitations, offers, rejections, recruiter
  outreach for a named role.
- Job-board marketing ("Upgrade to Premium and get hired faster") is `promotions`, not a job
  update.

## The update for one email

| Field | Rule |
|---|---|
| `company` | The company name as written in the email |
| `position` | The role as written, or null |
| `stage` | `applied`, `assessment`, `interviewing`, `offer`, `rejected`, `withdrawn` or `other` |
| `interview_iso` | Only an unambiguous interview date or date and time, else null |
| `evidence` | Verbatim quote supporting the stage |

Recruiter outreach for a role the user has not applied to is `other` until the user applies.

## Combining emails into one application

Group updates by company (and position when known), oldest email first.

- Stage order: `applied` (0) < `assessment` (1) < `interviewing` (2) < `offer` (3).
- A later email moves the application forward only to a **higher** stage; an older or lower-stage
  email never moves it back.
- `rejected` and `withdrawn` are final: once seen, later non-final emails do not change the stage.
- Keep the next interview date if one is known, and the date of the last activity.

## Table to show

| Company | Position | Stage | Next interview | Last activity | Evidence |
|---|---|---|---|---|---|

Sort by next interview (soonest first), then by last activity (newest first). Say plainly when the
inbox shows no job emails.

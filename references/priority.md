# RADAR priority scoring

RADAR's priority is transparent: start at 25 points, add or subtract points for each signal, clamp
to 0-100, and always show the reasons. No guessing: a signal you cannot see counts as absent.
`scripts/radar_priority.py` computes exactly this; without scripts, apply the table by hand.

## Points

| Signal | Points |
|---|--:|
| Sender the user marked important | +30 |
| Sender the user muted | -30 |
| Starred in Gmail | +20 |
| Marked Important by Gmail | +12 |
| Bulk or mailing-list email (List-Unsubscribe header, or Precedence: bulk or list) | -10 |
| Otherwise, the user's address is in the To field | +5 |
| Asks the user to do something | +15 |
| Deadline already passed (less than 7 days ago) | +35 |
| Due within 24 hours | +25 |
| Due within 3 days | +15 |
| Due within 7 days | +8 |

Plus, for each category the email has:

| Category | Points |
|---|--:|
| job_application | +18 |
| finance | +12 |
| security_account | +12 |
| travel | +10 |
| business, customer_support, personal, reminders | +8 |
| events | +6 |
| newsletters | -12 |
| promotions | -18 |

When a category comes with a model score s between 0 and 1, its points are scaled by
min(1, s + 0.2). With no score, use the full points. A deadline that passed more than 7 days ago
adds nothing. Only a deadline with a real date (precision `date` or `datetime`, or `week`) counts.

## Levels

| Score | Level |
|---|---|
| 70 or more | **Critical** |
| 45 to 69 | **High** |
| 25 to 44 | **Medium** |
| below 25 | **Low** |

## How RADAR uses the level

- Critical and High: surface first; extract tasks and events; mention them in the Today brief.
- Medium: list by category, no interruption.
- Low: never act on them automatically. At most, suggest archiving a batch of old Low emails as one
  proposal the user must approve. Never delete.

Always report the reasons, for example: "High (58): Category: job application +18, Asks you to do
something +15, Due within 3 days +15, Sent directly to you +5".

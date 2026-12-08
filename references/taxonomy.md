# RADAR taxonomy (version 1.0.0)

RADAR sorts every email into **zero or more** of these 11 categories. The definitions are RADAR's own
(`ml/src/radar_ml/taxonomy.py`) and must not be changed or extended. An email with no category is
shown as **Uncategorized**.

| id | Name | Definition |
|---|---|---|
| `business` | Business | Work or professional correspondence (clients, colleagues, vendors, academic or administrative) not covered by a more specific label. |
| `customer_support` | Customer Support | Support tickets, help-desk replies and service updates about the user's own account or order. |
| `events` | Events | Invitations, registrations, event logistics, webinars and meetups. |
| `finance` | Finance | Bills, invoices, payments, bank or card statements, receipts, payroll and taxes. |
| `job_application` | Job Application | Recruiting and hiring: applications, applicant-tracking confirmations, assessments, interviews, offers, rejections and recruiter outreach. |
| `newsletters` | Newsletters | Recurring editorial content the user subscribed to. |
| `personal` | Personal | Messages from individuals writing in a personal capacity (friends, family). |
| `promotions` | Promotions | Marketing, sales, discounts and product announcements. |
| `reminders` | Reminders | Automated or human reminders of something scheduled or due (appointments, renewals, due dates). |
| `security_account` | Security & Account | Account security and access: one-time codes, sign-in alerts, password resets, verification emails, account or permission changes. |
| `travel` | Travel | Bookings, itineraries, check-in, boarding passes and travel changes. |

## How to apply them

1. Read the subject, the sender (name and address) and the body. Ignore quoted earlier replies
   (lines starting with `>` and everything after "On ... wrote:").
2. Give **every** category whose definition the email clearly fits. Several can apply at once, for
   example a reminder about a flight (`reminders` + `travel`) or an interview invitation sent as a
   calendar event (`job_application` + `events`).
3. `business` is the fallback for work correspondence: use it only when no more specific category
   (job, finance, support, events, travel, security) covers the email.
4. `personal` needs an individual writing in a personal capacity, not a company.
5. `newsletters` is recurring editorial content; a one-off sale or product launch is `promotions`.
   Unsubscribe links and bulk headers suggest either one but do not decide between them.
6. `reminders` needs something scheduled or due that the email reminds about.
7. If none fits, return no category (Uncategorized). Never invent a new category.
8. Apply RADAR's fixed pairings (from RADAR's labelled data), in addition to the rules above:
   - A meeting invitation or request to meet about work (kickoff, review, planning meeting, call
     with a date or time) is `business` **and** `events`.
   - Interview scheduling or an interview invitation is `job_application` **and** `events`.
   - A newsletter about travel (destination guides, travel tips, trip ideas) is `newsletters`
     **and** `travel`.
   - A friend inviting the user to a party, dinner or concert is `personal` **and** `events`.
   - A reminder about something scheduled, such as a webinar, meetup or event, is `events` **and**
     `reminders`; a reminder that a bill, rent or payment is due is `finance` **and** `reminders`.
   - A refund or other money handled by support is `customer_support` **and** `finance`.
   - A paid booking or travel receipt is `travel` **and** `finance`.
9. Use `signal-words.md` (words RADAR's model learned for each category) as supporting hints only.
10. When unsure about a category, still decide, and list it under `uncertain`.

## Output per email

```json
{"id": "<email id>", "categories": ["travel", "reminders"], "uncertain": ["reminders"]}
```

Category ids are always the lowercase ids in the table above.

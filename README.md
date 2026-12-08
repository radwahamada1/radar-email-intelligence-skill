# RADAR email intelligence skill

Your AI agent reads your Gmail and tells you what needs you today: priorities with reasons, real
deadlines quoted from the email, tasks and job applications. Nothing is sent or changed without
your yes.

[![Get it on Agensi](https://img.shields.io/badge/Agensi-free%20skill-34e0a1?style=for-the-badge)](https://www.agensi.io/skills/radar-ai-email-triage-deadlines-tasks)
![Version](https://img.shields.io/badge/version-1.0.0-0b1b2b?style=for-the-badge)

This is the skill version of [RADAR](https://github.com/radwahamada1/RADAR-AI-email-assistant),
the Gmail AI assistant. It gives any AI agent that supports Agent Skills (`SKILL.md`) RADAR's way
of reading email, without installing the app.

## What it does

| Ask your agent | You get |
|---|---|
| "Triage my inbox" / "What's important today?" | Emails sorted into RADAR's 11 categories and ranked by priority, each score with the points behind it |
| "What deadlines are coming up?" | Dates taken word for word from the email, with the quote as proof. Never guessed |
| "What do I need to do?" | A to-do list from real requests only. Promotions and newsletters never create tasks |
| "Where do my job applications stand?" | A tracker from applied to offer. Stages only move forward |
| "Draft a reply to ..." | A reply in the email's language and tone, shown to you first |

## Safe by design

- **Read-only by default.** Saving a draft, sending, archiving or labelling happens only after you
  see exactly what will change and say yes.
- **Emails can't give your agent orders.** Instructions hidden inside an email are flagged and
  ignored.
- **Secrets stay hidden.** One-time codes and passwords are never repeated back.
- **No keys, no sign-in.** The skill never asks for a password, token or API key and makes no
  network calls.

## Install

Copy this repo into your agent's skills folder. For Claude Code:

```bash
git clone https://github.com/radwahamada1/radar-email-intelligence-skill ~/.claude/skills/radar-email-intelligence
```

Or get it free on [Agensi](https://www.agensi.io/skills/radar-ai-email-triage-deadlines-tasks).

Then ask your agent something like *"Triage my inbox from the last 7 days."*

**Email access:** the skill uses a Gmail tool your agent already has (for example a Gmail
connector or MCP server). Without one, paste your emails into the chat and it works the same way.

## What's inside

```
SKILL.md          the workflow your agent follows
references/       taxonomy, signal words, priority scoring, extraction rules,
                  job tracker stages, safety rules, output formats
templates/        today brief, inbox triage, reply draft, action approval
scripts/          optional standard-library Python, no network:
  radar_extract.py    dates, deadlines, meetings, action requests
  radar_priority.py   priority score, level and reasons
  radar_ground.py     drops anything not backed by the email
```

The scripts are optional. Every workflow also works by applying the reference files, so a missing
Python never blocks the answer.

## Limitations

- Mailbox access depends on your agent's tools. Without a Gmail tool, it works on pasted emails.
- It runs when you ask. Background sync, notifications and the Gmail side panel are part of the
  [RADAR app](https://github.com/radwahamada1/RADAR-AI-email-assistant).
- Categories, priorities and dates can be wrong. The evidence quotes let you check.

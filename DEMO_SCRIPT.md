# 🎬 Demo Script — Incident-to-Resolution Pipeline
## Cursor Hack London 2026 | Judge Presentation Notes

**Target time:** 3–4 minutes  
**Aim:** Every judge should understand the value within the first 30 seconds.

---

## [0:00 – 0:30] The Problem (30s) — MEMORISE THIS

> *"It's 3am. Your production API crashes. PagerDuty screams at your phone.
> You open your laptop, half-asleep, and spend 45 minutes finding the bug,
> writing a fix, and opening a PR.*
>
> *What if that whole process — investigate, fix, safety-check, PR, Slack, Linear —
> happened in under 2 minutes? Automatically. While you slept."*

---

## [0:30 – 1:00] Architecture (30s)

**Point at the diagram in README:**

> *"PagerDuty fires a webhook → Cursor Automation wakes up → it searches the
> codebase for the root cause → writes a minimal fix → sends it through White
> Circle safety validation → opens a GitHub PR with the full investigation
> baked in — root cause, files read, git history reviewed — then posts to
> Slack and creates a Linear ticket.*
>
> *Four systems. Under 2 minutes. Zero humans.*"

---

## [1:00 – 2:30] LIVE DEMO (90s) — THE MONEY SHOT

### Setup (do this BEFORE the demo starts)
- [ ] Terminal window open in `incident-resolver/`
- [ ] GitHub repo open in browser — `https://github.com/your-org/incident-resolver`
- [ ] Slack channel open
- [ ] Linear board open

### Step 1 — Show the buggy app
Open `demo-app/app.py` in Cursor:
> *"Here's our demo app. Notice line 15 — no bounds check.
> GET /users/5 will throw IndexError: list index out of range."*

### Step 2 — Fire the incident
```bash
# Paste this into terminal — do it LIVE
curl -X POST YOUR_CURSOR_WEBHOOK_URL \
  -H "Content-Type: application/json" \
  -d '{
    "event": {
      "data": {
        "id": "TEST001",
        "title": "IndexError in /users endpoint",
        "urgency": "high",
        "service": {"summary": "demo-api"},
        "body": {"details": {"body": "IndexError: list index out of range in app.py line 15"}},
        "html_url": "https://pagerduty.com/incidents/TEST001",
        "created_at": "2026-04-02T19:00:00Z"
      }
    }
  }'
```

> *"I just fired a PagerDuty incident. Watch."*

### Step 3 — Show the Cursor Automation working
Switch to the **Cursor Automations panel** — show the agent running:

> *"The agent is now reading our codebase, searching for IndexError, reading
> app.py, checking git history..."*

### Step 4 — Show the PR appear (GitHub tab)
> *"There — the PR. [AUTO-FIX] Incident #TEST001.*
> *Look at the PR body: root cause analysis, files it read, safety check result.*
> *White Circle scanned the diff and gave it a 0.95 safety score."*

### Step 5 — Show Slack
> *"Slack message landed. Incident title, root cause, link to PR, time taken."*

### Step 6 — Show Linear (optional, if time)
> *"And the Linear ticket for the team to track it."*

---

## [2:30 – 3:00] Close (30s)

> *"This agent runs 24/7. It costs nothing when idle.
> Every single incident gets a first-pass investigation and a safe fix PR
> in under 2 minutes.
>
> Engineers still review and merge — we're not removing the human.
> We're just giving them a head start."*

---

## Backup if Live Demo Fails

If anything breaks live, switch to the screen recording:
- Open QuickTime recording of a successful run
- Keep it short — just show the terminal output + PR body + Slack

Or run locally:
```bash
python -m src.main --mock --incident-id TEST001
```
This shows the full pipeline summary in the terminal — still visually impressive.

---

## Key Talking Points (judge Q&A)

**"Why not just use an on-call rotation?"**
> On-call is for the merge decision. This handles the tedious part — finding the bug and writing the first fix. On-call engineers should review, not hunt.

**"What stops it from merging bad code?"**
> Three layers: (1) White Circle safety check on every diff, (2) `.cursorrules` explicitly forbids auto-merge, (3) CI must pass before merge is even possible.

**"What if the agent can't find the root cause?"**
> It still opens a PR — but with an `INVESTIGATION.md` documenting what it searched and what it couldn't determine. Investigation work still saved, human takes over.

**"Is this just ChatGPT?"**
> No — it's Cursor Automations: a dedicated agent runtime with codebase context, git history, and MCP tool access. It can actually read your files, not just text from a prompt.

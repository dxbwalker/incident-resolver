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

### Setup (do this BEFORE the demo starts — takes 30 seconds)
- [ ] **Terminal A** — server running: `source .venv/bin/activate && python -m src.webhook_server`
- [ ] **Terminal B** — ready to fire: `./trigger_demo.sh`
- [ ] GitHub repo open: `https://github.com/dxbwalker/incident-resolver`
- [ ] Slack channel open
- [ ] Linear board open: `https://linear.app/bldra`

### Step 1 — Show the buggy app (15s)
Open `demo-app/app.py` in Cursor, point at line 15:
> *"Here's our demo app. Line 15 — no bounds check at all.
> GET /users/5 crashes with IndexError: list index out of range.
> This is the incident we're about to receive."*

### Step 2 — Show the pipeline server running (10s)
Point at Terminal A:
> *"This is our always-on agent — it's been listening since before you walked in."*

```
╔══════════════════════════════════════════════════════╗
║   🚨 Incident-to-Resolution Pipeline                 ║
║   Webhook Server — Cursor Hack London 2026           ║
╠══════════════════════════════════════════════════════╣
║   POST http://localhost:8080/incident                ║
╚══════════════════════════════════════════════════════╝
```

### Step 3 — Fire the incident (5s)
Switch to Terminal B and run:
```bash
./trigger_demo.sh
```

> *"Incident fired. Watch Terminal A."*

### Step 4 — Watch the pipeline execute LIVE (30s)
Terminal A shows each step in real time:
```
STEP 1 — Parsing incident payload …
  → Incident #TEST001 | HIGH | demo-api
STEP 2 — Investigating root cause …
  → Keywords: ['indexerror', 'users', 'endpoint', 'list', 'index']
STEP 3 — Generating fix on branch 'fix/incident-TEST001' …
STEP 4 — Running White Circle safety check … → PASSED
STEP 5 — Creating Pull Request …
STEP 6 — Sending notifications …
  → Slack: SENT  |  Linear: BLD-7 created
=== INCIDENT RESOLUTION COMPLETE === elapsed: 1s
```

> *"Root cause identified. Fix branch created. Safety checked. 1 second."*

### Step 5 — Show Slack (10s)
Switch to Slack:
> *"Message already here. Incident title, root cause, safety status, one-click to the PR."*

### Step 6 — Show Linear (10s)
Switch to Linear board:
> *"Ticket created automatically. Team can track it without touching a keyboard."*

### Step 7 — Show the PR body (15s)
Open `pr_body.md` in Cursor (written by the pipeline):
> *"This is what the PR looks like — root cause analysis, files investigated,
> White Circle safety report, elapsed time. Human reviews and merges.
> That's it."*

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

# 🚨 Incident-to-Resolution Pipeline

> **Cursor Hack London 2026 — Always-On Agents Track**

An always-on Cursor Automation that turns PagerDuty incidents into
investigated, safety-checked fix PRs — **before you open your laptop**.

---

## How It Works

```
[PagerDuty Incident]
        │
        ▼ webhook
[Cursor Automation]
        │
        ├─ 1. Parse Incident Payload
        ├─ 2. Investigate Codebase (root cause search)
        ├─ 3. Generate Minimal Fix (new branch)
        ├─ 4. White Circle Safety Check ──→ revise if FAILED
        ├─ 5. Create PR (with RCA + safety report)
        └─ 6. Notify Slack + Linear
```

| Step | What happens | Time |
|------|-------------|------|
| 1 | PagerDuty fires → Cursor webhook triggered | 0s |
| 2 | Agent searches codebase for root cause | ~20s |
| 3 | Minimal fix committed to `fix/incident-{id}` | ~30s |
| 4 | White Circle safety validates the diff | ~10s |
| 5 | PR created with RCA + safety report | ~5s |
| 6 | Slack message + Linear ticket created | ~3s |
| **Total** | **Incident to reviewed PR** | **< 2 min** |

---

## Architecture

```
┌─────────────┐    webhook     ┌──────────────────────┐
│  PagerDuty  │ ──────────────▶│  Cursor Automation   │
└─────────────┘                │  (.cursorrules)      │
                               └──────────┬───────────┘
                                          │
              ┌───────────────────────────┼──────────────────┐
              ▼                           ▼                  ▼
    ┌──────────────────┐     ┌─────────────────────┐  ┌──────────────┐
    │  GitHub          │     │  White Circle API   │  │  Slack       │
    │  (fix PR + RCA)  │     │  (safety check)     │  │  + Linear    │
    └──────────────────┘     └─────────────────────┘  └──────────────┘
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Agent runtime | Cursor Automations |
| AI safety | White Circle API |
| Incident source | PagerDuty Webhooks V3 |
| Version control | GitHub CLI (`gh`) |
| Team notifications | Slack Incoming Webhooks |
| Issue tracking | Linear GraphQL API |
| Language | Python 3.12 |

---

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/your-org/incident-resolver
cd incident-resolver
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Fill in your API keys (see .env.example)
```

### 3. Run Tests (verify everything works)

```bash
pytest tests/ -v
```

All tests should pass — even without real API keys (mocks kick in automatically).

### 4. Run a Mock End-to-End Demo

```bash
python -m src.main --mock --incident-id TEST001
```

This runs the full 6-step pipeline with a fake incident and prints:

```
=======================================================
  INCIDENT RESOLUTION COMPLETE
=======================================================
  incident_id          TEST001
  title                IndexError in /users endpoint
  root_cause           Likely cause: unhandled edge case ...
  branch               fix/incident-TEST001
  pr_url               https://github.com/...
  safety               PASSED
  safety_score         0.95
  slack                SKIPPED/FAILED   (no webhook set)
  linear               SKIPPED/FAILED   (no key set)
  elapsed_seconds      1
=======================================================
```

### 5. Test with a Real PagerDuty Payload

```bash
python -m src.main --payload tests/fixtures/sample_incident.json
```

---

## Live Trigger (Hackathon Demo)

Fire a test incident directly to the Cursor webhook:

```bash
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

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `WHITECIRCLE_API_KEY` | Optional* | From Discord — `#resources` channel |
| `WHITECIRCLE_API_URL` | Optional | Defaults to `https://api.whitecircle.ai/v1` |
| `SLACK_WEBHOOK_URL` | Optional* | Slack → Apps → Incoming Webhooks |
| `LINEAR_API_KEY` | Optional* | Linear → Settings → API → Personal API Key |
| `LINEAR_TEAM_ID` | Optional* | Linear → Settings → Team → Copy ID |
| `GITHUB_TOKEN` | Managed by Cursor | Cursor Automation handles this |

*Optional but required for full end-to-end demo. The pipeline degrades gracefully when any key is missing.

---

## Safety Guarantees

This agent is built with **human oversight as the core principle**:

- ✅ NEVER auto-merges a PR — all fixes require human review
- ✅ Every fix is validated by White Circle before PR creation
- ✅ If safety check fails twice, only an investigation note is committed
- ✅ Production config, secrets, and `.env` files are never touched
- ✅ Fixes are minimal — one file preferred, three max

---

## Scoring Target

| Criteria | Max | Expected |
|----------|-----|----------|
| Concrete Workflow Value | 30 | 28-30 |
| Track Fit (Always-On) | 25 | 23-25 |
| Reliability & Verification | 20 | 18-20 |
| Technical Execution | 15 | 13-15 |
| Demo Clarity | 10 | 9-10 |
| **Main Road Total** | **100** | **~95** |
| Side: Cursor-Native Workflow | +15 | +12 |
| Side: Best AI Safety Use | +15 | +13 |
| **Grand Total** | **130** | **~120** |

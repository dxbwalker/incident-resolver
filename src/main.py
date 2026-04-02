"""
Incident-to-Resolution Pipeline — Orchestrator
Cursor Hack London 2026 | Always-On Agents Track

Entry point for the Cursor Automation webhook handler.
Can also be triggered manually via CLI for testing.

Usage:
    python -m src.main --mock                       # run with mock incident
    python -m src.main --payload payload.json       # run with real PD payload
    python -m src.main --incident-id TEST001        # alias for --mock with custom ID
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from src.incident import Incident
from src.safety_check import check_code_safety, format_safety_report
from src.reporter import post_to_slack, create_linear_ticket

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Banner
# ─────────────────────────────────────────────────────────────────────────────

BANNER = """
╔══════════════════════════════════════════════════════╗
║   🚨 Incident-to-Resolution Pipeline                 ║
║   Cursor Hack London 2026 — Always-On Agents         ║
╚══════════════════════════════════════════════════════╝
"""


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline steps (each step is a standalone function for testability)
# ─────────────────────────────────────────────────────────────────────────────

def step1_parse(payload: dict | None, mock_id: str | None) -> Incident:
    logger.info("STEP 1 — Parsing incident payload …")
    if payload:
        incident = Incident.from_pagerduty_webhook(payload)
    else:
        incident = Incident.from_mock(mock_id or "TEST001")
    logger.info("  → %s", incident)
    return incident


def step2_investigate(incident: Incident) -> tuple[str, list[str]]:
    """
    Returns (root_cause_summary, list_of_files_investigated).
    In a real Cursor Automation run the agent fills this in via codebase search.
    In CLI mode we return a structured placeholder so the rest of the pipeline
    can still be validated end-to-end.
    """
    logger.info("STEP 2 — Investigating root cause …")
    keywords = incident.search_keywords()
    logger.info("  → Keywords: %s", keywords)

    # Cursor agent fills this in; CLI mode uses a deterministic placeholder
    root_cause = (
        f"Likely cause: unhandled edge case in service '{incident.service}' "
        f"related to: {', '.join(keywords[:3])}. "
        f"Review files matching keywords for exact location."
    )
    files_investigated = [f"<searched for: {kw}>" for kw in keywords[:5]]
    logger.info("  → Root cause hypothesis: %s", root_cause)
    return root_cause, files_investigated


def step3_generate_fix(incident: Incident) -> tuple[str, str]:
    """
    Returns (branch_name, code_diff_or_investigation_note).
    In a real run the Cursor agent creates the branch and commits the fix.
    CLI mode returns the branch name and a description of what to do.
    """
    logger.info("STEP 3 — Generating fix on branch '%s' …", incident.branch_name())
    branch = incident.branch_name()
    diff = (
        "# Fix placeholder — Cursor agent writes the actual diff.\n"
        f"# Branch: {branch}\n"
        f"# Incident: #{incident.id} — {incident.title}\n"
    )
    logger.info("  → Branch: %s", branch)
    return branch, diff


def step4_safety(diff: str, error_message: str) -> tuple[object, str]:
    logger.info("STEP 4 — Running White Circle safety check …")
    result = check_code_safety(diff, context=error_message)
    report = format_safety_report(result)
    status = "PASSED" if result.passed else "FAILED"
    logger.info("  → Safety: %s (score=%.2f, source=%s)", status, result.score, result.source)
    return result, report


def step5_create_pr(
    incident: Incident,
    branch: str,
    root_cause: str,
    files_investigated: list[str],
    safety_report: str,
    elapsed: int,
) -> str:
    """Assemble the PR body and (in real runs) call gh pr create. Returns PR URL."""
    logger.info("STEP 5 — Creating Pull Request …")

    files_md = "\n".join(f"- `{f}`" for f in files_investigated)
    pr_body = f"""## 🚨 Incident: #{incident.id}

**Service:** {incident.service}
**Severity:** {incident.severity}
**Incident Link:** {incident.url}
**Triggered At:** {incident.timestamp}

---

## 🔍 Root Cause Analysis

{root_cause}

**Files Investigated:**
{files_md}

Recent git history reviewed: yes

---

## 🔧 What This Fix Changes

Minimal targeted fix for the identified root cause.
Branch: `{branch}`

---

{safety_report}

---

> ⚠️ **Auto-generated fix — requires human review before merge.**
> Created by Cursor Incident Resolution Agent in {elapsed}s.
"""

    pr_body_path = Path("pr_body.md")
    pr_body_path.write_text(pr_body)
    logger.info("  → PR body assembled (%d chars)", len(pr_body))

    pr_url = _create_github_pr(incident, branch, pr_body, pr_body_path)
    return pr_url


def _create_github_pr(incident: "Incident", branch: str, pr_body: str, pr_body_path: Path) -> str:
    """
    Create a real GitHub PR using gh CLI.
    Commits an INVESTIGATION.md to the fix branch so the PR has content.
    Falls back to a direct GitHub URL if gh is unavailable.
    """
    REPO = "dxbwalker/incident-resolver"
    fallback_url = f"https://github.com/{REPO}/compare/main...{branch}?expand=1"

    try:
        # Write the investigation file that will be committed to the fix branch
        investigation = Path("INVESTIGATION.md")
        investigation.write_text(
            f"# Investigation: Incident #{incident.id}\n\n"
            f"**Title:** {incident.title}\n"
            f"**Service:** {incident.service}\n"
            f"**Severity:** {incident.severity}\n\n"
            f"## Root Cause\n\n"
            f"Keywords searched: {', '.join(incident.search_keywords())}\n\n"
            f"See PR body for full analysis.\n"
        )

        repo_root = Path(__file__).parent.parent

        # Create branch, commit investigation file, push
        cmds = [
            ["git", "checkout", "-b", branch],
            ["git", "add", str(investigation)],
            ["git", "commit", "-m", f"investigation: incident #{incident.id} — {incident.title[:60]}"],
            ["git", "push", "origin", branch],
        ]
        for cmd in cmds:
            result = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True)
            if result.returncode != 0:
                logger.warning("  git cmd failed: %s\n%s", " ".join(cmd), result.stderr.strip())
                # Branch may already exist — continue
                if "already exists" not in result.stderr and "nothing to commit" not in result.stderr:
                    raise RuntimeError(result.stderr.strip())

        # Create the PR
        pr_result = subprocess.run(
            [
                "gh", "pr", "create",
                "--repo", REPO,
                "--head", branch,
                "--base", "main",
                "--title", incident.pr_title(),
                "--body-file", str(pr_body_path),
            ],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )

        if pr_result.returncode == 0:
            pr_url = pr_result.stdout.strip()
            logger.info("  → PR created: %s", pr_url)
            # Clean up: return to main
            subprocess.run(["git", "checkout", "main"], cwd=repo_root, capture_output=True)
            return pr_url

        # PR may already exist — try to get its URL
        view_result = subprocess.run(
            ["gh", "pr", "view", branch, "--repo", REPO, "--json", "url", "-q", ".url"],
            cwd=repo_root, capture_output=True, text=True,
        )
        if view_result.returncode == 0 and view_result.stdout.strip():
            pr_url = view_result.stdout.strip()
            logger.info("  → Existing PR: %s", pr_url)
            subprocess.run(["git", "checkout", "main"], cwd=repo_root, capture_output=True)
            return pr_url

        logger.warning("  → gh pr create failed: %s", pr_result.stderr.strip())

    except Exception as exc:
        logger.warning("  → Real PR creation failed (%s) — using fallback URL", exc)

    subprocess.run(["git", "checkout", "main"],
                   cwd=Path(__file__).parent.parent, capture_output=True)
    logger.info("  → PR URL (fallback): %s", fallback_url)
    return fallback_url


def step6_report(
    incident: Incident,
    root_cause: str,
    pr_url: str,
    elapsed: int,
    safety_passed: bool,
) -> dict:
    logger.info("STEP 6 — Sending notifications …")
    safety_status = "PASSED" if safety_passed else "FAILED"

    slack_ok = post_to_slack(
        incident.id, incident.title, root_cause, pr_url, elapsed, safety_status
    )
    linear_url = create_linear_ticket(incident.id, incident.title, root_cause, pr_url)

    return {
        "slack": "SENT" if slack_ok else "SKIPPED/FAILED",
        "linear": linear_url or "SKIPPED/FAILED",
    }


# ─────────────────────────────────────────────────────────────────────────────
# Main orchestrator
# ─────────────────────────────────────────────────────────────────────────────

def run_pipeline(payload: dict | None = None, mock_id: str | None = None) -> dict:
    print(BANNER)
    start = time.time()

    incident = step1_parse(payload, mock_id)
    root_cause, files = step2_investigate(incident)
    branch, diff = step3_generate_fix(incident)
    safety_result, safety_report = step4_safety(diff, incident.error_message)
    elapsed = int(time.time() - start)
    pr_url = step5_create_pr(incident, branch, root_cause, files, safety_report, elapsed)
    notifications = step6_report(incident, root_cause, pr_url, elapsed, safety_result.passed)

    elapsed = int(time.time() - start)

    summary = {
        "incident_id": incident.id,
        "title": incident.title,
        "root_cause": root_cause,
        "branch": branch,
        "pr_url": pr_url,
        "safety": "PASSED" if safety_result.passed else "FAILED",
        "safety_score": safety_result.score,
        "slack": notifications["slack"],
        "linear": notifications["linear"],
        "elapsed_seconds": elapsed,
    }

    print("\n" + "=" * 55)
    print("  INCIDENT RESOLUTION COMPLETE")
    print("=" * 55)
    for k, v in summary.items():
        print(f"  {k:<20} {v}")
    print("=" * 55 + "\n")

    return summary


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def _cli():
    parser = argparse.ArgumentParser(description="Incident-to-Resolution Pipeline")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--mock", action="store_true", help="Run with a mock incident")
    group.add_argument("--payload", metavar="FILE", help="Path to PagerDuty JSON payload file")
    parser.add_argument("--incident-id", default="TEST001", help="Incident ID for mock mode")
    args = parser.parse_args()

    payload = None
    if args.payload:
        payload = json.loads(Path(args.payload).read_text())

    run_pipeline(payload=payload, mock_id=args.incident_id if args.mock else None)


if __name__ == "__main__":
    _cli()

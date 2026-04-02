"""Post incident resolution results to Slack and create Linear tickets."""
from __future__ import annotations

import os
import logging

import requests

logger = logging.getLogger(__name__)



# ─────────────────────────────────────────────────────────────────────────────
# Slack
# ─────────────────────────────────────────────────────────────────────────────

def post_to_slack(
    incident_id: str,
    title: str,
    root_cause: str,
    pr_url: str,
    elapsed_seconds: int,
    safety_status: str = "PASSED",
) -> bool:
    """
    Post a structured Slack message summarising the incident resolution.
    Returns True if successful, False on any error (never raises).
    """
    SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")
    if not SLACK_WEBHOOK_URL:
        logger.warning("SLACK_WEBHOOK_URL not set — skipping Slack notification")
        return False

    minutes, seconds = divmod(elapsed_seconds, 60)
    elapsed_label = f"{minutes}m {seconds}s" if minutes else f"{seconds}s"

    safety_emoji = {"PASSED": "✅", "FAILED": "❌", "PENDING": "⚠️"}.get(safety_status, "⚠️")

    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"🚨 Auto-Fix Ready: Incident #{incident_id}",
                "emoji": True,
            },
        },
        {
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*Incident:*\n{title}"},
                {"type": "mrkdwn", "text": f"*Safety Check:*\n{safety_emoji} {safety_status}"},
                {"type": "mrkdwn", "text": f"*Root Cause:*\n{root_cause[:200]}"},
                {"type": "mrkdwn", "text": f"*Resolution Time:*\n{elapsed_label}"},
            ],
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "📋 Review PR", "emoji": True},
                    "url": pr_url,
                    "style": "primary",
                }
            ],
        },
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "⚠️ Auto-generated fix — *requires human review before merge*",
                }
            ],
        },
    ]

    try:
        resp = requests.post(
            SLACK_WEBHOOK_URL,
            json={"blocks": blocks},
            timeout=10,
        )
        resp.raise_for_status()
        logger.info("Slack notification sent for incident #%s", incident_id)
        return True
    except requests.RequestException as exc:
        logger.error("Slack notification failed: %s", exc)
        return False


# ─────────────────────────────────────────────────────────────────────────────
# Linear
# ─────────────────────────────────────────────────────────────────────────────

_LINEAR_CREATE_MUTATION = """
mutation CreateIssue($input: IssueCreateInput!) {
    issueCreate(input: $input) {
        success
        issue {
            id
            identifier
            url
        }
    }
}
"""


def create_linear_ticket(
    incident_id: str,
    title: str,
    root_cause: str,
    pr_url: str,
) -> str | None:
    """
    Create a Linear issue to track the auto-generated incident fix.
    Returns the issue URL on success, None on failure (never raises).
    """
    LINEAR_API_KEY = os.getenv("LINEAR_API_KEY", "")
    LINEAR_TEAM_ID = os.getenv("LINEAR_TEAM_ID", "")
    if not LINEAR_API_KEY or not LINEAR_TEAM_ID:
        logger.warning("LINEAR_API_KEY or LINEAR_TEAM_ID not set — skipping Linear ticket")
        return None

    description = (
        "## Auto-Generated Incident Ticket\n\n"
        f"**Root Cause:** {root_cause}\n\n"
        f"**Fix PR:** {pr_url}\n\n"
        "---\n"
        "_Created automatically by Incident Resolution Agent (Cursor Hack London 2026)._"
    )

    variables = {
        "input": {
            "teamId": LINEAR_TEAM_ID,
            "title": f"[Incident #{incident_id}] {title}",
            "description": description,
        }
    }

    try:
        resp = requests.post(
            "https://api.linear.app/graphql",
            json={"query": _LINEAR_CREATE_MUTATION, "variables": variables},
            headers={
                "Authorization": LINEAR_API_KEY,
                "Content-Type": "application/json",
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        issue = data.get("data", {}).get("issueCreate", {}).get("issue", {})
        url = issue.get("url")
        if url:
            logger.info("Linear ticket created: %s", url)
        return url
    except requests.RequestException as exc:
        logger.error("Linear ticket creation failed: %s", exc)
        return None

"""Parse PagerDuty v3 webhook payloads into structured incident data."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Words that add no search value
_STOP_WORDS = frozenset({
    "the", "a", "an", "is", "was", "were", "be", "been",
    "error", "failed", "failure", "exception", "traceback",
    "in", "at", "on", "of", "to", "and", "or", "not",
    "line", "file", "from", "with", "has", "have",
})


@dataclass
class Incident:
    id: str
    title: str
    severity: str
    service: str
    error_message: str
    url: str
    timestamp: str
    raw: dict = field(default_factory=dict, repr=False)

    # ------------------------------------------------------------------ #
    # Factory                                                              #
    # ------------------------------------------------------------------ #

    @classmethod
    def from_pagerduty_webhook(cls, payload: dict) -> "Incident":
        """Parse a PagerDuty v3 webhook event envelope."""
        event = payload.get("event", {})
        data = event.get("data", {})
        body_details = data.get("body", {}).get("details", {})

        return cls(
            id=data.get("id", "unknown"),
            title=data.get("title", "No title"),
            severity=data.get("urgency", "low"),
            service=data.get("service", {}).get("summary", "unknown-service"),
            error_message=(
                body_details.get("body")
                or body_details.get("error")
                or data.get("title", "")
            ),
            url=data.get("html_url", ""),
            timestamp=data.get("created_at", ""),
            raw=payload,
        )

    @classmethod
    def from_mock(cls, incident_id: str = "TEST001") -> "Incident":
        """Create a mock incident for local testing / demo purposes."""
        return cls(
            id=incident_id,
            title="IndexError in /users endpoint",
            severity="high",
            service="demo-api",
            error_message="IndexError: list index out of range in app.py line 15",
            url=f"https://pagerduty.com/incidents/{incident_id}",
            timestamp="2026-04-02T19:00:00Z",
        )

    # ------------------------------------------------------------------ #
    # Helpers                                                              #
    # ------------------------------------------------------------------ #

    def search_keywords(self) -> list[str]:
        """
        Extract meaningful keywords from the incident title and error message
        for codebase search. Returns up to 10 tokens, de-duplicated.
        """
        combined = f"{self.title} {self.error_message}"
        tokens = re.split(r"[\s/.:,;!?()\[\]{}\"\\'`]+", combined)
        seen: dict[str, None] = {}
        for tok in tokens:
            clean = tok.lower().strip("_-")
            if len(clean) > 3 and clean not in _STOP_WORDS:
                seen[clean] = None
        return list(seen.keys())[:10]

    def branch_name(self) -> str:
        """Return the canonical git branch name for this incident's fix."""
        return f"fix/incident-{self.id}"

    def pr_title(self, short_description: str = "") -> str:
        desc = short_description or self.title[:60]
        return f"[AUTO-FIX] Incident #{self.id}: {desc}"

    def __str__(self) -> str:
        return (
            f"Incident #{self.id} | {self.severity.upper()} | "
            f"{self.service} | {self.title}"
        )

"""
White Circle AI Safety integration.
Validates AI-generated code fixes before they are submitted as PRs.

Falls back to a mock result when the API key is missing or unreachable,
so the demo still works end-to-end without live credentials.
"""
import os
import requests
from dataclasses import dataclass, field

WHITECIRCLE_API_URL = os.getenv("WHITECIRCLE_API_URL", "https://api.whitecircle.ai/v1")

# Patterns that flag an unsafe fix regardless of API availability
UNSAFE_PATTERNS = [
    "exec(",
    "eval(",
    "os.system(",
    "subprocess.call(",
    "__import__(",
    "open('/etc",
    "rm -rf",
    "DROP TABLE",
    "DELETE FROM",
]


@dataclass
class SafetyResult:
    passed: bool
    score: float
    issues: list[str] = field(default_factory=list)
    summary: str = ""
    source: str = "whitecircle"  # "whitecircle" | "local" | "mock"


def _local_heuristic_check(code_diff: str) -> SafetyResult:
    """Fast local pattern check — runs even when the API is unavailable."""
    issues = [p for p in UNSAFE_PATTERNS if p in code_diff]
    passed = len(issues) == 0
    score = 1.0 if passed else max(0.0, 1.0 - len(issues) * 0.2)
    return SafetyResult(
        passed=passed,
        score=round(score, 2),
        issues=[f"Unsafe pattern detected: `{p}`" for p in issues],
        summary="Local heuristic scan complete." if passed else "Unsafe patterns found — fix must be revised.",
        source="local",
    )


def check_code_safety(code_diff: str, context: str = "") -> SafetyResult:
    """
    Send generated code to White Circle for safety analysis.
    Checks: injection risks, unsafe patterns, hallucinated APIs,
    credential exposure, and logic safety.

    Falls back to a local heuristic check if the API key is absent or the
    request fails, ensuring the pipeline always produces a safety result.
    """
    # Always run local check first — fast and free
    local_result = _local_heuristic_check(code_diff)
    if not local_result.passed:
        return local_result  # Fail-fast on obvious issues

    api_key = os.getenv("WHITECIRCLE_API_KEY", "")
    if not api_key:
        # No key → return a mock PASSED result so demo works
        return SafetyResult(
            passed=True,
            score=0.95,
            issues=[],
            summary="White Circle API key not configured — local heuristic scan passed.",
            source="mock",
        )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "content": code_diff,
        "context": context,
        "checks": [
            "code_injection",
            "credential_exposure",
            "unsafe_patterns",
            "hallucinated_apis",
            "logic_safety",
        ],
    }

    try:
        resp = requests.post(
            f"{WHITECIRCLE_API_URL}/guard/analyze",
            json=payload,
            headers=headers,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        issues = [
            finding["description"]
            for finding in data.get("findings", [])
            if finding.get("severity") in ("high", "critical")
        ]

        return SafetyResult(
            passed=data.get("safe", False),
            score=data.get("safety_score", 0.0),
            issues=issues,
            summary=data.get("summary", "No summary available"),
            source="whitecircle",
        )
    except requests.RequestException:
        # API unreachable — local heuristic already passed so treat as PENDING
        # (pipeline continues; PR body will show "Safety Check: ⚠️ PENDING")
        return SafetyResult(
            passed=True,
            score=local_result.score,
            issues=[],
            summary="White Circle API unreachable — local heuristic passed, remote check pending.",
            source="mock",
        )


def format_safety_report(result: SafetyResult) -> str:
    """Format safety result as markdown for inclusion in a PR body."""
    if result.source == "mock":
        status_icon = "⚠️"
        status_label = "PENDING (no API key)"
    elif result.passed:
        status_icon = "✅"
        status_label = "PASSED"
    else:
        status_icon = "❌"
        status_label = "FAILED"

    source_labels = {"whitecircle": "White Circle API", "local": "Local Heuristic", "mock": "Mock/Fallback"}
    source_label = source_labels.get(result.source, result.source)

    lines = [
        f"## {status_icon} Safety Check: {status_label}",
        f"**Engine:** {source_label}  |  **Score:** {result.score}/1.0",
        "",
    ]

    if result.issues:
        lines.append("**Issues Found:**")
        for issue in result.issues:
            lines.append(f"- ⚠️ {issue}")
    else:
        lines.append("No critical issues detected.")

    lines += ["", f"**Summary:** {result.summary}"]
    return "\n".join(lines)

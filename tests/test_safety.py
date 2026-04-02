"""Tests for the White Circle safety check module."""
import pytest
import requests as _requests
from unittest.mock import patch, MagicMock

from src.safety_check import (
    SafetyResult,
    check_code_safety,
    format_safety_report,
    _local_heuristic_check,
)


class TestLocalHeuristicCheck:
    def test_clean_code_passes(self):
        clean_diff = "def get_user(user_id):\n    if user_id < len(users):\n        return users[user_id]\n    return None"
        result = _local_heuristic_check(clean_diff)
        assert result.passed is True
        assert result.score == 1.0
        assert result.issues == []
        assert result.source == "local"

    def test_eval_detected(self):
        unsafe_diff = "result = eval(user_input)"
        result = _local_heuristic_check(unsafe_diff)
        assert result.passed is False
        assert any("eval(" in issue for issue in result.issues)

    def test_exec_detected(self):
        unsafe_diff = "exec('rm -rf /')"
        result = _local_heuristic_check(unsafe_diff)
        assert result.passed is False

    def test_rm_rf_detected(self):
        result = _local_heuristic_check("os.system('rm -rf /tmp')")
        assert result.passed is False

    def test_score_decreases_per_issue(self):
        diff = "eval(x); exec(y)"
        result = _local_heuristic_check(diff)
        assert result.score < 1.0


class TestCheckCodeSafety:
    def test_no_api_key_returns_mock_pass_for_clean_code(self, monkeypatch):
        monkeypatch.setenv("WHITECIRCLE_API_KEY", "")
        result = check_code_safety("x = 1 + 1")
        assert result.passed is True
        assert result.source == "mock"

    def test_unsafe_patterns_caught_before_api_call(self, monkeypatch):
        monkeypatch.setenv("WHITECIRCLE_API_KEY", "fake-key")
        with patch("src.safety_check.requests.post") as mock_post:
            result = check_code_safety("eval(dangerous)")
            mock_post.assert_not_called()
        assert result.passed is False
        assert result.source == "local"

    def test_api_error_degrades_to_pending(self, monkeypatch):
        """When API is unreachable the pipeline must NOT block — it degrades gracefully."""
        monkeypatch.setenv("WHITECIRCLE_API_KEY", "fake-key")
        with patch("src.safety_check.requests.post") as mock_post:
            mock_post.side_effect = _requests.RequestException("Connection refused")
            result = check_code_safety("x = safe_function()")
        assert result.passed is True          # pipeline continues
        assert result.source == "mock"        # flagged as pending/fallback
        assert "unreachable" in result.summary.lower()

    def test_api_success_returns_result(self, monkeypatch):
        monkeypatch.setenv("WHITECIRCLE_API_KEY", "fake-key")
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "safe": True,
            "safety_score": 0.98,
            "findings": [],
            "summary": "All checks passed",
        }
        mock_resp.raise_for_status.return_value = None

        with patch("src.safety_check.requests.post", return_value=mock_resp):
            result = check_code_safety("x = 1")

        assert result.passed is True
        assert result.score == 0.98
        assert result.source == "whitecircle"


class TestFormatSafetyReport:
    def test_passed_report_contains_checkmark(self):
        result = SafetyResult(passed=True, score=0.97, issues=[], summary="Clean", source="whitecircle")
        report = format_safety_report(result)
        assert "✅" in report
        assert "PASSED" in report
        assert "0.97" in report

    def test_failed_report_contains_issues(self):
        result = SafetyResult(
            passed=False,
            score=0.3,
            issues=["Unsafe pattern: eval("],
            summary="Issues found",
            source="local",
        )
        report = format_safety_report(result)
        assert "❌" in report
        assert "FAILED" in report
        assert "eval(" in report

    def test_mock_report_shows_pending(self):
        result = SafetyResult(passed=True, score=0.95, issues=[], summary="Mock", source="mock")
        report = format_safety_report(result)
        assert "PENDING" in report
        assert "⚠️" in report

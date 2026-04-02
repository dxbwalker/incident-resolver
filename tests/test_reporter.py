"""Tests for the Slack + Linear reporter module."""
import pytest
import requests
from unittest.mock import patch, MagicMock

from src.reporter import post_to_slack, create_linear_ticket


class TestPostToSlack:
    def test_skips_when_no_webhook_url(self, monkeypatch):
        monkeypatch.setenv("SLACK_WEBHOOK_URL", "")
        result = post_to_slack("INC1", "Test", "root cause", "http://pr", 45)
        assert result is False

    def test_returns_true_on_success(self, monkeypatch):
        monkeypatch.setenv("SLACK_WEBHOOK_URL", "https://hooks.slack.com/test")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status.return_value = None

        with patch("src.reporter.requests.post", return_value=mock_resp):
            result = post_to_slack("INC1", "Test title", "root cause", "http://pr", 90, "PASSED")

        assert result is True

    def test_returns_false_on_network_error(self, monkeypatch):
        monkeypatch.setenv("SLACK_WEBHOOK_URL", "https://hooks.slack.com/test")
        with patch("src.reporter.requests.post", side_effect=requests.RequestException("timeout")):
            result = post_to_slack("INC1", "Test", "root cause", "http://pr", 30)
        assert result is False

    def test_elapsed_format_minutes_and_seconds(self, monkeypatch):
        """Ensure elapsed_seconds is correctly formatted in the blocks."""
        monkeypatch.setenv("SLACK_WEBHOOK_URL", "https://hooks.slack.com/test")
        captured_payload = {}
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None

        def capture_post(url, json, **kwargs):
            captured_payload.update(json)
            return mock_resp

        with patch("src.reporter.requests.post", side_effect=capture_post):
            post_to_slack("INC1", "Title", "cause", "http://pr", 125)

        # 125s = 2m 5s
        blocks_text = str(captured_payload)
        assert "2m 5s" in blocks_text


class TestCreateLinearTicket:
    def test_skips_when_no_credentials(self, monkeypatch):
        monkeypatch.setenv("LINEAR_API_KEY", "")
        monkeypatch.setenv("LINEAR_TEAM_ID", "")
        result = create_linear_ticket("INC1", "Test", "cause", "http://pr")
        assert result is None

    def test_returns_url_on_success(self, monkeypatch):
        monkeypatch.setenv("LINEAR_API_KEY", "lin_api_test")
        monkeypatch.setenv("LINEAR_TEAM_ID", "team-123")

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            "data": {
                "issueCreate": {
                    "success": True,
                    "issue": {
                        "id": "abc-1",
                        "identifier": "ENG-42",
                        "url": "https://linear.app/team/issue/ENG-42",
                    },
                }
            }
        }

        with patch("src.reporter.requests.post", return_value=mock_resp):
            url = create_linear_ticket("INC1", "Test title", "root cause", "http://pr")

        assert url == "https://linear.app/team/issue/ENG-42"

    def test_returns_none_on_api_error(self, monkeypatch):
        monkeypatch.setenv("LINEAR_API_KEY", "lin_api_test")
        monkeypatch.setenv("LINEAR_TEAM_ID", "team-123")
        with patch("src.reporter.requests.post", side_effect=requests.RequestException("timeout")):
            result = create_linear_ticket("INC1", "Test", "cause", "http://pr")
        assert result is None

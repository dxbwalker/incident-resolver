"""Tests for the PagerDuty incident parser."""
import pytest
from src.incident import Incident


SAMPLE_WEBHOOK = {
    "event": {
        "data": {
            "id": "INC-999",
            "title": "NullPointerException in checkout service",
            "urgency": "high",
            "service": {"summary": "checkout-api"},
            "body": {
                "details": {
                    "body": "java.lang.NullPointerException at CheckoutService.java:42"
                }
            },
            "html_url": "https://pagerduty.com/incidents/INC-999",
            "created_at": "2026-04-02T19:30:00Z",
        }
    }
}


class TestIncidentParsing:
    def test_from_pagerduty_webhook_basic_fields(self):
        inc = Incident.from_pagerduty_webhook(SAMPLE_WEBHOOK)
        assert inc.id == "INC-999"
        assert inc.title == "NullPointerException in checkout service"
        assert inc.severity == "high"
        assert inc.service == "checkout-api"
        assert "NullPointerException" in inc.error_message
        assert inc.url == "https://pagerduty.com/incidents/INC-999"

    def test_missing_fields_use_defaults(self):
        inc = Incident.from_pagerduty_webhook({})
        assert inc.id == "unknown"
        assert inc.service == "unknown-service"

    def test_from_mock(self):
        inc = Incident.from_mock("DEMO001")
        assert inc.id == "DEMO001"
        assert inc.severity == "high"
        assert inc.service == "demo-api"


class TestSearchKeywords:
    def test_returns_relevant_keywords(self):
        inc = Incident.from_pagerduty_webhook(SAMPLE_WEBHOOK)
        keywords = inc.search_keywords()
        assert len(keywords) > 0
        assert all(len(k) > 3 for k in keywords)

    def test_excludes_stop_words(self):
        inc = Incident.from_mock()
        keywords = inc.search_keywords()
        stop_words = {"error", "the", "failed", "in", "at"}
        for kw in keywords:
            assert kw not in stop_words

    def test_max_ten_keywords(self):
        inc = Incident.from_mock()
        assert len(inc.search_keywords()) <= 10

    def test_no_duplicates(self):
        inc = Incident.from_mock()
        kws = inc.search_keywords()
        assert len(kws) == len(set(kws))


class TestHelpers:
    def test_branch_name_format(self):
        inc = Incident.from_mock("ABC123")
        assert inc.branch_name() == "fix/incident-ABC123"

    def test_pr_title_contains_incident_id(self):
        inc = Incident.from_mock("X42")
        title = inc.pr_title("null pointer in checkout")
        assert "[AUTO-FIX]" in title
        assert "#X42" in title

    def test_str_representation(self):
        inc = Incident.from_mock("T1")
        s = str(inc)
        assert "T1" in s
        assert "demo-api" in s

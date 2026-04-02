#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# trigger_demo.sh — Fire a demo incident at the local webhook server
# Cursor Hack London 2026 | Incident-to-Resolution Pipeline
#
# Usage:
#   ./trigger_demo.sh                      # fires TEST001 at localhost:8080
#   ./trigger_demo.sh TEST002              # custom incident ID
#   ./trigger_demo.sh TEST001 9000         # custom port
# ─────────────────────────────────────────────────────────────────────────────

INCIDENT_ID="${1:-TEST001}"
PORT="${2:-8080}"
URL="http://localhost:${PORT}/incident"

PAYLOAD=$(cat <<EOF
{
  "event": {
    "data": {
      "id": "${INCIDENT_ID}",
      "title": "IndexError in /users endpoint",
      "urgency": "high",
      "service": { "summary": "demo-api" },
      "body": {
        "details": {
          "body": "IndexError: list index out of range in app.py line 15 — GET /users/5 returned 500"
        }
      },
      "html_url": "https://pagerduty.com/incidents/${INCIDENT_ID}",
      "created_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    }
  }
}
EOF
)

echo ""
echo "🚨 Firing incident ${INCIDENT_ID} → ${URL}"
echo "──────────────────────────────────────────"

RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" \
  -X POST "${URL}" \
  -H "Content-Type: application/json" \
  -d "${PAYLOAD}")

HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS:" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | grep -v "HTTP_STATUS:")

if [ "$HTTP_STATUS" = "202" ]; then
  echo "✅ Accepted (HTTP 202)"
  echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
  echo ""
  echo "📺 Watch the terminal running webhook_server.py for live pipeline output"
  echo "📋 Results: curl http://localhost:${PORT}/results"
else
  echo "❌ Failed (HTTP ${HTTP_STATUS})"
  echo "$BODY"
  echo ""
  echo "Is the server running? Start it with:"
  echo "  source .venv/bin/activate && python -m src.webhook_server"
fi
echo ""

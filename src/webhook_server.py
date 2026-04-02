"""
Incident Resolution — Webhook Server
Cursor Hack London 2026 | Always-On Agents Track

A lightweight Flask server that receives an incident payload (directly or
from a PagerDuty-shaped POST) and runs the full 6-step resolution pipeline.

No PagerDuty account required — trigger with a plain curl command.

Usage:
    python -m src.webhook_server          # starts on port 8080
    python -m src.webhook_server --port 9000

Trigger (from another terminal):
    curl -X POST http://localhost:8080/incident \
         -H "Content-Type: application/json" \
         -d @tests/fixtures/sample_incident.json
"""
from __future__ import annotations

import argparse
import logging
import threading
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from dotenv import load_dotenv

load_dotenv()

from src.main import run_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
_results: list[dict] = []   # in-memory log of all resolved incidents


# ─────────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/")
def index():
    """Health check + quick status page."""
    return jsonify({
        "service": "Incident-to-Resolution Pipeline",
        "status": "running",
        "resolved_count": len(_results),
        "last_resolved": _results[-1] if _results else None,
        "endpoints": {
            "POST /incident": "Trigger resolution pipeline with a JSON payload",
            "GET  /results":  "List all resolved incidents",
            "GET  /health":   "Liveness probe",
        },
    })


@app.get("/health")
def health():
    return jsonify({"status": "ok", "ts": datetime.now(timezone.utc).isoformat()})


@app.post("/incident")
def receive_incident():
    """
    Accept an incident payload and run the full resolution pipeline.

    Accepts two formats:
      1. PagerDuty v3 webhook envelope  { "event": { "data": { ... } } }
      2. Flat incident object            { "id": "...", "title": "...", ... }
    """
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "Request body must be valid JSON"}), 400

    # Normalise flat format → PagerDuty envelope so the parser handles both
    if "event" not in payload and "id" in payload:
        payload = {
            "event": {
                "data": {
                    "id":       payload.get("id", "UNKNOWN"),
                    "title":    payload.get("title", "No title"),
                    "urgency":  payload.get("urgency", payload.get("severity", "high")),
                    "service":  {"summary": payload.get("service", "unknown-service")},
                    "body":     {"details": {"body": payload.get("error_message", payload.get("title", ""))}},
                    "html_url": payload.get("url", ""),
                    "created_at": payload.get("timestamp", datetime.now(timezone.utc).isoformat()),
                }
            }
        }

    logger.info("Received incident payload — starting pipeline in background thread")

    # Run in a background thread so the HTTP response returns immediately
    # (mirrors how a real Cursor Automation runs asynchronously)
    def _run():
        result = run_pipeline(payload=payload)
        _results.append(result)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()

    incident_id = (
        payload.get("event", {}).get("data", {}).get("id")
        or payload.get("id", "unknown")
    )

    return jsonify({
        "status": "accepted",
        "incident_id": incident_id,
        "message": "Pipeline started — check terminal for live progress",
        "results_url": "/results",
    }), 202


@app.get("/results")
def results():
    """Return all resolved incidents so far."""
    return jsonify({"count": len(_results), "incidents": _results})


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

def _cli():
    parser = argparse.ArgumentParser(description="Incident Resolution Webhook Server")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="0.0.0.0")
    args = parser.parse_args()

    print(f"""
╔══════════════════════════════════════════════════════╗
║   🚨 Incident-to-Resolution Pipeline                 ║
║   Webhook Server — Cursor Hack London 2026           ║
╠══════════════════════════════════════════════════════╣
║   POST http://localhost:{args.port}/incident           ║
║   GET  http://localhost:{args.port}/results            ║
╚══════════════════════════════════════════════════════╝

  Trigger with:
  curl -X POST http://localhost:{args.port}/incident \\
       -H "Content-Type: application/json" \\
       -d @tests/fixtures/sample_incident.json
""")
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    _cli()

"""
Demo Flask app — intentionally buggy for the live hackathon demo.

The /users/<id> endpoint crashes with IndexError because it passes the
user_id directly as a list index with no bounds check.

The Cursor agent will investigate this app when the PagerDuty incident
"IndexError in /users endpoint" fires, identify the bug here, and
generate a fix branch (fix/incident-TEST001).
"""
from flask import Flask, jsonify

app = Flask(__name__)

users = [
    {"id": 1, "name": "Alice"},
    {"id": 2, "name": "Bob"},
]


@app.route("/users/<int:user_id>")
def get_user(user_id):
    # BUG: no bounds check — crashes with IndexError when user_id >= len(users)
    # e.g. GET /users/5 → IndexError: list index out of range
    return jsonify(users[user_id])


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)

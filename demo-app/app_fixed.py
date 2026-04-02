"""
Fixed version of app.py — what the Cursor agent should generate.
Shown ONLY during demo to illustrate what a successful auto-fix looks like.
"""
from flask import Flask, jsonify

app = Flask(__name__)

users = [
    {"id": 1, "name": "Alice"},
    {"id": 2, "name": "Bob"},
]


@app.route("/users/<int:user_id>")
def get_user(user_id):
    # FIX: search by id field instead of using raw index
    user = next((u for u in users if u["id"] == user_id), None)
    if user is None:
        return jsonify({"error": f"User {user_id} not found"}), 404
    return jsonify(user)


@app.route("/health")
def health():
    return jsonify({"status": "ok"})

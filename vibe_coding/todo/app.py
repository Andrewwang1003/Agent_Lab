"""A simple to-do list website bu ilt with Flask.

Run it with:  python vibe_coding/todo/app.py
Then open:    http://127.0.0.1:5001
"""

import json
import uuid
from datetime import datetime
from pathlib import Path

from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

# Tasks are saved in a JSON file next to this script.
DATA_FILE = Path(__file__).parent / "tasks.json"


def load_tasks():
    """Read all tasks from the JSON file (empty list if it doesn't exist yet)."""
    if not DATA_FILE.exists():
        return []
    try:
        return json.loads(DATA_FILE.read_text())
    except json.JSONDecodeError:
        return []


def save_tasks(tasks):
    """Write all tasks back to the JSON file."""
    DATA_FILE.write_text(json.dumps(tasks, indent=2))


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


@app.template_filter("md")
def format_month_day(iso_string):
    """Turn '2026-12-06T14:03:00' into '12/06' for display."""
    return datetime.fromisoformat(iso_string).strftime("%m/%d")


@app.route("/")
def index():
    tasks = load_tasks()
    active = sorted(
        (t for t in tasks if not t["completed_at"]),
        key=lambda t: t["created_at"],
        reverse=True,  # newest tasks first
    )
    completed = sorted(
        (t for t in tasks if t["completed_at"]),
        key=lambda t: t["completed_at"],
        reverse=True,  # most recently completed first
    )
    today = datetime.now().strftime("%A, %m/%d/%Y")
    return render_template("index.html", active=active, completed=completed, today=today)


@app.route("/add", methods=["POST"])
def add_task():
    text = request.form.get("text", "").strip()
    if text:
        tasks = load_tasks()
        tasks.append(
            {
                "id": uuid.uuid4().hex,
                "text": text,
                "created_at": now_iso(),
                "completed_at": None,
            }
        )
        save_tasks(tasks)
    return redirect(url_for("index"))


@app.route("/toggle/<task_id>", methods=["POST"])
def toggle_task(task_id):
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["completed_at"] = None if task["completed_at"] else now_iso()
            break
    save_tasks(tasks)
    return redirect(url_for("index"))


@app.route("/delete/<task_id>", methods=["POST"])
def delete_task(task_id):
    tasks = [t for t in load_tasks() if t["id"] != task_id]
    save_tasks(tasks)
    return redirect(url_for("index"))


if __name__ == "__main__":
    # Port 5000 is taken by macOS AirPlay Receiver, so use 5001.
    app.run(debug=True, port=5001)

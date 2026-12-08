"""Tests for the Flask to-do app.

Run from the project root with:  pytest vibe_coding/todo -v

Every test uses a temporary tasks file, so the real tasks.json is never touched.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import app as todo  # noqa: E402

REAL_DATA_FILE = Path(__file__).parent / "tasks.json"


@pytest.fixture
def data_file(tmp_path, monkeypatch):
    path = tmp_path / "tasks.json"
    monkeypatch.setattr(todo, "DATA_FILE", path)
    return path


@pytest.fixture
def client(data_file):
    todo.app.config["TESTING"] = True
    with todo.app.test_client() as c:
        yield c


def read_tasks(path):
    return json.loads(path.read_text())


def write_tasks(path, tasks):
    path.write_text(json.dumps(tasks))


def make_task(id, text, created_at, completed_at=None):
    return {"id": id, "text": text, "created_at": created_at, "completed_at": completed_at}


def test_fixture_does_not_point_at_real_file(data_file):
    assert todo.DATA_FILE == data_file
    assert todo.DATA_FILE != REAL_DATA_FILE


def test_index_empty_state(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Nothing to do. Add a task above." in body
    assert "Completed</h2>" not in body


def test_theme_toggle_button_present(client):
    body = client.get("/").get_data(as_text=True)
    assert 'id="theme-toggle"' in body


def test_add_task(client, data_file):
    resp = client.post("/add", data={"text": "  Buy milk  "})
    assert resp.status_code == 302
    tasks = read_tasks(data_file)
    assert len(tasks) == 1
    task = tasks[0]
    assert task["text"] == "Buy milk"
    assert task["id"]
    assert task["created_at"]
    assert task["completed_at"] is None

    body = client.get("/").get_data(as_text=True)
    assert "Buy milk" in body
    assert todo.format_month_day(task["created_at"]) in body
    assert "Nothing to do" not in body


@pytest.mark.parametrize("text", ["", "   ", "\t\n "])
def test_blank_add_ignored(client, data_file, text):
    resp = client.post("/add", data={"text": text})
    assert resp.status_code == 302
    assert not data_file.exists() or read_tasks(data_file) == []


def test_add_missing_field_ignored(client, data_file):
    resp = client.post("/add", data={})
    assert resp.status_code == 302
    assert not data_file.exists()


def test_html_in_task_text_is_escaped(client):
    client.post("/add", data={"text": "<script>alert(1)</script>"})
    body = client.get("/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body


def test_toggle_completes_and_uncompletes(client, data_file):
    client.post("/add", data={"text": "Walk dog"})
    task_id = read_tasks(data_file)[0]["id"]

    resp = client.post(f"/toggle/{task_id}")
    assert resp.status_code == 302
    task = read_tasks(data_file)[0]
    assert task["completed_at"] is not None
    body = client.get("/").get_data(as_text=True)
    assert "Completed</h2>" in body
    assert f"Done {todo.format_month_day(task['completed_at'])}" in body

    client.post(f"/toggle/{task_id}")
    assert read_tasks(data_file)[0]["completed_at"] is None
    body = client.get("/").get_data(as_text=True)
    assert "Completed</h2>" not in body


def test_completed_ordering_most_recent_first(client, data_file):
    write_tasks(
        data_file,
        [
            make_task("a", "Done first", "2026-01-01T09:00:00", "2026-01-02T09:00:00"),
            make_task("b", "Done last", "2026-01-01T10:00:00", "2026-01-05T09:00:00"),
            make_task("c", "Done middle", "2026-01-01T11:00:00", "2026-01-03T09:00:00"),
        ],
    )
    body = client.get("/").get_data(as_text=True)
    completed_section = body.split("Completed</h2>", 1)[1]
    positions = [completed_section.index(t) for t in ("Done last", "Done middle", "Done first")]
    assert positions == sorted(positions)
    assert "Done 01/05" in completed_section


def test_active_ordering_newest_first(client, data_file):
    write_tasks(
        data_file,
        [
            make_task("a", "Oldest", "2026-01-01T09:00:00"),
            make_task("b", "Newest", "2026-03-01T09:00:00"),
            make_task("c", "Middle", "2026-02-01T09:00:00"),
        ],
    )
    body = client.get("/").get_data(as_text=True)
    positions = [body.index(t) for t in ("Newest", "Middle", "Oldest")]
    assert positions == sorted(positions)


def test_delete_removes_task(client, data_file):
    client.post("/add", data={"text": "Keep me"})
    client.post("/add", data={"text": "Delete me"})
    tasks = read_tasks(data_file)
    doomed = next(t for t in tasks if t["text"] == "Delete me")

    resp = client.post(f"/delete/{doomed['id']}")
    assert resp.status_code == 302
    remaining = read_tasks(data_file)
    assert [t["text"] for t in remaining] == ["Keep me"]
    assert "Delete me" not in client.get("/").get_data(as_text=True)


def test_toggle_unknown_id_redirects(client, data_file):
    write_tasks(data_file, [make_task("a", "Only task", "2026-01-01T09:00:00")])
    resp = client.post("/toggle/does-not-exist")
    assert resp.status_code == 302
    assert read_tasks(data_file)[0]["completed_at"] is None


def test_delete_unknown_id_redirects(client, data_file):
    write_tasks(data_file, [make_task("a", "Only task", "2026-01-01T09:00:00")])
    resp = client.post("/delete/does-not-exist")
    assert resp.status_code == 302
    assert len(read_tasks(data_file)) == 1


@pytest.mark.parametrize(
    "url, data",
    [("/add", {"text": "x"}), ("/toggle/x", None), ("/delete/x", None)],
)
def test_posts_redirect_to_index(client, url, data):
    resp = client.post(url, data=data)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")


def test_load_tasks_missing_file_returns_empty(data_file):
    assert not data_file.exists()
    assert todo.load_tasks() == []


def test_load_tasks_corrupt_json_returns_empty(data_file):
    data_file.write_text("{not valid json")
    assert todo.load_tasks() == []


def test_save_then_load_round_trip(data_file):
    tasks = [make_task("a", "Thing", "2026-01-01T09:00:00")]
    todo.save_tasks(tasks)
    assert todo.load_tasks() == tasks


@pytest.mark.parametrize(
    "iso, expected",
    [
        ("2026-12-06T14:03:00", "12/06"),
        ("2026-01-09T00:00:00", "01/09"),
        ("2025-07-04", "07/04"),
    ],
)
def test_md_filter(iso, expected):
    assert todo.format_month_day(iso) == expected
    assert todo.app.jinja_env.filters["md"](iso) == expected

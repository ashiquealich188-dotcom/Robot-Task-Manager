"""Robot Task Manager: a small REST API and web dashboard (standard library only)."""
import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STATUSES = ("queued", "running", "done", "failed")
# Which status changes are allowed.
TRANSITIONS = {
    "queued": {"running", "failed"},
    "running": {"done", "failed"},
    "done": set(),
    "failed": {"queued"},
}
INDEX = Path(__file__).with_name("index.html")


class ApiError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class TaskStore:
    def __init__(self, path="tasks.db"):
        self.path = path
        self._run(
            """CREATE TABLE IF NOT EXISTS tasks (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 robot TEXT NOT NULL,
                 action TEXT NOT NULL,
                 priority INTEGER NOT NULL DEFAULT 3,
                 status TEXT NOT NULL DEFAULT 'queued')"""
        )

    def _run(self, sql, params=()):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            with db:
                cur = db.execute(sql, params)
                return [dict(r) for r in cur.fetchall()], cur.lastrowid

    def list(self):
        return self._run("SELECT * FROM tasks ORDER BY priority, id")[0]

    def get(self, task_id):
        rows = self._run("SELECT * FROM tasks WHERE id = ?", (task_id,))[0]
        if not rows:
            raise ApiError(404, "task not found")
        return rows[0]

    def create(self, data):
        robot, action = data.get("robot"), data.get("action")
        priority = data.get("priority", 3)
        for name, value in (("robot", robot), ("action", action)):
            if not isinstance(value, str) or not value.strip():
                raise ApiError(400, f"'{name}' is required")
        if type(priority) is not int or not 1 <= priority <= 5:
            raise ApiError(400, "'priority' must be an integer from 1 to 5")
        _, new_id = self._run(
            "INSERT INTO tasks (robot, action, priority) VALUES (?, ?, ?)",
            (robot.strip(), action.strip(), priority),
        )
        return self.get(new_id)

    def set_status(self, task_id, status):
        current = self.get(task_id)["status"]
        if status not in STATUSES:
            raise ApiError(400, "unknown status")
        if status not in TRANSITIONS[current]:
            raise ApiError(409, f"cannot change {current} to {status}")
        self._run("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
        return self.get(task_id)

    def delete(self, task_id):
        self.get(task_id)
        self._run("DELETE FROM tasks WHERE id = ?", (task_id,))


def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body, kind="application/json"):
            payload = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _body(self):
            # Requiring JSON blocks simple cross-site form posts.
            if self.headers.get_content_type() != "application/json":
                raise ApiError(415, "Content-Type must be application/json")
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 <= length <= 10_000:
                    raise ApiError(413, "invalid body size")
                data = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                raise ApiError(400, "invalid JSON")
            if not isinstance(data, dict):
                raise ApiError(400, "body must be a JSON object")
            return data

        def _task_id(self):
            parts = self.path.strip("/").split("/")
            if len(parts) == 3 and parts[:2] == ["api", "tasks"] and parts[2].isdecimal():
                return int(parts[2])
            raise ApiError(404, "not found")

        def _handle(self, action):
            try:
                action()
            except ApiError as err:
                self._send(err.code, {"error": str(err)})

        def do_GET(self):
            def action():
                if self.path == "/":
                    self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
                elif self.path == "/api/tasks":
                    self._send(200, store.list())
                else:
                    self._send(200, store.get(self._task_id()))
            self._handle(action)

        def do_POST(self):
            def action():
                if self.path != "/api/tasks":
                    raise ApiError(404, "not found")
                self._send(201, store.create(self._body()))
            self._handle(action)

        def do_PATCH(self):
            def action():
                task_id = self._task_id()
                self._send(200, store.set_status(task_id, self._body().get("status")))
            self._handle(action)

        def do_DELETE(self):
            def action():
                store.delete(self._task_id())
                self._send(200, {"deleted": True})
            self._handle(action)

        def log_message(self, *args):
            pass

    return Handler


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), make_handler(TaskStore()))
    print("Open http://127.0.0.1:8000  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from app import TaskStore, make_handler


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        store = TaskStore(str(Path(self.tmp.name) / "test.db"))
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(store))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def call(self, path, method="GET", body=None):
        req = urllib.request.Request(
            self.url + path, method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with self.opener.open(req) as res:
                return res.status, json.load(res)
        except urllib.error.HTTPError as err:
            with err:
                return err.code, json.load(err)

    def new_task(self, priority=3):
        return self.call("/api/tasks", "POST",
                         {"robot": "AMR-01", "action": "Move pallet", "priority": priority})

    def test_create_and_list_by_priority(self):
        self.new_task(4)
        self.new_task(1)
        _, tasks = self.call("/api/tasks")
        self.assertEqual([t["priority"] for t in tasks], [1, 4])

    def test_validation(self):
        self.assertEqual(self.call("/api/tasks", "POST", {"robot": ""})[0], 400)
        self.assertEqual(self.new_task(9)[0], 400)

    def test_status_rules(self):
        task_id = self.new_task()[1]["id"]
        path = f"/api/tasks/{task_id}"
        self.assertEqual(self.call(path, "PATCH", {"status": "done"})[0], 409)
        self.assertEqual(self.call(path, "PATCH", {"status": "running"})[0], 200)
        self.assertEqual(self.call(path, "PATCH", {"status": "done"})[0], 200)

    def test_delete(self):
        task_id = self.new_task()[1]["id"]
        self.assertEqual(self.call(f"/api/tasks/{task_id}", "DELETE")[0], 200)
        self.assertEqual(self.call(f"/api/tasks/{task_id}")[0], 404)


if __name__ == "__main__":
    unittest.main()

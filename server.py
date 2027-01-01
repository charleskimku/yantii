import json
import os
import sqlite3
import uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "universe.db")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS universes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                messages TEXT NOT NULL,
                theme_index INTEGER NOT NULL DEFAULT 0,
                pulse_intensity REAL NOT NULL DEFAULT 1.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


class UniverseHandler(SimpleHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/universes":
            with sqlite3.connect(DB_PATH) as conn:
                conn.row_factory = sqlite3.Row
                rows = conn.execute(
                    "SELECT id, title, messages, theme_index, pulse_intensity, created_at, updated_at "
                    "FROM universes ORDER BY updated_at DESC LIMIT 50"
                ).fetchall()
                data = [
                    {
                        "id": r["id"],
                        "title": r["title"],
                        "messages": json.loads(r["messages"]),
                        "themeIndex": r["theme_index"],
                        "pulseIntensity": r["pulse_intensity"],
                        "createdAt": r["created_at"],
                        "updatedAt": r["updated_at"],
                    }
                    for r in rows
                ]
            return self._send_json(200, data)

        if parsed.path.startswith("/api/universes/"):
            uid = parsed.path.split("/api/universes/", 1)[1].strip("/")
            with sqlite3.connect(DB_PATH) as conn:
                conn.row_factory = sqlite3.Row
                row = conn.execute(
                    "SELECT id, title, messages, theme_index, pulse_intensity, created_at, updated_at "
                    "FROM universes WHERE id = ?",
                    (uid,),
                ).fetchone()
                if not row:
                    return self._send_json(404, {"error": "Universe not found"})
                return self._send_json(
                    200,
                    {
                        "id": row["id"],
                        "title": row["title"],
                        "messages": json.loads(row["messages"]),
                        "themeIndex": row["theme_index"],
                        "pulseIntensity": row["pulse_intensity"],
                        "createdAt": row["created_at"],
                        "updatedAt": row["updated_at"],
                    },
                )

        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/universes":
            body = self._read_json()
            uid = uuid.uuid4().hex[:8]
            title = str(body.get("title") or "Universe of Love")[:60]
            messages = body.get("messages") or []
            theme_index = int(body.get("themeIndex", 0))
            pulse_intensity = float(body.get("pulseIntensity", 1.0))

            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    "INSERT INTO universes (id, title, messages, theme_index, pulse_intensity) VALUES (?, ?, ?, ?, ?)",
                    (uid, title, json.dumps(messages), theme_index, pulse_intensity),
                )
                conn.commit()
            return self._send_json(201, {"id": uid, "title": title})
        return self._send_json(404, {"error": "Not found"})

    def do_PUT(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/universes/"):
            uid = parsed.path.split("/api/universes/", 1)[1].strip("/")
            body = self._read_json()
            title = str(body.get("title") or "Universe of Love")[:60]
            messages = body.get("messages") or []
            theme_index = int(body.get("themeIndex", 0))
            pulse_intensity = float(body.get("pulseIntensity", 1.0))

            with sqlite3.connect(DB_PATH) as conn:
                cur = conn.execute(
                    "UPDATE universes SET title = ?, messages = ?, theme_index = ?, pulse_intensity = ?, "
                    "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (title, json.dumps(messages), theme_index, pulse_intensity, uid),
                )
                conn.commit()
                if cur.rowcount == 0:
                    return self._send_json(404, {"error": "Universe not found"})
            return self._send_json(200, {"id": uid, "updated": True})
        return self._send_json(404, {"error": "Not found"})

    def do_DELETE(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/universes/"):
            uid = parsed.path.split("/api/universes/", 1)[1].strip("/")
            with sqlite3.connect(DB_PATH) as conn:
                cur = conn.execute("DELETE FROM universes WHERE id = ?", (uid,))
                conn.commit()
                if cur.rowcount == 0:
                    return self._send_json(404, {"error": "Universe not found"})
            return self._send_json(200, {"id": uid, "deleted": True})
        return self._send_json(404, {"error": "Not found"})


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 8080))
    server = ThreadingHTTPServer(("0.0.0.0", port), UniverseHandler)
    print(f"Universe of Love server running at http://localhost:{port}")
    server.serve_forever()

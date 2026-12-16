
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import sqlite3
import json

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
DB_PATH = BASE_DIR / "lavka.db"


def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


class LavkaHandler(BaseHTTPRequestHandler):

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/products":
            try:
                with get_db() as db:
                    rows = db.execute(
                        "SELECT * FROM products"
                    ).fetchall()
                self.send_json([dict(row) for row in rows])
            except sqlite3.Error as error:
                self.send_json({"error": str(error)}, 500)
            return

        if self.path == "/api/categories":
            try:
                with get_db() as db:
                    rows = db.execute(
                        "SELECT * FROM categories"
                    ).fetchall()
                self.send_json([dict(row) for row in rows])
            except sqlite3.Error as error:
                self.send_json({"error": str(error)}, 500)
            return

        if self.path == "/":
            self.path = "/index.html"

        requested = (WEB_DIR / self.path.lstrip("/")).resolve()

        if not requested.is_relative_to(WEB_DIR.resolve()):
            self.send_error(403)
            return

        if requested.is_file():
            content = requested.read_bytes()
            content_type = "text/html; charset=utf-8"

            if requested.suffix == ".css":
                content_type = "text/css; charset=utf-8"
            elif requested.suffix == ".js":
                content_type = "application/javascript; charset=utf-8"
            elif requested.suffix in (".png", ".jpg", ".jpeg", ".webp"):
                content_type = "image/" + requested.suffix.lstrip(".")

            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        print("[Lavka]", format % args)


if __name__ == "__main__":
    print("Lavka server: http://localhost:8000")
    print("Database:", DB_PATH)
    HTTPServer(("127.0.0.1", 8000), LavkaHandler).serve_forever()

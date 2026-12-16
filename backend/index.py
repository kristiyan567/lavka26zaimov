
import json
import secrets
import mimetypes
import sqlite3

from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from urllib.parse import urlparse

from database import (
    init_db,
    get_products,
    get_categories,
    add_product,
    delete_product,
    verify_admin,
    create_order,
    get_orders
)

PROJECT_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = PROJECT_DIR / "web"

HOST = "127.0.0.1"
PORT = 8000
SESSIONS = {}


class LavkaHandler(BaseHTTPRequestHandler):

    def send_json(self, data, status=200, headers=None):
        response = json.dumps(data, ensure_ascii=False).encode("utf-8")

        self.send_response(status)
        self.send_header(
            "Content-Type", "application/json; charset=utf-8"
        )
        self.send_header("Content-Length", str(len(response)))

        if headers:
            for name, value in headers.items():
                self.send_header(name, value)

        self.end_headers()
        self.wfile.write(response)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))

        if length > 1_000_000:
            raise ValueError("Заявката е прекалено голяма.")

        if length <= 0:
            return {}

        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("Невалиден JSON.")

        if not isinstance(data, dict):
            raise ValueError("Невалидни данни.")

        return data

    def is_admin(self):
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        cookie = cookies.get("lavka_session")
        return cookie is not None and cookie.value in SESSIONS

    def send_error_json(self, message, status=400):
        self.send_json({"error": str(message)}, status)

    def serve_file(self, path):
        if path == "/":
            path = "/index.html"
        elif path == "/admin":
            path = "/admin.html"
        elif path == "/admin/":
            path = "/admin.html"

        candidate = (WEB_DIR / path.lstrip("/")).resolve()

        if candidate != WEB_DIR and WEB_DIR not in candidate.parents:
            self.send_error(403)
            return

        if not candidate.is_file():
            self.send_error(404)
            return

        content = candidate.read_bytes()
        content_type, _ = mimetypes.guess_type(str(candidate))

        if content_type is None:
            content_type = "application/octet-stream"

        if content_type.startswith("text/") or content_type in (
            "application/javascript", "application/json"
        ):
            content_type += "; charset=utf-8"

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        path = urlparse(self.path).path

        try:
            if path == "/api/products":
                self.send_json(get_products())
                return

            if path == "/api/categories":
                self.send_json(get_categories())
                return

            if path == "/api/admin/check":
                if self.is_admin():
                    self.send_json({"logged_in": True})
                else:
                    self.send_error_json("Нямаш достъп.", 401)
                return

            if path == "/api/admin/orders":
                if not self.is_admin():
                    self.send_error_json("Нямаш достъп.", 401)
                    return

                self.send_json(get_orders())
                return

            self.serve_file(path)

        except Exception as error:
            print("GET ERROR:", error)
            self.send_error_json("Грешка в сървъра.", 500)

    def do_POST(self):
        path = urlparse(self.path).path

        try:
            data = self.read_json()

            if path == "/api/admin/login":
                username = str(data.get("username", ""))
                password = str(data.get("password", ""))

                if not verify_admin(username, password):
                    self.send_error_json("Грешни данни за вход.", 401)
                    return

                token = secrets.token_urlsafe(32)
                SESSIONS[token] = username

                self.send_json(
                    {"message": "Успешно влизане."},
                    headers={
                        "Set-Cookie":
                        f"lavka_session={token}; HttpOnly; SameSite=Lax; Path=/"
                    }
                )
                return

            if path == "/api/admin/logout":
                cookies = SimpleCookie(self.headers.get("Cookie", ""))
                cookie = cookies.get("lavka_session")

                if cookie:
                    SESSIONS.pop(cookie.value, None)

                self.send_json(
                    {"message": "Излизането е успешно."},
                    headers={
                        "Set-Cookie":
                        "lavka_session=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax"
                    }
                )
                return

            if path == "/api/orders":
                result = create_order(
                    str(data.get("customer_name", "")),
                    str(data.get("customer_email", "")),
                    str(data.get("address", "")),
                    data.get("items", [])
                )

                self.send_json(
                    {
                        "message": "Поръчката е създадена.",
                        **result
                    },
                    201
                )
                return

            if path == "/api/admin/products":
                if not self.is_admin():
                    self.send_error_json("Нямаш достъп.", 401)
                    return

                category_id = data.get("category_id")

                if category_id in ("", None):
                    category_id = None
                else:
                    category_id = int(category_id)

                add_product(
                    data.get("name", ""),
                    data.get("description", ""),
                    float(data.get("price", 0)),
                    int(data.get("quantity", 0)),
                    data.get("image") or None,
                    category_id
                )

                self.send_json(
                    {"message": "Продуктът е добавен."}, 201
                )
                return

            self.send_error_json("Няма такава операция.", 404)

        except ValueError as error:
            self.send_error_json(error, 400)

        except sqlite3.IntegrityError:
            self.send_error_json("Невалидна категория.", 400)

        except Exception as error:
            print("POST ERROR:", error)
            self.send_error_json("Грешка в сървъра.", 500)

    def do_DELETE(self):
        path = urlparse(self.path).path

        if not path.startswith("/api/admin/products/"):
            self.send_error_json("Няма такава операция.", 404)
            return

        if not self.is_admin():
            self.send_error_json("Нямаш достъп.", 401)
            return

        try:
            product_id = int(path.rsplit("/", 1)[-1])
            deleted = delete_product(product_id)

            if not deleted:
                self.send_error_json("Продуктът не е намерен.", 404)
                return

            self.send_json({"message": "Продуктът е изтрит."})

        except ValueError as error:
            self.send_error_json(error, 400)

        except Exception as error:
            print("DELETE ERROR:", error)
            self.send_error_json("Грешка в сървъра.", 500)


def main():
    init_db()

    server = ThreadingHTTPServer((HOST, PORT), LavkaHandler)

    print("================================")
    print("          LAVKA SERVER")
    print("================================")
    print("Website: http://127.0.0.1:8000")
    print("Admin:   http://127.0.0.1:8000/admin")
    print("Press CTRL+C to stop.")
    print("================================")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()


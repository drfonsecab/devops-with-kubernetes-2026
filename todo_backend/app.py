import json
import os
import sys
import time
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
import psycopg2

PORT = int(os.environ["PORT"])
TODOS_ENDPOINT = os.environ["TODOS_ENDPOINT"].rstrip("/") or "/"
TODO_MAX_LENGTH = int(os.environ["TODO_MAX_LENGTH"])
POSTGRES_HOST = os.environ["POSTGRES_HOST"]
POSTGRES_PORT = int(os.environ["POSTGRES_PORT"])
POSTGRES_DB = os.environ["POSTGRES_DB"]
POSTGRES_USER = os.environ["POSTGRES_USER"]
POSTGRES_PASSWORD = os.environ["POSTGRES_PASSWORD"]


def get_connection():
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        connect_timeout=5,
    )


def init_db():
    for attempt in range(1, 31):
        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        f"""
                        CREATE TABLE IF NOT EXISTS todos (
                            id SERIAL PRIMARY KEY,
                            content VARCHAR({TODO_MAX_LENGTH}) NOT NULL
                        );
                        """
                    )
            print("Todos database initialized successfully.", flush=True)
            return
        except Exception as e:
            print(f"Database init attempt {attempt}/30 failed: {e}", flush=True)
            time.sleep(2)
    raise RuntimeError("Could not initialize PostgreSQL todos database after 30 attempts")


def list_todos():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, content FROM todos ORDER BY id ASC;")
            rows = cur.fetchall()
            return [{"id": r[0], "content": r[1]} for r in rows]


def create_todo(content):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO todos (content) VALUES (%s) RETURNING id, content;",
                (content,),
            )
            row = cur.fetchone()
            return {"id": row[0], "content": row[1]}


class BackendHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"

        if path in (TODOS_ENDPOINT, "/"):
            try:
                data = list_todos()
                body = json.dumps(data).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                print(f"Error listing todos from DB: {e}", flush=True)
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Database error\n")
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        path = self.path.split("?")[0].rstrip("/") or "/"

        if path in (TODOS_ENDPOINT, "/"):
            content_length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(content_length).decode("utf-8")
            content_type = self.headers.get("Content-Type", "")

            todo_text = ""
            if "application/json" in content_type:
                try:
                    payload = json.loads(raw_body)
                    todo_text = payload.get("content") or payload.get("todo") or ""
                except Exception:
                    pass
            elif "application/x-www-form-urlencoded" in content_type:
                parsed = urllib.parse.parse_qs(raw_body)
                todo_text = parsed.get("todo", [""])[0] or parsed.get("content", [""])[0]
            else:
                try:
                    payload = json.loads(raw_body)
                    todo_text = payload.get("content") or payload.get("todo") or ""
                except Exception:
                    todo_text = raw_body.strip()

            todo_text = todo_text.strip()
            if not todo_text:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"TODO content is required\n")
                return

            if len(todo_text) > TODO_MAX_LENGTH:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(f"TODO content exceeds {TODO_MAX_LENGTH} characters\n".encode("utf-8"))
                return

            try:
                new_todo = create_todo(todo_text)
            except Exception as e:
                print(f"Error inserting todo into DB: {e}", flush=True)
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Database error\n")
                return

            print(f"Added new todo to PostgreSQL: {new_todo}", flush=True)

            accept = self.headers.get("Accept", "")
            if "text/html" in accept and "application/json" not in accept:
                self.send_response(303)
                self.send_header("Location", "/")
                self.end_headers()
                return

            body = json.dumps(new_todo).encode("utf-8")
            self.send_response(201)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        sys.stderr.write("%s - - [%s] %s\n" % (self.address_string(), self.log_date_time_string(), format % args))


def main():
    init_db()
    server = HTTPServer(("", PORT), BackendHandler)
    print(f"Todo backend started on port {PORT} (DB: {POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()

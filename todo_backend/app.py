import json
import logging
import os
import sys
import threading
import urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import psycopg2

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("todo_backend")

PORT = int(os.environ["PORT"])
TODOS_ENDPOINT = os.environ["TODOS_ENDPOINT"].rstrip("/") or "/"
TODO_MAX_LENGTH = int(os.environ["TODO_MAX_LENGTH"])
POSTGRES_HOST = os.environ["POSTGRES_HOST"]
POSTGRES_PORT = int(os.environ["POSTGRES_PORT"])
POSTGRES_DB = os.environ["POSTGRES_DB"]
POSTGRES_USER = os.environ["POSTGRES_USER"]
POSTGRES_PASSWORD = os.environ["POSTGRES_PASSWORD"]

db_init_lock = threading.Lock()
db_initialized = False


def get_connection(timeout=3):
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        connect_timeout=timeout,
    )


def ensure_db_initialized(timeout=3):
    global db_initialized
    if db_initialized:
        return
    with db_init_lock:
        if db_initialized:
            return
        with get_connection(timeout=timeout) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS todos (
                        id SERIAL PRIMARY KEY,
                        content VARCHAR({TODO_MAX_LENGTH}) NOT NULL
                    );
                    """
                )
        db_initialized = True
        logger.info("Todos database initialized successfully.")


def check_db_health():
    global db_initialized
    try:
        with get_connection(timeout=2) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
        ensure_db_initialized(timeout=2)
        return True
    except Exception as e:
        db_initialized = False
        logger.warning("Health check failed: %s", e)
        return False


def list_todos():
    ensure_db_initialized()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, content FROM todos ORDER BY id ASC;")
            rows = cur.fetchall()
            return [{"id": r[0], "content": r[1]} for r in rows]


def create_todo(content):
    ensure_db_initialized()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO todos (content) VALUES (%s) RETURNING id, content;",
                (content,),
            )
            row = cur.fetchone()
            return {"id": row[0], "content": row[1]}


class BackendHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        logger.info("REQUEST method=OPTIONS path=%s status=204", self.path)

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"

        if path == "/healthz":
            if check_db_health():
                self._send_json(200, {"status": "ok"})
            else:
                self._send_json(500, {"status": "unhealthy"})
            return

        if path in (TODOS_ENDPOINT, "/"):
            try:
                data = list_todos()
                self._send_json(200, data)
                logger.info("REQUEST method=GET path=%s status=200 count=%d", self.path, len(data))
            except Exception as e:
                logger.error("REQUEST method=GET path=%s status=500 error=%s", self.path, e)
                self._send_json(500, {"error": "Database error"})
            return

        self._send_json(404, {"error": "Not found"})
        logger.warning("REQUEST method=GET path=%s status=404", self.path)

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
                logger.warning(
                    'REQUEST method=POST path=%s status=400 Rejected todo (empty content): ""',
                    self.path,
                )
                self._send_json(400, {"error": "TODO content is required"})
                return

            if len(todo_text) > TODO_MAX_LENGTH:
                logger.warning(
                    'REQUEST method=POST path=%s status=400 Rejected todo (length=%d > max=%d): "%s"',
                    self.path,
                    len(todo_text),
                    TODO_MAX_LENGTH,
                    todo_text,
                )
                self._send_json(
                    400,
                    {
                        "error": f"TODO content exceeds maximum length of {TODO_MAX_LENGTH} characters",
                        "length": len(todo_text),
                        "max_length": TODO_MAX_LENGTH,
                    },
                )
                return

            try:
                new_todo = create_todo(todo_text)
            except Exception as e:
                logger.error("REQUEST method=POST path=%s status=500 error=%s", self.path, e)
                self._send_json(500, {"error": "Database error"})
                return

            logger.info(
                'REQUEST method=POST path=%s status=201 Created todo id=%d content="%s"',
                self.path,
                new_todo["id"],
                new_todo["content"],
            )

            accept = self.headers.get("Accept", "")
            if "text/html" in accept and "application/json" not in accept:
                self.send_response(303)
                self.send_header("Location", "/")
                self.end_headers()
                return

            self._send_json(201, new_todo)
            return

        self._send_json(404, {"error": "Not found"})
        logger.warning("REQUEST method=POST path=%s status=404", self.path)

    def log_message(self, format, *args):
        pass


def main():
    try:
        ensure_db_initialized(timeout=2)
    except Exception as e:
        logger.warning("Initial DB connection deferred (will retry lazily): %s", e)

    server = ThreadingHTTPServer(("", PORT), BackendHandler)
    logger.info(
        "Todo backend started on port %d (DB: %s:%d/%s, max_length=%d)",
        PORT,
        POSTGRES_HOST,
        POSTGRES_PORT,
        POSTGRES_DB,
        TODO_MAX_LENGTH,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()

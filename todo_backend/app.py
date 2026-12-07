import asyncio
import json
import logging
import os
import sys
import threading
import urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import nats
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
NATS_URL = os.environ["NATS_URL"]
NATS_SUBJECT = os.environ["NATS_SUBJECT"]

db_init_lock = threading.Lock()
db_initialized = False


class NatsPublisher:
    def __init__(self, url, subject):
        self.url = url
        self.subject = subject
        self.loop = asyncio.new_event_loop()
        self.nc = None
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

    def _run_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    async def _ensure_connected(self):
        if self.nc is not None and self.nc.is_connected:
            return self.nc
        self.nc = await nats.connect(
            self.url,
            connect_timeout=2,
            max_reconnect_attempts=2,
            reconnect_time_wait=1,
        )
        logger.info("Connected to NATS at %s", self.url)
        return self.nc

    async def _publish_async(self, payload_dict):
        nc = await self._ensure_connected()
        raw = json.dumps(payload_dict).encode("utf-8")
        await nc.publish(self.subject, raw)
        await nc.flush(timeout=2)

    def publish_event(self, event_type, todo_obj):
        payload = {"event": event_type, "todo": todo_obj}
        try:
            future = asyncio.run_coroutine_threadsafe(
                self._publish_async(payload), self.loop
            )
            future.result(timeout=3)
            logger.info(
                "Published NATS event subject=%s payload=%s",
                self.subject,
                json.dumps(payload),
            )
        except Exception as e:
            logger.warning(
                "Failed to publish NATS event (continuing without failing HTTP request): %s",
                e,
            )


nats_publisher = NatsPublisher(NATS_URL, NATS_SUBJECT)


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
                        content VARCHAR({TODO_MAX_LENGTH}) NOT NULL,
                        done BOOLEAN NOT NULL DEFAULT FALSE
                    );
                    """
                )
                cur.execute(
                    """
                    ALTER TABLE todos
                    ADD COLUMN IF NOT EXISTS done BOOLEAN NOT NULL DEFAULT FALSE;
                    """
                )
        db_initialized = True
        logger.info("Todos database initialized and migrated successfully.")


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
            cur.execute("SELECT id, content, done FROM todos ORDER BY id ASC;")
            rows = cur.fetchall()
            return [{"id": r[0], "content": r[1], "done": bool(r[2])} for r in rows]


def create_todo(content):
    ensure_db_initialized()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO todos (content) VALUES (%s) RETURNING id, content, done;",
                (content,),
            )
            row = cur.fetchone()
            return {"id": row[0], "content": row[1], "done": bool(row[2])}


def update_todo_done(todo_id, done_value):
    ensure_db_initialized()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE todos SET done = %s WHERE id = %s RETURNING id, content, done;",
                (done_value, todo_id),
            )
            row = cur.fetchone()
            if not row:
                return None
            return {"id": row[0], "content": row[1], "done": bool(row[2])}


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
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, OPTIONS")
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
                'REQUEST method=POST path=%s status=201 Created todo id=%d content="%s" done=%s',
                self.path,
                new_todo["id"],
                new_todo["content"],
                new_todo["done"],
            )
            nats_publisher.publish_event("created", new_todo)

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

    def do_PUT(self):
        path = self.path.split("?")[0].rstrip("/") or "/"
        prefix = f"{TODOS_ENDPOINT}/" if TODOS_ENDPOINT != "/" else "/"

        if path.startswith(prefix):
            id_part = path[len(prefix):]
            if not id_part.isdigit():
                logger.warning("REQUEST method=PUT path=%s status=400 Invalid todo id=%s", self.path, id_part)
                self._send_json(400, {"error": "Invalid todo ID"})
                return

            todo_id = int(id_part)
            content_length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(content_length).decode("utf-8").strip() if content_length > 0 else ""

            done_value = True
            if raw_body:
                try:
                    payload = json.loads(raw_body)
                    if isinstance(payload, dict) and "done" in payload:
                        done_value = bool(payload["done"])
                except Exception:
                    logger.warning("REQUEST method=PUT path=%s status=400 Invalid JSON payload", self.path)
                    self._send_json(400, {"error": "Invalid JSON body"})
                    return

            try:
                updated = update_todo_done(todo_id, done_value)
            except Exception as e:
                logger.error("REQUEST method=PUT path=%s status=500 error=%s", self.path, e)
                self._send_json(500, {"error": "Database error"})
                return

            if not updated:
                logger.warning("REQUEST method=PUT path=%s status=404 Todo id=%d not found", self.path, todo_id)
                self._send_json(404, {"error": "Todo not found"})
                return

            logger.info(
                'REQUEST method=PUT path=%s status=200 Updated todo id=%d done=%s content="%s"',
                self.path,
                updated["id"],
                updated["done"],
                updated["content"],
            )
            nats_publisher.publish_event("updated", updated)
            self._send_json(200, updated)
            return

        self._send_json(404, {"error": "Not found"})
        logger.warning("REQUEST method=PUT path=%s status=404", self.path)

    def log_message(self, format, *args):
        pass


def main():
    try:
        ensure_db_initialized(timeout=2)
    except Exception as e:
        logger.warning("Initial DB connection deferred (will retry lazily): %s", e)

    server = ThreadingHTTPServer(("", PORT), BackendHandler)
    logger.info(
        "Todo backend (GitOps 4.10) started on port %d (DB: %s:%d/%s, NATS: %s subject=%s)",
        PORT,
        POSTGRES_HOST,
        POSTGRES_PORT,
        POSTGRES_DB,
        NATS_URL,
        NATS_SUBJECT,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()

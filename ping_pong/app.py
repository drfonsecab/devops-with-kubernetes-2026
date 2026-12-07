import json
import os
import signal
import sys
import threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import psycopg2

PORT = int(os.environ.get("PORT", "8080"))
POSTGRES_HOST = os.environ["POSTGRES_HOST"]
POSTGRES_PORT = int(os.environ["POSTGRES_PORT"])
POSTGRES_DB = os.environ["POSTGRES_DB"]
POSTGRES_USER = os.environ["POSTGRES_USER"]
POSTGRES_PASSWORD = os.environ["POSTGRES_PASSWORD"]

db_init_lock = threading.Lock()
db_initialized = False


def get_connection(timeout=2):
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        connect_timeout=timeout,
    )


def ensure_db_initialized(timeout=2):
    global db_initialized
    if db_initialized:
        return
    with db_init_lock:
        if db_initialized:
            return
        with get_connection(timeout=timeout) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS counter (
                        id INT PRIMARY KEY,
                        count INT NOT NULL
                    );
                    """
                )
                cur.execute(
                    """
                    INSERT INTO counter (id, count)
                    VALUES (1, 0)
                    ON CONFLICT (id) DO NOTHING;
                    """
                )
        db_initialized = True
        print("Database initialized successfully.", flush=True)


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
        print(f"Health check DB error: {e}", flush=True)
        return False


def get_count():
    ensure_db_initialized(timeout=3)
    with get_connection(timeout=3) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT count FROM counter WHERE id = 1;")
            row = cur.fetchone()
            return row[0] if row else 0


def increment_and_get_count():
    ensure_db_initialized(timeout=3)
    with get_connection(timeout=3) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE counter SET count = count + 1 WHERE id = 1 RETURNING count;"
            )
            row = cur.fetchone()
            return row[0] if row else 0


class PingPongHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"

        if path == "/healthz":
            if check_db_health():
                body = json.dumps({"status": "ok"}).encode("utf-8")
                self.send_response(200)
            else:
                body = json.dumps({"status": "unhealthy"}).encode("utf-8")
                self.send_response(500)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/pings":
            try:
                current = get_count()
                body = f"{current}\n".encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                print(f"Error reading counter from DB: {e}", flush=True)
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Database error\n")
            return

        if path in ("/pingpong", "/"):
            try:
                current = increment_and_get_count()
                body = f"pong {current}\n".encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                print(f"Error updating counter in DB: {e}", flush=True)
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Database error\n")
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        if "/healthz" in (args[0] if args else ""):
            return
        sys.stderr.write(
            "%s - - [%s] %s\n"
            % (self.address_string(), self.log_date_time_string(), format % args)
        )


def main():
    try:
        ensure_db_initialized(timeout=2)
    except Exception as e:
        print(f"Initial DB connection deferred (will retry lazily): {e}", flush=True)

    server = ThreadingHTTPServer(("", PORT), PingPongHandler)
    print(
        f"PingPong server started on port {PORT} (DB: {POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB})",
        flush=True,
    )

    def _handle_sigterm(signum, frame):
        print("Received SIGTERM, shutting down gracefully...", flush=True)
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _handle_sigterm)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

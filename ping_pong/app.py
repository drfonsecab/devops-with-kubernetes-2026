import os
import sys
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
import psycopg2

PORT = int(os.environ["PORT"])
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
            print("Database initialized successfully.", flush=True)
            return
        except Exception as e:
            print(f"Database init attempt {attempt}/30 failed: {e}", flush=True)
            time.sleep(2)
    raise RuntimeError("Could not initialize PostgreSQL database after 30 attempts")


def get_count():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT count FROM counter WHERE id = 1;")
            row = cur.fetchone()
            return row[0] if row else 0


def increment_and_get_count():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE counter SET count = count + 1 WHERE id = 1 RETURNING count;"
            )
            row = cur.fetchone()
            return row[0] if row else 0


class PingPongHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"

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
        sys.stderr.write(
            "%s - - [%s] %s\n"
            % (self.address_string(), self.log_date_time_string(), format % args)
        )


def main():
    init_db()
    server = HTTPServer(("", PORT), PingPongHandler)
    print(f"PingPong server started on port {PORT} (DB: {POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()

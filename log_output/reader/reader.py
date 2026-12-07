import os
import urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

LOG_FILE_PATH = os.environ["LOG_FILE_PATH"]
INFORMATION_FILE_PATH = os.environ["INFORMATION_FILE_PATH"]
PING_PONG_URL = os.environ["PING_PONG_URL"]
MESSAGE = os.environ.get("MESSAGE", "")
GREETER_URL = os.environ.get("GREETER_URL", "").strip()


class LogReaderHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"

        if path == "/healthz":
            try:
                req = urllib.request.Request(PING_PONG_URL, headers={"User-Agent": "log-reader-healthz"})
                with urllib.request.urlopen(req, timeout=2) as resp:
                    if resp.status == 200:
                        body = b"ok\n"
                        self.send_response(200)
                        self.send_header("Content-Type", "text/plain; charset=utf-8")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                        return
            except Exception as e:
                print(f"Healthz check failed reaching {PING_PONG_URL}: {e}", flush=True)

            body = b"unhealthy\n"
            self.send_response(500)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        file_content = ""
        if os.path.exists(INFORMATION_FILE_PATH):
            try:
                with open(INFORMATION_FILE_PATH, "r", encoding="utf-8") as f:
                    file_content = f.read().strip()
            except Exception as e:
                file_content = f"Error reading file: {e}"

        log_text = "Waiting for log..."
        if os.path.exists(LOG_FILE_PATH):
            try:
                with open(LOG_FILE_PATH, "r", encoding="utf-8") as f:
                    log_text = f.read().strip()
            except Exception as e:
                log_text = f"Error reading log: {e}"

        if not log_text.endswith("."):
            log_text += "."

        pongs = 0
        try:
            req = urllib.request.Request(PING_PONG_URL, headers={"User-Agent": "log-reader"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read().decode("utf-8").strip()
                if data.isdigit():
                    pongs = int(data)
                elif " " in data:
                    val = data.split()[-1]
                    if val.isdigit():
                        pongs = int(val)
        except Exception as e:
            print(f"Error querying ping-pong service ({PING_PONG_URL}): {e}", flush=True)

        lines = [
            f"file content: {file_content}",
            f"env variable: MESSAGE={MESSAGE}",
            f"{log_text}",
            f"Ping / Pongs: {pongs}",
        ]

        if GREETER_URL:
            greeting = "unavailable"
            try:
                req = urllib.request.Request(GREETER_URL, headers={"User-Agent": "log-reader"})
                with urllib.request.urlopen(req, timeout=3) as resp:
                    greeting = resp.read().decode("utf-8").strip()
            except Exception as e:
                print(f"Error querying greeter service ({GREETER_URL}): {e}", flush=True)
            lines.append(f"greetings: {greeting}")

        body = ("\n".join(lines) + "\n").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def main():
    port = int(os.environ["PORT"])
    server = ThreadingHTTPServer(("", port), LogReaderHandler)
    print(f"Log reader HTTP server (GitOps 4.7) started on port {port} (connecting to {PING_PONG_URL})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

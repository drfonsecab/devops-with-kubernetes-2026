import os
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = int(os.environ.get("PORT", "8080"))
GREETER_VERSION = os.environ.get("GREETER_VERSION", "1").strip()
GREETING_MESSAGE = os.environ.get(
    "GREETING_MESSAGE", f"Hello from version {GREETER_VERSION}"
).strip()


class GreeterHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"

        if path == "/healthz":
            body = b"ok\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/":
            body = f"{GREETING_MESSAGE}\n".encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        body = b"Not found\n"
        self.send_response(404)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print(f"greeter[v{GREETER_VERSION}] {self.command} {self.path}", flush=True)


def main():
    server = ThreadingHTTPServer(("", PORT), GreeterHandler)
    print(
        f"Greeter service started on port {PORT} (version={GREETER_VERSION}, message='{GREETING_MESSAGE}')",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()

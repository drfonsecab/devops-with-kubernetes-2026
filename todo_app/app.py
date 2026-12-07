import html
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = int(os.environ["PORT"])
TODO_BACKEND_URL = os.environ["TODO_BACKEND_URL"]
TODO_BACKEND_HEALTH_URL = os.environ["TODO_BACKEND_HEALTH_URL"]
TODOS_ENDPOINT = os.environ["TODOS_ENDPOINT"]
IMAGE_URL = os.environ["IMAGE_URL"]
IMAGE_DIR = os.environ["IMAGE_DIR"]
IMAGE_FILENAME = os.environ["IMAGE_FILENAME"]
IMAGE_PATH = os.path.join(IMAGE_DIR, IMAGE_FILENAME)
IMAGE_ENDPOINT = os.environ["IMAGE_ENDPOINT"]
IMAGE_CACHE_SECONDS = int(os.environ["IMAGE_CACHE_SECONDS"])
TODO_MAX_LENGTH = int(os.environ["TODO_MAX_LENGTH"])

health_lock = threading.Lock()
is_healthy = True


def get_or_update_image():
    os.makedirs(IMAGE_DIR, exist_ok=True)
    need_download = False

    if not os.path.exists(IMAGE_PATH):
        need_download = True
    else:
        file_age = time.time() - os.path.getmtime(IMAGE_PATH)
        if file_age > IMAGE_CACHE_SECONDS:
            need_download = True

    if need_download:
        print(f"Downloading new image from {IMAGE_URL}...", flush=True)
        try:
            req = urllib.request.Request(
                IMAGE_URL,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req, timeout=15) as response:
                img_data = response.read()
                tmp_path = IMAGE_PATH + ".tmp"
                with open(tmp_path, "wb") as f:
                    f.write(img_data)
                os.replace(tmp_path, IMAGE_PATH)
            print("Image downloaded successfully.", flush=True)
        except Exception as e:
            print(f"Error fetching image: {e}", flush=True)


def fetch_todos():
    try:
        req = urllib.request.Request(TODO_BACKEND_URL, headers={"User-Agent": "todo-frontend"})
        with urllib.request.urlopen(req, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as e:
        print(f"Error fetching todos from {TODO_BACKEND_URL}: {e}", flush=True)
        return [{"id": 0, "content": "Unable to load todos", "done": False}]


def check_backend_health():
    try:
        req = urllib.request.Request(TODO_BACKEND_HEALTH_URL, headers={"User-Agent": "todo-frontend-healthz"})
        with urllib.request.urlopen(req, timeout=2) as response:
            return response.status == 200
    except Exception as e:
        print(f"Backend health check failed ({TODO_BACKEND_HEALTH_URL}): {e}", flush=True)
        return False


class TodoHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        with health_lock:
            healthy = is_healthy

        if not healthy and self.path in ("/", "/index.html"):
            self.send_response(500)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            return

        if self.path == IMAGE_ENDPOINT:
            get_or_update_image()
            if os.path.exists(IMAGE_PATH):
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(os.path.getsize(IMAGE_PATH)))
                self.end_headers()
            else:
                self.send_response(404)
                self.end_headers()
            return
        if self.path in ("/", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            return
        self.send_response(404)
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"

        if path == "/healthz":
            with health_lock:
                healthy = is_healthy
            if not healthy:
                self._send_json(500, {"status": "unhealthy", "reason": "App manually broken"})
                return
            if not check_backend_health():
                self._send_json(500, {"status": "unhealthy", "reason": "Backend unreachable"})
                return
            self._send_json(200, {"status": "ok"})
            return

        if path == IMAGE_ENDPOINT:
            get_or_update_image()
            if os.path.exists(IMAGE_PATH):
                with open(IMAGE_PATH, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Image not found")
            return

        if path in ("/", "/index.html"):
            with health_lock:
                healthy = is_healthy
            if not healthy:
                broken_page = """<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>Todo App - Broken</title></head>
<body>
    <h1>500 - Todo App is Broken</h1>
    <p>The application has been marked unhealthy and is waiting for Kubernetes livenessProbe to restart it.</p>
</body>
</html>
""".encode("utf-8")
                self.send_response(500)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(broken_page)))
                self.end_headers()
                self.wfile.write(broken_page)
                return

            get_or_update_image()
            todos_list = fetch_todos()

            pending_html = ""
            done_html = ""
            for item in todos_list:
                todo_id = item.get("id", 0) if isinstance(item, dict) else 0
                raw_content = item.get("content", str(item)) if isinstance(item, dict) else str(item)
                is_done = bool(item.get("done", False)) if isinstance(item, dict) else False
                escaped = html.escape(raw_content)
                if is_done:
                    done_html += f"        <li>{escaped}</li>\n"
                else:
                    pending_html += (
                        f'        <li>{escaped} '
                        f'<button type="button" onclick="markDone({int(todo_id)})">Mark as done</button></li>\n'
                    )

            todos_endpoint_js = json.dumps(TODOS_ENDPOINT.rstrip("/"))

            page = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Todo App</title>
</head>
<body>
    <h1>Todo App</h1>
    <p>DevOps with Kubernetes 2026 - Project</p>
    <img src="{html.escape(IMAGE_ENDPOINT)}" width="400" alt="Daily picture" />
    <form action="{html.escape(TODOS_ENDPOINT)}" method="POST" style="margin-top: 15px;">
        <input type="text" name="todo" maxlength="{TODO_MAX_LENGTH}" placeholder="New todo" required />
        <button type="submit">Create TODO</button>
    </form>

    <h2>Todo</h2>
    <ul>
{pending_html}    </ul>

    <h2>Done</h2>
    <ul>
{done_html}    </ul>

    <form action="/break" method="POST" style="margin-top: 20px;">
        <button type="submit" style="background-color: #d9534f; color: white; border: none; padding: 8px 14px; cursor: pointer;">Break app</button>
    </form>

    <script>
        const TODOS_ENDPOINT = {todos_endpoint_js};
        async function markDone(id) {{
            const res = await fetch(`${{TODOS_ENDPOINT}}/${{id}}`, {{
                method: "PUT",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{ done: true }})
            }});
            if (res.ok) {{
                window.location.reload();
            }}
        }}
    </script>
</body>
</html>
"""
            body = page.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        global is_healthy
        path = self.path.split("?")[0].rstrip("/") or "/"

        if path == "/break":
            with health_lock:
                is_healthy = False
            print("WARNING: Todo App manually broken via POST /break!", flush=True)
            accept = self.headers.get("Accept", "")
            if "text/html" in accept and "application/json" not in accept:
                self.send_response(303)
                self.send_header("Location", "/")
                self.end_headers()
                return
            self._send_json(200, {"status": "broken", "message": "Todo App marked as unhealthy"})
            return

        content_length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_length).decode("utf-8")
        parsed = urllib.parse.parse_qs(raw_body)
        todo_text = parsed.get("todo", [""])[0]

        if todo_text:
            try:
                payload = json.dumps({"content": todo_text}).encode("utf-8")
                req = urllib.request.Request(
                    TODO_BACKEND_URL,
                    data=payload,
                    headers={"Content-Type": "application/json", "User-Agent": "todo-frontend"}
                )
                with urllib.request.urlopen(req, timeout=5):
                    pass
            except Exception as e:
                print(f"Error forwarding POST to backend: {e}", flush=True)

        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def log_message(self, format, *args):
        if "/healthz" in (args[0] if args else ""):
            return
        sys.stderr.write("%s - - [%s] %s\n" % (self.address_string(), self.log_date_time_string(), format % args))


def main():
    server = ThreadingHTTPServer(("", PORT), TodoHandler)
    print(f"Server started in port {PORT} (GitOps 4.8, Backend at {TODO_BACKEND_URL})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()

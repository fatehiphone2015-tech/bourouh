"""خادم مِداد المحلي: python server.py"""
import json, os, secrets, socket, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.chdir(os.path.dirname(os.path.abspath(__file__)))
if os.path.exists("pins.json"):
    with open("pins.json") as f:
        PINS = json.load(f)
else:
    PINS = {r: f"{n:06d}" for r, n in zip(("tv", "admin", "teacher"), secrets.SystemRandom().sample(range(10**6), 3))}
    with open("pins.json", "w") as f:
        json.dump(PINS, f)
PIN = PINS["tv"]
LOCK, GUARD = threading.Lock(), threading.Lock()

class H(BaseHTTPRequestHandler):
    timeout = 5

    def local(self):
        host = self.headers.get("Host", "").split(":")[0]
        return self.client_address[0] == "127.0.0.1" and host in ("localhost", "127.0.0.1")

    def reply(self, code, body=b"", kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read(self, name, default=b""):
        if not os.path.exists(name):
            return default
        with open(name, "rb") as f:
            return f.read()

    def role(self):
        pin = self.headers.get("X-Pin")
        with GUARD:
            found = next((r for r, p in PINS.items() if p == pin), None)
            if not found:
                time.sleep(1)
        return found

    def notes(self, body=None):
        role = self.role()
        if not role or (body is not None and role == "tv"):
            return self.reply(403)
        with LOCK:
            notes = json.loads(self.read("notes.json", b"[]"))
            if body is not None:
                if "action" in body:
                    if role != "admin":
                        return self.reply(403)
                    if body["action"] == "delete":
                        notes = [n for n in notes if n["id"] != body.get("id")]
                    for n in notes:
                        if body["action"] == "approve" and n["id"] == body.get("id"):
                            n["ok"] = True
                else:
                    n = {k: str(body.get(k, ""))[:500] for k in ("from", "type", "when", "text")}
                    n.update(id=time.time_ns() // 1000000, time=time.strftime("%Y-%m-%d %H:%M"), ok=role == "admin")
                    notes = (notes + [n])[-200:]
                with open("notes.json", "w", encoding="utf-8") as f:
                    json.dump(notes, f, ensure_ascii=False)
        seen = notes if role == "admin" else [n for n in notes if n["ok"]]
        self.reply(200, json.dumps({"role": role, "notes": seen}).encode())

    def do_GET(self):
        if self.path == "/hub":
            return self.reply(200, self.read("hub.html"), "text/html")
        if self.path == "/notes":
            return self.notes()
        if self.path == "/":
            self.reply(200, self.read("index.html"), "text/html")
        elif self.path != "/data":
            self.reply(404)
        elif self.local() or self.headers.get("X-Pin") == PIN:
            self.reply(200, self.read("data.json", b"{}"))
        else:
            time.sleep(1)
            self.reply(403)

    def do_POST(self):
        if self.path == "/notes":
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 4000 or self.headers.get("Content-Type") != "application/json":
                return self.reply(400)
            try:
                body = json.loads(self.rfile.read(size))
            except ValueError:
                return self.reply(400)
            return self.notes(body) if isinstance(body, dict) else self.reply(400)
        # الكتابة من حاسوب الخادم فقط
        if self.path != "/data" or not self.local() or self.headers.get("Content-Type") != "application/json":
            return self.reply(403)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            json.loads(body)
        except ValueError:
            return self.reply(400)
        with open("data.tmp", "wb") as f:
            f.write(body)
        os.replace("data.tmp", "data.json")
        self.reply(200)

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try:
    s.connect(("10.255.255.255", 1))
    ip = s.getsockname()[0]
except OSError:
    ip = "عنوان-هذا-الحاسوب"
finally:
    s.close()

print(f"على هذا الحاسوب: http://localhost:8000\nعلى التلفاز: http://{ip}:8000\nرمز العرض: {PIN}\nالإشعارات: http://{ip}:8000/hub\nرمز الإدارة: {PINS['admin']}\nرمز الأساتذة: {PINS['teacher']}")
ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()

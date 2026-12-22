"""A stand-in for Slite's API, for the tests only. It keeps notes in memory
and answers the calls pcp_to_slite.py makes, in the shapes Slite documents."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

KEY = "test-key"


class FakeSlite:
    def __init__(self, users=None, fail_once=0):
        self.notes = {}
        self.calls = []
        self.users = users or []
        self.fail_once = fail_once  # answer 429 this many times first
        self._n = 0
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, status, body=None):
                data = json.dumps(body if body is not None else {}).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def handle_any(self, method):
                url = urlparse(self.path)
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length)) if length else {}
                if KEY not in (self.headers.get("x-slite-api-key"),
                               (self.headers.get("Authorization") or "").removeprefix("Bearer ")):
                    return self.send(401, {"message": "Invalid apiKey", "id": "auth/unauthorized"})
                if fake.fail_once > 0:
                    fake.fail_once -= 1
                    return self.send(429, {"message": "rate limit", "id": "rate-limit"})
                path = url.path.removeprefix("/v1")
                fake.calls.append((method, path, body))
                parts = path.strip("/").split("/")
                if (method, path) == ("GET", "/me"):
                    return self.send(200, {"id": "me"})
                if (method, path) == ("GET", "/users"):
                    q = parse_qs(url.query).get("query", [""])[0].lower()
                    hits = [u for u in fake.users if q in u["email"].lower()]
                    return self.send(200, {"users": hits, "total": len(hits), "hasNextPage": False})
                if (method, path) == ("POST", "/notes"):
                    if not body.get("title"):
                        return self.send(422, {"message": "title", "id": "field-validation"})
                    fake._n += 1
                    note = {"id": f"n{fake._n}", "title": body["title"],
                            "markdown": body.get("markdown", ""),
                            "parentNoteId": body.get("parentNoteId"),
                            "url": f"https://example.slite.com/api/s/n{fake._n}"}
                    fake.notes[note["id"]] = note
                    return self.send(200, note)
                if parts[0] == "notes" and len(parts) >= 2 and parts[1] in fake.notes:
                    note = fake.notes[parts[1]]
                    if method == "PUT" and len(parts) == 2:
                        note.update({k: body[k] for k in ("title", "markdown") if k in body})
                    elif method == "PUT" and parts[2] == "owner":
                        note["owner"] = {"userId": body.get("userId")}
                    elif method == "PUT" and parts[2] == "verify":
                        note["reviewState"] = "Verified"
                        note["until"] = body.get("until")
                    else:
                        return self.send(404, {"message": "not found", "id": "not-found"})
                    return self.send(200, note)
                return self.send(404, {"message": "not found", "id": "not-found"})

            def do_GET(self):
                self.handle_any("GET")

            def do_POST(self):
                self.handle_any("POST")

            def do_PUT(self):
                self.handle_any("PUT")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

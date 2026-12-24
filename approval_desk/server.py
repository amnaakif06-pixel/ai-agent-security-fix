"""Run the Approval Desk:  python -m approval_desk.server   then open http://127.0.0.1:8000"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import crm

from .blackbox import BlackBox
from .desk import SCENARIOS, Desk

PAGE = Path(__file__).with_name("page.html")
HOST, PORT = "127.0.0.1", 8000  # this computer only
blackbox = BlackBox(Path(__file__).with_name("audit_log.jsonl"))  # kept out of git
desk = Desk(blackbox)


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self):
        size = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(size) or b"{}")

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            state = desk.state()
            state["scenarios"] = SCENARIOS
            state["customers"] = {key: record["company"] for key, record in crm.ACCOUNTS.items()}
            self._send(200, state)
        elif self.path == "/api/audit":
            self._send(200, {"records": blackbox.records(), "check": blackbox.verify()})
        elif self.path == "/api/audit/report":
            data = blackbox.report().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="audit-report.txt"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        try:
            body = self._read_json()
            if self.path == "/api/chat":
                customer_id = body.get("customer_id") or None
                job_id = desk.submit(str(body.get("message", "")), customer_id, body.get("leads", []))
                self._send(200, {"id": job_id})
            elif self.path == "/api/decide":
                found = desk.decide(int(body.get("id", 0)), bool(body.get("approve")))
                self._send(200 if found else 404, {"ok": found})
            elif self.path == "/api/audit/tamper":  # demo only: edit a record behind the recorder's back
                done = blackbox.tamper_for_demo(int(body.get("n", 0)))
                self._send(200 if done else 404, {"ok": done})
            else:
                self._send(404, {"error": "not found"})
        except (ValueError, TypeError) as problem:
            self._send(400, {"error": str(problem)})

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    print(f"Approval Desk is running: open http://{HOST}:{PORT}   (Ctrl+C to stop)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()

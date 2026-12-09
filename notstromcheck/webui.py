"""Lokale Browser-Oberfläche (nur 127.0.0.1). Kein Konto, keine Cloud, keine externen Aufrufe."""
from __future__ import annotations

import datetime
import json
import os
import pathlib
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import VERSION
from .engine import CATALOG, KIND_LABEL, QUESTIONS, assess
from .report import build_report

UI = pathlib.Path(__file__).with_name("ui.html")
REPORT_DIR = pathlib.Path(os.environ.get("NOTSTROMCHECK_REPORTS", pathlib.Path.home() / "Notstrom-Check-Berichte"))
CSP = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'"


def make_handler():
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json; charset=utf-8"):
            data = body if isinstance(body, bytes) else body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", CSP)
            self.end_headers()
            self.wfile.write(data)

        def _json(self, obj, code=200):
            self._send(code, json.dumps(obj, ensure_ascii=False))

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                return self._send(200, UI.read_bytes(), "text/html; charset=utf-8")
            if self.path == "/api/info":
                return self._json({"version": VERSION, "questions": QUESTIONS, "catalog": CATALOG, "kinds": KIND_LABEL})
            self._send(404, "{}")

        def do_POST(self):
            host = self.headers.get("Host", "")
            if not (host.startswith("127.0.0.1") or host.startswith("localhost")):
                return self._json({"error": "forbidden"}, 403)
            n = min(int(self.headers.get("Content-Length") or 0), 1_000_000)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self._json({"error": "bad json"}, 400)
            if self.path == "/api/assess":
                return self._json(assess(req.get("cfg", {})))
            if self.path == "/api/report":
                lang = "en" if req.get("lang") == "en" else "de"
                res = assess(req.get("cfg", {}))
                html = build_report(res, lang, req.get("cfg", {}).get("business", ""))
                REPORT_DIR.mkdir(parents=True, exist_ok=True)
                f = REPORT_DIR / f"Notstrom-Check-{datetime.datetime.now():%Y-%m-%d_%H-%M-%S}.html"
                f.write_text(html, encoding="utf-8")
                home = str(pathlib.Path.home())
                shown = "~" + str(f)[len(home):] if str(f).startswith(home) else str(f)
                return self._json({"result": res, "html": html, "file": str(f), "file_display": shown})
            self._send(404, "{}")

    return H


def serve(port: int = 0, open_browser: bool = True):
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler())
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"Notstrom-Check {VERSION} läuft: {url}  (Beenden mit Strg+C)")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return srv

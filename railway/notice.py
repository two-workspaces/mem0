"""Serve a notice instead of Mem0 when its configuration is wrong. The healthcheck path
(/auth/setup-status) answers 200 so the deploy settles; everything else gets 503 with the
message, as JSON for API clients and as a page for browsers."""
import html
import json
import os
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MSG = sys.argv[1] if len(sys.argv) > 1 else "Mem0 is not configured."
PAGE = f"""<!doctype html><meta charset=utf-8><title>Mem0 needs a setting</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:40rem;margin:4rem auto;padding:0 1rem;color:#222}}</style>
<h1>Mem0 isn't running yet</h1><p>{html.escape(MSG)}</p>
<p>Open the <b>Mem0</b> service in Railway, go to <b>Variables</b>, fix the value and redeploy.
The deploy logs say the same.</p>"""
DASHBOARD = os.environ.get("DASHBOARD_URL", "")


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        b = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        if DASHBOARD:  # let the dashboard read the message too
            self.send_header("Access-Control-Allow-Origin", DASHBOARD)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(b)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/auth/setup-status":
            return self._send(200, json.dumps({"needsSetup": False, "status": "needs configuration",
                                               "detail": MSG}), "application/json")
        if "text/html" in (self.headers.get("Accept") or ""):
            return self._send(503, PAGE, "text/html; charset=utf-8")
        self._send(503, json.dumps({"detail": MSG}), "application/json")

    do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = do_GET

    def log_message(self, *a):
        pass


class Server(ThreadingHTTPServer):
    address_family = socket.AF_INET6

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


print(f"==> Notice page on port {os.environ.get('PORT', '8000')}", flush=True)
Server(("::", int(os.environ.get("PORT", "8000"))), H).serve_forever()

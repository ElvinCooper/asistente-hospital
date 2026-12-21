from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPConnection
import os
import logging

UPSTREAM = "127.0.0.1"
PORT = 5678
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
PUBLIC_PATH = "/webhook/hospital-whatsapp"
INBOUND_PATH = "/webhook/hospital-whatsapp-inbound"

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def do_GET(self): self.forward()
    def do_POST(self): self.forward()
    def do_HEAD(self): self.forward()
    def forward(self):
        path = self.path
        if path.split("?", 1)[0] != PUBLIC_PATH or self.command not in ("GET", "POST", "HEAD"):
            self.send_error(404)
            return
        if self.command == "POST":
            path = INBOUND_PATH + (("?" + self.path.split("?", 1)[1]) if "?" in self.path else "")
        length = int(self.headers.get("Content-Length", "0"))
        if length > 2_000_000:
            self.send_error(413)
            return
        body = self.rfile.read(length) if length else None
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "connection", "content-length")}
        headers["Host"] = f"{UPSTREAM}:{PORT}"
        conn = HTTPConnection(UPSTREAM, PORT, timeout=50)
        try:
            conn.request(self.command, path, body=body, headers=headers)
            response = conn.getresponse()
            if self.command == "POST":
                logging.info("whatsapp POST upstream_status=%s bytes=%s", response.status, len(body or b""))
            data = response.read()
            self.send_response(response.status)
            for key, value in response.getheaders():
                if key.lower() not in ("transfer-encoding", "connection", "content-length", "keep-alive"):
                    self.send_header(key, value)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(data)
        except Exception as exc:
            if self.command == "POST": logging.warning("whatsapp POST proxy_error=%s", type(exc).__name__)
            self.send_error(502)
        finally:
            conn.close()
    def log_message(self, fmt, *args):
        pass

ThreadingHTTPServer(("127.0.0.1", 5679), Handler).serve_forever()

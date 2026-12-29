from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class PACHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/proxy.pac" or self.headers.get("Host") != "127.0.0.1:18763":
            self.send_error(404)
            return
        script = Path(__file__).with_name("proxy.pac").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ns-proxy-autoconfig")
        self.send_header("Content-Length", str(len(script)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(script)

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", 18763), PACHandler).serve_forever()

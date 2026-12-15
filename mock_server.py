import os
from http.server import BaseHTTPRequestHandler, HTTPServer

DATA_FILE = os.environ.get("DATA_FILE", "/app/data/microblog.json")


class MockPlatformHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/profiles":
            with open(DATA_FILE, "rb") as f:
                payload = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8000), MockPlatformHandler).serve_forever()

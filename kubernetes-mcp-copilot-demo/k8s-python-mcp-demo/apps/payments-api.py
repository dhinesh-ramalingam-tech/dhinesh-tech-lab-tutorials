import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

PROVIDER = os.environ.get("PAYMENT_PROVIDER")
if not PROVIDER:
    raise RuntimeError("Missing required environment variable: PAYMENT_PROVIDER")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            data = {"service": "payments-api", "status": "ok"}
        elif self.path == "/payments":
            data = {"provider": PROVIDER, "payments": [{"id": 501, "status": "paid"}]}
        else:
            self.send_error(404)
            return
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print("payments-api listening on port 8080", flush=True)
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()

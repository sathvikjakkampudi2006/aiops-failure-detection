import os
import hmac
import hashlib
import json
import urllib.request
import urllib.error

from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

JENKINS_WEBHOOK = "http://127.0.0.1:8080/github-webhook/"

WEBHOOK_SECRET = (
    Path.home() / ".config/aiops/webhook-secret"
).read_text().strip().encode()

REPOSITORY = "sathvikjakkampudi2006/aiops-failure-detection"


class WebhookProxy(BaseHTTPRequestHandler):

    def do_POST(self):

        if self.path != "/github-webhook/":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            self.send_error(400)
            return

        if length <= 0 or length > 10 * 1024 * 1024:
            self.send_error(400)
            return

        body = self.rfile.read(length)

        signature = self.headers.get("X-Hub-Signature-256", "")

        expected_signature = "sha256=" + hmac.new(
            WEBHOOK_SECRET,
            body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature, expected_signature):
            self.send_error(403, "Invalid webhook signature")
            return

        try:
            payload = json.loads(body)
        except ValueError:
            self.send_error(400)
            return

        if payload.get("repository", {}).get("full_name") != REPOSITORY:
            self.send_error(403, "Unauthorized repository")
            return

        event = self.headers.get("X-GitHub-Event", "")

        if event == "ping":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Webhook verified")
            return

        if event != "push" or payload.get("ref") != "refs/heads/main":
            self.send_response(200)
            self.end_headers()
            return

        headers = {
            key: value
            for key, value in self.headers.items()
            if key.lower().startswith("x-github-")
            or key.lower().startswith("x-hub-signature")
            or key.lower() == "content-type"
        }

        request = urllib.request.Request(
            JENKINS_WEBHOOK,
            data=body,
            headers=headers,
            method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                self.send_response(response.status)
                self.end_headers()
                self.wfile.write(response.read())

            print("Verified GitHub push forwarded to Jenkins", flush=True)

        except urllib.error.HTTPError as error:
            self.send_error(error.code)

        except Exception:
            self.send_error(502)

    def do_GET(self):
        self.send_error(404)


if __name__ == "__main__":

    server = ThreadingHTTPServer(
        ("127.0.0.1", 8085),
        WebhookProxy
    )

    print("Secure GitHub webhook proxy running on port 8085", flush=True)

    server.serve_forever()
    
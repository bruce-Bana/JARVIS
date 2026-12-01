"""Generic OAuth 2.0 Authorization Code + PKCE for providers with official desktop support.

Provider-specific client IDs, endpoints and scopes must come from that provider's
official developer documentation. This helper deliberately does not imitate
private first-party clients or extract tokens from other applications.
"""
import base64
import hashlib
import json
import secrets
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
import webbrowser


def _b64(data):
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def authorize(config, timeout=180):
    """Open the provider consent page and return the token response.

    config keys: client_id, authorization_url, token_url, scope (optional),
    redirect_port (optional). Uses a loopback callback and S256 PKCE.
    """
    client_id = config["client_id"]
    auth_url, token_url = config["authorization_url"], config["token_url"]
    port = int(config.get("redirect_port", 8769))
    redirect_uri = f"http://127.0.0.1:{port}/callback"
    verifier = _b64(secrets.token_bytes(48))
    challenge = _b64(hashlib.sha256(verifier.encode("ascii")).digest())
    state = secrets.token_urlsafe(24)
    result, completed = {}, threading.Event()

    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def do_GET(self):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if not secrets.compare_digest(query.get("state", [""])[0], state):
                self.send_error(400, "OAuth state mismatch")
                return
            if "error" in query:
                result["error"] = query["error"][0]
            else:
                result["code"] = query.get("code", [""])[0]
            body = b"JARVIS sign-in received. You can close this browser tab."
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            completed.set()

    server = HTTPServer(("127.0.0.1", port), Callback)
    server.timeout = 1
    params = {"response_type":"code", "client_id":client_id,
              "redirect_uri":redirect_uri, "scope":config.get("scope",""),
              "state":state, "code_challenge":challenge,
              "code_challenge_method":"S256"}
    url = auth_url + ("&" if "?" in auth_url else "?") + urllib.parse.urlencode(params)
    webbrowser.open(url)
    try:
        deadline = threading.Event()
        import time
        end = time.time() + timeout
        while not completed.is_set() and time.time() < end:
            server.handle_request()
        if not completed.is_set():
            raise TimeoutError("OAuth sign-in timed out")
    finally:
        server.server_close()
    if result.get("error"):
        raise RuntimeError("OAuth authorization failed: " + result["error"])
    if not result.get("code"):
        raise RuntimeError("OAuth provider returned no authorization code")

    payload = urllib.parse.urlencode({
        "grant_type":"authorization_code", "client_id":client_id,
        "code":result["code"], "redirect_uri":redirect_uri,
        "code_verifier":verifier
    }).encode()
    request = urllib.request.Request(token_url, data=payload,
        headers={"Accept":"application/json",
                 "Content-Type":"application/x-www-form-urlencoded"})
    with urllib.request.urlopen(request, timeout=30) as response:
        tokens = json.loads(response.read().decode("utf-8"))
    if not tokens.get("access_token"):
        raise RuntimeError("OAuth token response did not contain access_token")
    # Caller decides how to store this. Keep it in memory unless secure OS storage
    # has been configured by the host application.
    return tokens

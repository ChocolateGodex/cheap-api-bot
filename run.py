#!/usr/bin/env python3
"""
Keepalive launcher for hosts that sleep idle web services.

Run this INSTEAD of `python bot.py` on:
    Render (free web service) · Koyeb · Heroku Eco · Railway (trial)
    Glitch · Replit · any PaaS that kills idle HTTP services

What it does
------------
1. binds a tiny HTTP port (health endpoint) so the platform sees a live service
2. pings its own public URL every N seconds so the platform never marks it idle
3. starts bot.main() in a background thread — same code, unchanged

If KEEPALIVE_URL is not set, it still serves /health but doesn't self-ping
(useful for Fly.io / Render health checks).

Usage
-----
    python run.py

Environment
-----------
    KEEPALIVE_URL   full public URL, e.g. https://mybot.onrender.com
    PORT            port to bind (auto-detected from $PORT on most PaaS)
    KEEPALIVE_INTERVAL  seconds between pings (default 240 = 4 min)
"""

import os
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PING_INTERVAL = int(os.getenv("KEEPALIVE_INTERVAL") or "240")
KEEPALIVE_URL = (os.getenv("KEEPALIVE_URL") or "").strip().rstrip("/")
PORT = int(os.getenv("PORT") or os.getenv("SERVER_PORT") or "8080")

_started_at = time.time()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith(("/health", "/healthz", "/")):
            uptime = int(time.time() - _started_at)
            body = (
                '{"status":"ok","service":"cheap-api-bot",'
                f'"uptime_seconds":{uptime},'
                f'"self_ping":{bool(KEEPALIVE_URL)}}}'
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *_args):
        pass


def _serve():
    try:
        srv = HTTPServer(("0.0.0.0", PORT), Handler)
        print(f"[keepalive] health server on 0.0.0.0:{PORT}", flush=True)
        srv.serve_forever()
    except OSError as e:
        print(f"[keepalive] could not bind :{PORT} — {e}", flush=True)


def _self_ping():
    if not KEEPALIVE_URL:
        print("[keepalive] KEEPALIVE_URL not set — serving /health only", flush=True)
        return
    target = f"{KEEPALIVE_URL}/health"
    print(f"[keepalive] pinging {target} every {PING_INTERVAL}s", flush=True)
    while True:
        time.sleep(PING_INTERVAL)
        try:
            with urllib.request.urlopen(target, timeout=20) as r:
                r.read(64)
        except Exception as e:
            print(f"[keepalive] ping failed: {e}", flush=True)


def _run_bot():
    attempts = 0
    while True:
        try:
            import bot
            bot.main()
            print("[keepalive] bot.main() returned — restarting in 15s", flush=True)
        except SystemExit as e:
            print(f"[keepalive] bot exited: {e}", flush=True)
            attempts += 1
            if attempts >= 3:
                print("[keepalive] 3 failed starts — fix the config, keeping /health up", flush=True)
                while True:
                    time.sleep(3600)
        except Exception:
            import traceback
            traceback.print_exc()
            print("[keepalive] bot crashed — restarting in 15s", flush=True)
        time.sleep(15)


if __name__ == "__main__":
    print("[keepalive] starting", flush=True)
    threading.Thread(target=_serve, daemon=True).start()
    threading.Thread(target=_self_ping, daemon=True).start()
    _run_bot()

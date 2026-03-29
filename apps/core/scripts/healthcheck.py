#!/usr/bin/env python3
"""Simple health check — exits 0 if core is healthy, 1 otherwise."""
import sys
import urllib.request
import os

port = os.environ.get("PORT", "9092")
url = f"http://localhost:{port}/api/v1/health"

try:
    with urllib.request.urlopen(url, timeout=5) as resp:
        if resp.status == 200:
            print(f"OK: {url}")
            sys.exit(0)
        else:
            print(f"FAIL: {url} returned {resp.status}", file=sys.stderr)
            sys.exit(1)
except Exception as exc:
    print(f"FAIL: {url} — {exc}", file=sys.stderr)
    sys.exit(1)

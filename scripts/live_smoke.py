#!/usr/bin/env python3
"""
live_smoke.py: quick read-only check that the deployed SaulGPT stack is up.

Checks (no login, no Groq key, nothing is written):
  1. Backend /api/health answers (waits for a sleeping Space to boot).
  2. /api/health?db=1 reports the database as "ok" (Supabase reachable).
  3. A protected route (/api/chat) refuses anonymous requests with 401.
  4. CORS lets the frontends call the API.
  5. The frontend(s) serve their index page.

Usage:
    python scripts/live_smoke.py
    python scripts/live_smoke.py --api http://localhost:8000 --skip-frontends
Exit code 0 = all passed, 1 = something failed.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request

DEFAULT_API = "https://lvvbaaal-legalgpt-api.hf.space"
FRONTENDS = ["https://legalgpt-india.web.app"]  # add the Clean UI with --frontend once it is deployed
UA = {"User-Agent": "saulgpt-live-smoke/1.0"}


def request(url, method="GET", body=None, headers=None, timeout=60):
    """Return (status, headers, text); HTTP errors are returned, not raised."""
    data = json.dumps(body).encode() if body is not None else None
    hdrs = {**UA, **(headers or {})}
    if data is not None:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8", "replace")


def wait_for_health(api, max_wait):
    deadline = time.time() + max_wait
    last = "no response"
    while time.time() < deadline:
        try:
            status, _, text = request(f"{api}/api/health", timeout=30)
            if status == 200 and json.loads(text).get("status"):
                return True, text
            last = f"HTTP {status}"
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
            last = str(e)
        print(f"   waiting for backend to wake ({last})...")
        time.sleep(10)
    return False, last


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", default=DEFAULT_API)
    ap.add_argument("--max-wait", type=int, default=300, help="seconds to wait for a sleeping backend")
    ap.add_argument("--frontend", action="append", default=[], help="extra frontend URL to check (repeatable)")
    ap.add_argument("--skip-frontends", action="store_true")
    args = ap.parse_args()
    api = args.api.rstrip("/")
    frontends = FRONTENDS + [u.rstrip("/") for u in args.frontend]
    results = []

    def check(name, ok, detail=""):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))

    print(f"Backend: {api}")
    up, info = wait_for_health(api, args.max_wait)
    check("backend /api/health", up, "" if up else info)
    if up:
        try:
            status, _, text = request(f"{api}/api/health?db=1")
            db = json.loads(text).get("db")
            check("database reachable", status == 200 and db == "ok", f"db={db}")
        except Exception as e:
            check("database reachable", False, str(e))

        status, _, _ = request(f"{api}/api/chat", "POST", {"query": "smoke test", "session_id": "smoke"})
        check("anonymous /api/chat is refused", status == 401, f"HTTP {status}")

        origin = frontends[0]
        status, hdrs, _ = request(f"{api}/api/health", "OPTIONS", headers={
            "Origin": origin, "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type"})
        allow = hdrs.get("access-control-allow-origin", "")
        check("CORS preflight from frontend", status in (200, 204) and allow in ("*", origin), f"allow-origin={allow or 'none'}")

    if not args.skip_frontends:
        for url in frontends:
            try:
                status, _, text = request(url, timeout=30)
                check(f"frontend {url}", status == 200 and '<div id="root"' in text, f"HTTP {status}")
            except Exception as e:
                check(f"frontend {url}", False, str(e))

    passed = sum(results)
    print(f"\n{passed}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())

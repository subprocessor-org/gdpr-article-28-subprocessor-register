#!/usr/bin/env python3
"""
maintained.py

Small command-line helper for the subprocessor.org account API (Maintained
plan key). Only endpoints the docs list as built are used.

  list        GET  /v1/me/list                    your current published list
  annex-csv   GET  /v1/me/list.csv                the list shaped for a DPA annex
  pending     GET  /v1/me/pending                 changes waiting on your decision
  approve ID  POST /v1/me/pending/{id}/decision   approve one change (idempotent)
  windows     GET  /v1/windows                    open objection windows, with clause
  watchlist   GET  /v1/watchlist                  vendors you watch

The key is read from the SUBPROCESSOR_API_KEY environment variable and is
never printed. Create keys in Settings -> API on subprocessor.org; they are
scoped to a workspace and shown once.

A live key (sk_live_) can cause notices to be emailed to your customers:
approving a change publishes it and sends the notice. Treat "approve" as the
irreversible step it is.

Response bodies beyond the documented pagination envelope are not published
on the docs page, so this tool prints JSON as returned rather than assuming
field names.

Python 3.8+, standard library only.
"""

import argparse
import datetime as dt
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

API = os.environ.get("SUBPROCESSOR_API_BASE", "https://api.subprocessor.org/v1")
USER_AGENT = "subprocessor-register-guide/1.0 (maintained.py)"

# The docs show paging responses as {"data": [...], "has_more": bool,
# "next_cursor": "..."} and allow limit up to 200, but do not name the request
# parameter that takes the cursor back. Confirm it on
# https://subprocessor.org/docs#pagination and change this one constant.
CURSOR_PARAM = "cursor"
PAGE_LIMIT = 200


def log(msg):
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def key():
    k = os.environ.get("SUBPROCESSOR_API_KEY", "").strip()
    if not k:
        sys.exit("Set SUBPROCESSOR_API_KEY to a Maintained plan key (sk_live_...).")
    return k


def call(method, path, body=None, idempotency_key=None, accept="application/json"):
    url = API + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    for attempt in range(1, 6):
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": "Bearer " + key(),
            "Accept": accept,
            "User-Agent": USER_AGENT,
        })
        if data is not None:
            req.add_header("Content-Type", "application/json")
        if idempotency_key:
            req.add_header("Idempotency-Key", idempotency_key)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                remaining = resp.headers.get("X-RateLimit-Remaining")
                if remaining is not None:
                    log(f"{method} {path}: {resp.status}, rate limit remaining {remaining}")
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            raw = e.read()
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "5") or 5)
                log(f"429 rate limited, waiting {wait}s")
                time.sleep(wait)
                continue
            if 500 <= e.code < 600 and attempt < 5:
                wait = 2 ** attempt
                log(f"{e.code}, retrying in {wait}s (same idempotency key, so no double action)")
                time.sleep(wait)
                continue
            return e.code, raw
        except (OSError, http.client.HTTPException) as e:
            if attempt >= 5:
                sys.exit(f"could not reach the API: {getattr(e, 'reason', e)}")
            wait = 2 ** attempt
            log(f"network error {getattr(e, 'reason', e)}, retrying in {wait}s (same idempotency key, so no double action)")
            time.sleep(wait)
    sys.exit("gave up after repeated rate limiting or server errors")


def explain_error(status, raw):
    try:
        err = json.loads(raw.decode("utf-8")).get("error", {})
    except Exception:
        err = {}
    hint = {
        401: "missing or invalid key",
        403: "key is not scoped to that workspace",
        404: "not tracked, or not yours",
        422: "understood but rejected",
    }.get(status, "")
    parts = [f"HTTP {status}", err.get("type", ""), err.get("message", ""), hint]
    if err.get("request_id"):
        parts.append("request_id " + err["request_id"])
    return " | ".join(p for p in parts if p)


def get_all(path):
    """Follow cursor pagination when the response uses the documented envelope."""
    items, cursor, page = [], None, 0
    while True:
        page += 1
        sep = "&" if "?" in path else "?"
        q = f"{sep}limit={PAGE_LIMIT}" + (f"&{CURSOR_PARAM}={urllib.parse.quote(cursor)}" if cursor else "")
        status, raw = call("GET", path + q)
        if status != 200:
            sys.exit(explain_error(status, raw))
        doc = json.loads(raw.decode("utf-8"))
        if not (isinstance(doc, dict) and "data" in doc):
            return doc  # not a paged response: return as is
        items.extend(doc.get("data") or [])
        log(f"{path}: page {page}, {len(items)} items so far")
        if not doc.get("has_more") or not doc.get("next_cursor"):
            return {"data": items, "has_more": False}
        cursor = doc["next_cursor"]


def show(doc):
    print(json.dumps(doc, indent=2, ensure_ascii=False))


def cmd_list(_):
    show(get_all("/me/list"))


def cmd_annex_csv(args):
    status, raw = call("GET", "/me/list.csv", accept="text/csv")
    if status != 200:
        sys.exit(explain_error(status, raw))
    out = args.out or f"dpa-annex-{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')}.csv"
    with open(out, "wb") as f:
        f.write(raw)
    log(f"Saved {len(raw)} bytes to {out}")


def cmd_pending(_):
    show(get_all("/me/pending"))


def cmd_approve(args):
    # The only decision value shown verbatim in the docs is "approve". The docs
    # also describe hold and send-back-to-reviewer, but do not print their
    # values; use the UI for those until they are documented.
    ikey = args.idempotency_key or str(uuid.uuid4())
    log(f"Approving {args.id} with Idempotency-Key {ikey}")
    log("Approval publishes the change and sends the notice to your subscribers.")
    status, raw = call("POST", f"/me/pending/{urllib.parse.quote(args.id)}/decision",
                       body={"decision": "approve"}, idempotency_key=ikey)
    if status == 409:
        log("409: already decided or already published. The docs say to treat this as success.")
        return
    if status not in (200, 201, 202):
        sys.exit(explain_error(status, raw))
    try:
        show(json.loads(raw.decode("utf-8")))
    except Exception:
        print(raw.decode("utf-8", "replace"))


def cmd_windows(_):
    show(get_all("/windows"))


def cmd_watchlist(_):
    show(get_all("/watchlist"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    p = sub.add_parser("annex-csv")
    p.add_argument("--out", help="file to write (default dpa-annex-YYYY-MM-DD.csv)")
    p.set_defaults(fn=cmd_annex_csv)
    sub.add_parser("pending").set_defaults(fn=cmd_pending)
    p = sub.add_parser("approve")
    p.add_argument("id", help="pending change id, as returned by 'pending' (for example ch_8e12)")
    p.add_argument("--idempotency-key", help="reuse a key to retry the same approval safely")
    p.set_defaults(fn=cmd_approve)
    sub.add_parser("windows").set_defaults(fn=cmd_windows)
    sub.add_parser("watchlist").set_defaults(fn=cmd_watchlist)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()

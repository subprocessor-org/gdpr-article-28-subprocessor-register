#!/usr/bin/env python3
"""
snapshot.py

Keeps a dated local change log of vendors' sub-processor lists, using the
public subprocessor.org register API (no key, no account).

For each vendor domain:
  1. Conditional read of GET /v1/register/{domain}, sending back the last ETag.
     A 304 means the entity set has not changed; it is still logged as a check,
     because "we looked on this date and nothing had moved" is evidence too.
     The docs state 304s do not count against the rate limit.
  2. On a 200, the response is saved as a dated snapshot and its entity set is
     compared with the previous snapshot. Differences are appended to
     change-log.csv as added / removed / country_changed / purpose_changed.

With --as-of YYYY-MM-DD it instead saves the list as it stood on that date
(GET /v1/register/{domain}/history?at=...) without touching the change log:
use it to reconstruct the state at the start of an audit period.

Only fields published on https://subprocessor.org/docs are relied on:
company, verified_at, entity_hash, count, source, reviewed, entities[].name,
entities[].purpose, entities[].country, entities[].first_seen. Unknown fields
are kept in the saved snapshot and otherwise ignored.

A rename shows up here as one "removed" plus one "added". subprocessor.org's
own detector matches renames; a local diff cannot, so a person should read
any removed/added pair on the same day as a possible rename.

Output layout (under --out):
  checks.csv                    one row per check, including 304s
  change-log.csv                one row per detected movement
  state.json                    last ETag and entity_hash per domain
  snapshots/<domain>/<UTC timestamp>.json
  snapshots/<domain>/as-of-<date>.json

Python 3.8+, standard library only.
"""

import argparse
import csv
import datetime as dt
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("SUBPROCESSOR_API_BASE", "https://api.subprocessor.org/v1")
USER_AGENT = "subprocessor-register-guide/1.0 (snapshot.py)"
MAX_RETRIES = 5

CHECK_FIELDS = ["checked_at_utc", "domain", "http", "result", "entity_hash", "verified_at", "request_id"]
CHANGE_FIELDS = [
    "detected_at_utc", "subject", "change", "entity", "old_value", "new_value",
    "seen_in", "record_source", "reviewed", "entity_hash_before", "entity_hash_after",
    "verified_at",
]


def log(msg):
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def utc_now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def read_domains(path):
    domains = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                domains.append(line.lower())
    return domains


def request(url, etag=None):
    """GET with conditional read and 429/5xx handling.
    Returns (status, headers, body_bytes)."""
    attempt = 0
    while True:
        attempt += 1
        req = urllib.request.Request(url, headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        })
        if etag:
            req.add_header("If-None-Match", etag)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            body = e.read()
            if e.code == 304:
                return 304, e.headers, b""
            if e.code == 429 and attempt <= MAX_RETRIES:
                wait = int(e.headers.get("Retry-After", "5") or 5)
                log(f"429 rate limited, waiting {wait}s (attempt {attempt})")
                time.sleep(wait)
                continue
            if 500 <= e.code < 600 and attempt <= MAX_RETRIES:
                wait = 2 ** attempt
                log(f"{e.code} from API, retrying in {wait}s (attempt {attempt})")
                time.sleep(wait)
                continue
            return e.code, e.headers, body
        except (OSError, http.client.HTTPException) as e:
            if attempt <= MAX_RETRIES:
                wait = 2 ** attempt
                log(f"network error {getattr(e, 'reason', e)}, retrying in {wait}s")
                time.sleep(wait)
                continue
            raise


def error_details(body):
    try:
        err = json.loads(body.decode("utf-8")).get("error", {})
        return err.get("type", ""), err.get("message", ""), err.get("request_id", "")
    except Exception:
        return "", "", ""


def entity_map(doc):
    """name(lower) -> {name, purpose, country}"""
    out = {}
    for e in doc.get("entities") or []:
        if not isinstance(e, dict):
            continue
        name = (e.get("name") or "").strip()
        if not name:
            continue
        out[name.lower()] = {
            "name": name,
            "purpose": (e.get("purpose") or "").strip(),
            "country": (e.get("country") or "").strip(),
        }
    return out


def append_csv(path, fields, rows):
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow(r)


def latest_snapshot(folder):
    if not os.path.isdir(folder):
        return None
    files = [n for n in os.listdir(folder) if n.endswith(".json") and not n.startswith("as-of-")]
    if not files:
        return None
    files.sort(key=lambda n: (os.path.getmtime(os.path.join(folder, n)), n))
    with open(os.path.join(folder, files[-1]), encoding="utf-8") as f:
        return json.load(f)


def diff(prev, cur, meta):
    rows = []
    before, after = entity_map(prev), entity_map(cur)
    for key in sorted(set(after) - set(before)):
        e = after[key]
        rows.append(dict(meta, change="added", entity=e["name"], old_value="",
                         new_value=f"{e['purpose']} | {e['country']}"))
    for key in sorted(set(before) - set(after)):
        e = before[key]
        rows.append(dict(meta, change="removed", entity=e["name"],
                         old_value=f"{e['purpose']} | {e['country']}", new_value=""))
    for key in sorted(set(before) & set(after)):
        b, a = before[key], after[key]
        if b["country"] != a["country"]:
            rows.append(dict(meta, change="country_changed", entity=a["name"],
                             old_value=b["country"], new_value=a["country"]))
        if b["purpose"] != a["purpose"]:
            rows.append(dict(meta, change="purpose_changed", entity=a["name"],
                             old_value=b["purpose"], new_value=a["purpose"]))
    return rows


def run_as_of(domains, out, at):
    for domain in domains:
        url = f"{API}/register/{urllib.parse.quote(domain)}/history?at={urllib.parse.quote(at)}"
        status, _headers, body = request(url)
        if status != 200:
            etype, msg, rid = error_details(body)
            log(f"{domain}: HTTP {status} {etype} {msg} {rid}".rstrip())
            continue
        folder = os.path.join(out, "snapshots", domain)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"as-of-{at}.json")
        with open(path, "wb") as f:
            f.write(body)
        doc = json.loads(body.decode("utf-8"))
        log(f"{domain}: saved list as of {at} ({len(entity_map(doc))} entities) to {path}")


def run_snapshot(domains, out):
    os.makedirs(out, exist_ok=True)
    state_path = os.path.join(out, "state.json")
    state = {}
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)

    checks, changes = [], []
    for domain in domains:
        now = utc_now()
        stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        prior = state.get(domain, {})
        url = f"{API}/register/{urllib.parse.quote(domain)}"
        status, headers, body = request(url, etag=prior.get("etag"))

        if status == 304:
            log(f"{domain}: unchanged (304), entity_hash {prior.get('entity_hash', '')}")
            checks.append({"checked_at_utc": stamp, "domain": domain, "http": 304, "result": "unchanged",
                           "entity_hash": prior.get("entity_hash", ""), "verified_at": prior.get("verified_at", ""),
                           "request_id": ""})
            continue

        if status != 200:
            etype, msg, rid = error_details(body)
            result = "not_tracked" if status == 404 else f"error:{etype or status}"
            log(f"{domain}: HTTP {status} {etype} {msg} {rid}".rstrip())
            checks.append({"checked_at_utc": stamp, "domain": domain, "http": status, "result": result,
                           "entity_hash": "", "verified_at": "", "request_id": rid})
            continue

        doc = json.loads(body.decode("utf-8"))
        entity_hash = doc.get("entity_hash", "")
        etag = headers.get("ETag") or (f'"{entity_hash}"' if entity_hash else None)

        folder = os.path.join(out, "snapshots", domain)
        prev = latest_snapshot(folder)
        os.makedirs(folder, exist_ok=True)

        if prev is not None and prev.get("entity_hash") == entity_hash and entity_hash:
            result = "unchanged"
        else:
            result = "first_snapshot" if prev is None else "changed"
            name = now.strftime("%Y%m%dT%H%M%SZ")
            path = os.path.join(folder, name + ".json")
            n = 1
            while os.path.exists(path):
                n += 1
                path = os.path.join(folder, f"{name}-{n}.json")
            with open(path, "wb") as f:
                f.write(body)

        if result == "changed":
            meta = {
                "detected_at_utc": stamp,
                "subject": domain,
                "seen_in": "subprocessor.org register API",
                "record_source": doc.get("source", ""),
                "reviewed": {True: "true", False: "false"}.get(doc.get("reviewed"), ""),
                "entity_hash_before": prev.get("entity_hash", ""),
                "entity_hash_after": entity_hash,
                "verified_at": doc.get("verified_at", ""),
            }
            rows = diff(prev, doc, meta)
            changes.extend(rows)
            log(f"{domain}: CHANGED {prev.get('entity_hash', '')} -> {entity_hash}, {len(rows)} movements")
        else:
            log(f"{domain}: {result.replace('_', ' ')} ({len(entity_map(doc))} entities, "
                f"source={doc.get('source', '?')})")

        checks.append({"checked_at_utc": stamp, "domain": domain, "http": 200, "result": result,
                       "entity_hash": entity_hash, "verified_at": doc.get("verified_at", ""),
                       "request_id": ""})
        state[domain] = {"etag": etag, "entity_hash": entity_hash, "verified_at": doc.get("verified_at", "")}

    append_csv(os.path.join(out, "checks.csv"), CHECK_FIELDS, checks)
    if changes:
        append_csv(os.path.join(out, "change-log.csv"), CHANGE_FIELDS, changes)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)
    log(f"Done: {len(checks)} checks, {len(changes)} movements logged under {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--domains", required=True, help="text file, one vendor domain per line")
    ap.add_argument("--out", default="register-data", help="output folder (default: register-data)")
    ap.add_argument("--as-of", help="YYYY-MM-DD: save each list as it stood on that date instead")
    args = ap.parse_args()

    domains = read_domains(args.domains)
    if not domains:
        sys.exit("no domains found in " + args.domains)

    if args.as_of:
        try:
            dt.date.fromisoformat(args.as_of)
        except ValueError:
            sys.exit("--as-of must be YYYY-MM-DD")
        run_as_of(domains, args.out, args.as_of)
    else:
        run_snapshot(domains, args.out)


if __name__ == "__main__":
    main()

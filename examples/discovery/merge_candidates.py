#!/usr/bin/env python3
"""
merge_candidates.py

Builds ONE candidate pool from several discovery sources, keeping the source
of every signal, and writes a draft register for a person to review.

Inputs
  --candidates FILE   CSV from collect-candidates.sh (source,signal,value).
                      Repeatable.
  --spreadsheet FILE  Your own vendor spreadsheet or procurement export (CSV).
                      Repeatable. Use --name-column to say which column holds
                      the vendor name.
  --aliases FILE      CSV with columns pattern,entity. A signal matches when
                      the pattern equals the value, or the value ends with
                      "." + pattern (so "sendgrid.net" matches
                      "u123.wl.sendgrid.net"), or, for spreadsheet names, the
                      comparison is case-insensitive equality.

Output
  --out FILE          Draft register CSV. One row per entity (or per unmatched
                      signal), with every source that produced it. Nothing in
                      the output is decided: in_scope, scope_reason and
                      scope_decided_by are left blank on purpose.

Nothing here replaces the review step. Its only job is to make sure the
reviewer sees every candidate once, with its evidence attached.

Python 3.8+, standard library only.
"""

import argparse
import csv
import datetime as dt
import sys
from collections import OrderedDict


def log(msg):
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", file=sys.stderr)


def load_aliases(path):
    aliases = []
    if not path:
        return aliases
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            pattern = (row.get("pattern") or "").strip().lower()
            entity = (row.get("entity") or "").strip()
            if pattern and entity:
                aliases.append((pattern, entity))
    # Longest pattern first, so specific mappings win over general ones.
    aliases.sort(key=lambda a: len(a[0]), reverse=True)
    log(f"Loaded {len(aliases)} alias patterns from {path}")
    return aliases


def match_entity(value, aliases, is_name=False):
    v = value.strip().lower().rstrip(".")
    for pattern, entity in aliases:
        if v == pattern:
            return entity, pattern
        if not is_name and v.endswith("." + pattern):
            return entity, pattern
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--candidates", action="append", default=[], help="collector CSV (repeatable)")
    ap.add_argument("--spreadsheet", action="append", default=[], help="your vendor CSV (repeatable)")
    ap.add_argument("--name-column", default="name", help="vendor name column in --spreadsheet files")
    ap.add_argument("--aliases", help="pattern,entity CSV")
    ap.add_argument("--out", required=True, help="draft register CSV to write")
    args = ap.parse_args()

    if not args.candidates and not args.spreadsheet:
        ap.error("give at least one --candidates or --spreadsheet file")

    aliases = load_aliases(args.aliases)
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    # key -> {"entity", "matched_by", "sources": set, "signals": OrderedDict}
    pool = OrderedDict()

    def add(key, entity, matched_by, source, signal_text):
        row = pool.setdefault(key, {
            "entity": entity,
            "matched_by": matched_by,
            "sources": set(),
            "signals": OrderedDict(),
        })
        row["sources"].add(source)
        row["signals"][signal_text] = True

    signals_read = 0

    for path in args.candidates:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                source = (row.get("source") or "").strip()
                signal = (row.get("signal") or "").strip()
                value = (row.get("value") or "").strip()
                if not value:
                    continue
                signals_read += 1
                if source == "legal":
                    # Legal pages are places to read, not entities.
                    add("legal-page:" + value, "", "", "legal", value)
                    continue
                entity, pattern = match_entity(value, aliases)
                key = ("entity:" + entity.lower()) if entity else ("unmatched:" + value.lower())
                add(key, entity or "", pattern or "", source, f"{signal}={value}")
        log(f"Read {path}")

    for path in args.spreadsheet:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if args.name_column not in (reader.fieldnames or []):
                sys.exit(f"{path}: no column named '{args.name_column}' (have: {reader.fieldnames})")
            for row in reader:
                name = (row.get(args.name_column) or "").strip()
                if not name:
                    continue
                signals_read += 1
                entity, pattern = match_entity(name, aliases, is_name=True)
                entity = entity or name
                add("entity:" + entity.lower(), entity, pattern or "spreadsheet name", "spreadsheet", f"name={name}")
        log(f"Read {path}")

    fields = [
        "entity_legal_name", "review_status", "matched_by", "sources", "signals",
        "first_seen_utc", "in_scope", "scope_reason", "scope_decided_by",
    ]
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for key, row in pool.items():
            if key.startswith("legal-page:"):
                status = "read_this_page"
            elif not row["entity"]:
                status = "needs_review"
            else:
                status = "candidate"
            w.writerow({
                "entity_legal_name": row["entity"],
                "review_status": status,
                "matched_by": row["matched_by"],
                "sources": "; ".join(sorted(row["sources"])),
                "signals": "; ".join(row["signals"].keys()),
                "first_seen_utc": today,
                "in_scope": "",
                "scope_reason": "",
                "scope_decided_by": "",
            })

    counts = {"candidate": 0, "needs_review": 0, "read_this_page": 0}
    for key, row in pool.items():
        if key.startswith("legal-page:"):
            counts["read_this_page"] += 1
        elif row["entity"]:
            counts["candidate"] += 1
        else:
            counts["needs_review"] += 1
    log(f"{signals_read} signals -> {counts['candidate']} named candidates, "
        f"{counts['needs_review']} unmatched signals, {counts['read_this_page']} legal pages to read")
    log(f"Wrote {args.out}. Every row still needs a person's decision.")


if __name__ == "__main__":
    main()

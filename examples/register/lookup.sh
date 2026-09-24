#!/usr/bin/env bash
# lookup.sh
#
# The public subprocessor.org register API with nothing but curl.
# No key and no account are needed for any call in this file.
# Endpoints are as published on https://subprocessor.org/docs
#
# Usage:
#   ./lookup.sh atlassian.com                 current list, then a conditional re-read
#   ./lookup.sh atlassian.com 2025-09-25      the list as it stood on that date
#
# If jq is installed the JSON is pretty-printed; otherwise it is shown raw.

set -uo pipefail

API="${SUBPROCESSOR_API_BASE:-https://api.subprocessor.org/v1}"
domain="${1:-atlassian.com}"
at="${2:-}"

log() { echo "[$(date '+%H:%M:%S')] $*" >&2; }
pretty() { if command -v jq >/dev/null 2>&1; then jq .; else cat; echo; fi; }

# 1. One business: current list, count, verification stamp, entity_hash --------
log "GET /register/$domain"
headers="$(mktemp)"
curl -sS -D "$headers" "$API/register/$domain" | pretty
etag="$(tr -d '\r' < "$headers" | grep -i '^etag:' | cut -d' ' -f2-)"
log "ETag: ${etag:-none}"

# 2. Conditional re-read: an unchanged list answers 304 with no body -----------
#    Per the docs, 304s do not count against the rate limit.
if [[ -n "$etag" ]]; then
  log "Conditional re-read with If-None-Match"
  curl -sS -o /dev/null -w '[%{http_code}] ' -H "If-None-Match: $etag" "$API/register/$domain"
  echo
fi
rm -f "$headers"

# 3. Dated change history: additions, removals, relocations, renames ----------
log "GET /register/$domain/changes?limit=20"
curl -sS "$API/register/$domain/changes?limit=20" | pretty

# 4. The list exactly as it stood on a past date ------------------------------
if [[ -n "$at" ]]; then
  log "GET /register/$domain/history?at=$at"
  curl -sS "$API/register/$domain/history?at=$at" | pretty
fi

# 5. Atom feed for this one business (for a feed reader or a bot) -------------
log "Atom feed URL: $API/register/$domain/feed.atom"

# 6. Other public endpoints, for reference ------------------------------------
#   Search every business tracked:
#     curl -sS "$API/register/companies"
#   The sub-processor index:
#     curl -sS "$API/entities"
#   Every business naming one entity (slug as returned by /entities):
#     curl -sS "$API/entities/<slug>/named-by"
#   Global feed of list movements:
#     curl -sS "$API/changes"
#   Verify a ledger row against the hash chain (public, deliberately):
#     curl -sS "$API/ledger/<row>"

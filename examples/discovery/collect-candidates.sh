#!/usr/bin/env bash
# collect-candidates.sh
#
# Collects sub-processor CANDIDATES for a domain you control from three of the
# six discovery sources described in the guide:
#   1. Mail and DNS records: MX, SPF includes, DMARC report addresses, CNAMEs
#   2. Response headers: every host allowed by content-security-policy
#   3. Legal pages: which common privacy / sub-processor paths respond (for a
#      person to read; this script does not interpret legal text)
#
# Output: CSV on stdout with columns source,signal,value
# Progress messages go to stderr with a timestamp.
#
# Only run this against domains you control.
#
# Usage:
#   ./collect-candidates.sh example.com > candidates-dns-headers.csv
#   SUBDOMAINS="www app mail help" ./collect-candidates.sh example.com
#
# Requires: bash, dig, curl

set -uo pipefail

domain="${1:-}"
if [[ -z "$domain" ]]; then
  echo "usage: $0 example.com" >&2
  exit 2
fi

for tool in dig curl; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "missing required tool: $tool" >&2
    exit 1
  fi
done

log() { echo "[$(date '+%H:%M:%S')] $*" >&2; }

# Subdomains commonly pointed at vendors by CNAME.
SUBDOMAINS="${SUBDOMAINS:-www app mail email em help support status docs links click track go info news}"

# Legal paths worth a human read if they exist.
LEGAL_PATHS="/privacy /privacy-policy /legal/privacy /subprocessors /sub-processors /legal/subprocessors /legal/sub-processors /dpa /legal/dpa /trust /security"

UA="subprocessor-register-guide/1.0 (candidate collector)"

emit() {
  # emit source signal value ; strips trailing dots and quotes, skips empties
  local v="${3%.}"
  v="${v//\"/}"
  [[ -n "$v" ]] && printf '%s,%s,%s\n' "$1" "$2" "$v"
}

echo "source,signal,value"

# 1. MX -----------------------------------------------------------------------
log "MX records for $domain"
while read -r _prio host; do
  emit dns mx "$host"
done < <(dig +short MX "$domain" 2>/dev/null)

# 2. SPF includes and redirects --------------------------------------------------
log "SPF record for $domain"
spf="$(dig +short TXT "$domain" 2>/dev/null | tr -d '"' | grep -i 'v=spf1' || true)"
for term in $spf; do
  case "$term" in
    include:*)  emit dns spf "${term#include:}" ;;
    redirect=*) emit dns spf "${term#redirect=}" ;;
  esac
done

# 3. DMARC report destinations -------------------------------------------------
log "DMARC record for _dmarc.$domain"
dmarc="$(dig +short TXT "_dmarc.$domain" 2>/dev/null | tr -d '"' || true)"
if [[ -n "$dmarc" ]]; then
  # rua=mailto:a@x.com,mailto:b@y.com ; ruf=...
  echo "$dmarc" | tr '[:upper:]' '[:lower:]' | tr ';' '\n' | grep -E '^[[:space:]]*ru[af]=' | tr ',' '\n' \
    | grep -oE 'mailto:[^@]+@[^,; ]+' | sed -E 's/^mailto:[^@]+@//' \
    | while read -r rd; do
        [[ "$rd" == "$domain" || "$rd" == *".$domain" ]] && continue
        emit dns dmarc-report "$rd"
      done
fi

# 4. CNAMEs on common subdomains ------------------------------------------------
for sub in $SUBDOMAINS; do
  target="$(dig +short CNAME "$sub.$domain" 2>/dev/null | head -n 1)"
  if [[ -n "$target" ]]; then
    log "CNAME $sub.$domain -> $target"
    emit dns "cname:$sub" "$target"
  fi
done

# 5. content-security-policy hosts ---------------------------------------------
for origin in "https://$domain" "https://www.$domain"; do
  log "Headers for $origin"
  csp="$(curl -sS -L -o /dev/null -D - -A "$UA" --max-time 20 "$origin" 2>/dev/null \
        | tr -d '\r' | grep -i '^content-security-policy:' | cut -d':' -f2- || true)"
  [[ -z "$csp" ]] && continue
  # Each directive: name value value ...
  echo "$csp" | tr ';' '\n' | while read -r directive values; do
    [[ -z "${directive:-}" ]] && continue
    for v in $values; do
      case "$v" in
        \'*|data:|blob:|mediastream:|filesystem:|\*|https:|http:|wss:|ws:) continue ;;
      esac
      host="${v#*://}"      # drop scheme
      host="${host%%/*}"    # drop path
      host="${host%%:*}"    # drop port
      host="${host#\*.}"    # drop leading wildcard
      [[ "$host" == "$domain" || "$host" == *".$domain" ]] && continue
      emit headers "csp:$directive" "$host"
    done
  done
done

# 6. Legal pages that respond ---------------------------------------------------
for path in $LEGAL_PATHS; do
  url="https://$domain$path"
  code="$(curl -sS -o /dev/null -w '%{http_code}' -A "$UA" --max-time 15 "$url" 2>/dev/null || echo 000)"
  if [[ "$code" == "200" ]]; then
    log "Legal page found: $url"
    emit legal page "$url"
  fi
done

log "Done. Every row above is a candidate for a person to review, not a sub-processor."

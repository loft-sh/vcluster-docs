#!/usr/bin/env bash
#
# anthropic-identity-token.sh: keep TOKEN_FILE holding a fresh GitHub identity
# token for the Anthropic audience, so the release readiness job can sign in
# to the Docs Team workspace without a key (DOC-2095).
#
# Each token is exchanged once and the exchange is capped at the token's
# expiry, so a session longer than one token needs a new one on every
# refresh; the Anthropic SDK re-reads the file. ONCE=true writes one token
# and exits (run it first, so the file exists before ai-step starts); without
# ONCE the loop runs in the background for the rest of the job.
#
# Copied from loft-sh/github-actions .github/actions/flake-autopilot/
# refresh-token.sh, which no shared action exposes yet. Keep the two in step.
#
# Inputs (env):
#   TOKEN_FILE                      where to write the token
#   AUDIENCE                        default https://api.anthropic.com
#   ACTIONS_ID_TOKEN_REQUEST_URL    set by GitHub when the job has
#   ACTIONS_ID_TOKEN_REQUEST_TOKEN  `id-token: write`

set -euo pipefail
umask 077

file="${TOKEN_FILE:?TOKEN_FILE is required}"
audience="${AUDIENCE:-https://api.anthropic.com}"
echo $$ >"$file.pid"

mint() {
  curl -sSf -H "Authorization: bearer ${ACTIONS_ID_TOKEN_REQUEST_TOKEN:?}" \
    "${ACTIONS_ID_TOKEN_REQUEST_URL:?}&audience=${audience}" | jq -r '.value // empty'
}

# Seconds the token lives, from its own claims; 0 when they cannot be read, the loop then refreshes every 30s.
lifetime() {
  { printf '%s' "$1" | cut -d. -f2 | tr '_-' '/+' | { read -r p; printf '%s%s' "$p" "$(printf '%*s' $(( (4 - ${#p} % 4) % 4 )) '' | tr ' ' '=')"; } \
    | base64 -d 2>/dev/null | jq -r '((.exp // 0) - (.iat // 0))' 2>/dev/null; } || echo 0
}

first=true
while true; do
  if token="$(mint)" && [[ "$token" == ey* ]]; then
    printf '%s' "$token" >"$file.tmp" && mv "$file.tmp" "$file"
    seconds="$(lifetime "$token")"
    [[ "$seconds" =~ ^[0-9]+$ ]] || seconds=0
    interval=$(( seconds / 2 ))
    (( interval > 120 )) && interval=120
    (( interval < 30 )) && interval=30
    if [[ "$first" == true ]]; then
      # Only the one-pass run writes to a step's stdout, where the runner reads the mask; the loop's log is a file.
      [[ "${ONCE:-}" == true ]] && echo "::add-mask::$token"
      if (( seconds > 0 )); then
        echo "identity token valid for ${seconds}s; refreshing every ${interval}s"
      else
        echo "::warning::identity token lifetime could not be read from its claims; refreshing every ${interval}s"
      fi
      [[ "${ONCE:-}" == true ]] && exit 0
      first=false
    fi
  else
    echo "::warning::identity token refresh failed; retrying in 30s"
    [[ "${ONCE:-}" == true ]] && exit 1
    interval=30
  fi
  sleep "$interval"
done

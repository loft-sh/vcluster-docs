#!/usr/bin/env bash
#
# post-readiness-report.sh: post the release readiness agent's report to
# #docs, or a short failure notice when the agent gave no report (DOC-2095).
#
# The ai-step action runs the agent and writes its JSON reply,
# {"text": "<Slack report>"}, to a file. This script reads that file and
# posts the text through the #docs incoming webhook.
#
# vcluster-docs is public, so its Actions logs are public too. Nothing here
# prints the report or the webhook URL; the log says only what was posted.
#
# Inputs (env):
#   CONCLUSION    ai-step's conclusion output: success | failed | skipped | ""
#   RESULT_FILE   ai-step's result-file output (may be empty or missing)
#   PRODUCT       vCluster | vCluster Platform
#   VERSION       Released version, e.g. v0.39.0-rc.1
#   WEBHOOK_URL   Slack incoming webhook for #docs (may be unset)
#
# Exits 0 when it posted something, or when no webhook is set (forks and
# pre-provisioning, matching ci-test-notify). Exits 1 when the post fails.

set -euo pipefail

product="${PRODUCT:?PRODUCT is required}"
version="${VERSION:?VERSION is required}"

if [[ -z "${WEBHOOK_URL:-}" ]]; then
    echo "::warning::no #docs webhook is set; nothing posted"
    exit 0
fi

payload="$(mktemp)"
trap 'rm -f "$payload"' EXIT

kind="report"
if [[ "${CONCLUSION:-}" != "success" ]] || [[ -z "${RESULT_FILE:-}" ]] ||
    ! jq -e '.text | type == "string" and length > 0' "$RESULT_FILE" >/dev/null 2>&1; then
    kind="failure notice"
    echo "no report from the agent (ai-step conclusion: '${CONCLUSION:-}')"
fi

if [[ "$kind" == "report" ]]; then
    jq '{text: .text}' "$RESULT_FILE" >"$payload"
else
    jq -n --arg product "$product" --arg version "$version" '{text: (
        "*Docs readiness check for \($product) \($version) did not finish.*\n" +
        "Run it by hand: `@vCluster Claude Bot docs readiness check for \($product) \($version)`"
    )}' >"$payload"
fi

if ! curl -sS --fail --max-time 30 -o /dev/null \
    -H 'Content-Type: application/json' --data-binary "@$payload" \
    "$WEBHOOK_URL" 2>/dev/null; then
    echo "::error::posting the readiness ${kind} to #docs failed"
    exit 1
fi

echo "posted the readiness ${kind} for ${product} ${version} to #docs"

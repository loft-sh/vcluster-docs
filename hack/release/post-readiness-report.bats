#!/usr/bin/env bats

# curl is replaced by a stub on PATH that saves the payload it was given and
# exits with $CURL_EXIT, so no test reaches Slack.

setup() {
    SCRIPT="${BATS_TEST_DIRNAME}/post-readiness-report.sh"
    STUBS="${BATS_TEST_TMPDIR}/bin"
    mkdir -p "$STUBS"
    cat >"$STUBS/curl" <<'EOF'
#!/usr/bin/env bash
for arg in "$@"; do
    case "$arg" in
        @*) cp "${arg#@}" "$BATS_TEST_TMPDIR/payload.json" ;;
    esac
done
exit "${CURL_EXIT:-0}"
EOF
    chmod +x "$STUBS/curl"
    export PATH="$STUBS:$PATH"
    export PRODUCT="vCluster Platform" VERSION="v5.0.0-rc.1"
    export WEBHOOK_URL="https://hooks.slack.invalid/services/T/B/secret"
    RESULT="${BATS_TEST_TMPDIR}/result.json"
    REPORT=$'*Verdict:* v5.0.0-rc.1 is a verified RC.\n*Open documentation*\n• <https://example.invalid/1|DOC-1> "quoted"'
    jq -n --arg t "$REPORT" '{text: $t}' >"$RESULT"
}

payload_text() {
    jq -r '.text' "$BATS_TEST_TMPDIR/payload.json"
}

@test "a successful run posts the report text unchanged" {
    CONCLUSION=success RESULT_FILE="$RESULT" run "$SCRIPT"
    [ "$status" -eq 0 ]
    [ "$(payload_text)" == "$REPORT" ]
    [[ "$output" == *"posted the readiness report for vCluster Platform v5.0.0-rc.1"* ]]
}

@test "the log never contains the report or the webhook URL" {
    CONCLUSION=success RESULT_FILE="$RESULT" run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$output" != *"Verdict"* ]]
    [[ "$output" != *"example.invalid"* ]]
    [[ "$output" != *"hooks.slack.invalid"* ]]
}

@test "a failed run posts a failure notice that points to the on-demand check" {
    CONCLUSION=failed RESULT_FILE="" run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$(payload_text)" == *"did not finish"* ]]
    [[ "$(payload_text)" == *"@vCluster Claude Bot docs readiness check for vCluster Platform v5.0.0-rc.1"* ]]
    [[ "$output" == *"posted the readiness failure notice"* ]]
}

@test "a skipped agent step posts a failure notice" {
    CONCLUSION="" RESULT_FILE="" run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$(payload_text)" == *"did not finish"* ]]
}

@test "success with a missing, empty or malformed result posts a failure notice" {
    for body in '' '{"text": ""}' '{"text": 3}' 'not json'; do
        printf '%s' "$body" >"$RESULT"
        CONCLUSION=success RESULT_FILE="$RESULT" run "$SCRIPT"
        [ "$status" -eq 0 ]
        [[ "$(payload_text)" == *"did not finish"* ]]
    done
    CONCLUSION=success RESULT_FILE="${BATS_TEST_TMPDIR}/missing.json" run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$(payload_text)" == *"did not finish"* ]]
}

@test "no webhook warns and posts nothing" {
    WEBHOOK_URL="" CONCLUSION=success RESULT_FILE="$RESULT" run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$output" == *"::warning::"* ]]
    [ ! -e "$BATS_TEST_TMPDIR/payload.json" ]
}

@test "a failed post exits 1 without printing the report" {
    CURL_EXIT=22 CONCLUSION=success RESULT_FILE="$RESULT" run "$SCRIPT"
    [ "$status" -eq 1 ]
    [[ "$output" == *"::error::posting the readiness report to #docs failed"* ]]
    [[ "$output" != *"Verdict"* ]]
}

#!/usr/bin/env bats

# curl is replaced by a stub on PATH that prints $CURL_BODY and exits with
# $CURL_EXIT, standing in for GitHub's identity token endpoint. Every test
# uses ONCE=true, so the script mints one token and exits.

b64url() {
    printf '%s' "$1" | base64 | tr -d '=\n' | tr '/+' '_-'
}

setup() {
    SCRIPT="${BATS_TEST_DIRNAME}/anthropic-identity-token.sh"
    STUBS="${BATS_TEST_TMPDIR}/bin"
    mkdir -p "$STUBS"
    cat >"$STUBS/curl" <<'EOF'
#!/usr/bin/env bash
printf '%s' "${CURL_BODY:-}"
exit "${CURL_EXIT:-0}"
EOF
    chmod +x "$STUBS/curl"
    export PATH="$STUBS:$PATH"
    export ONCE=true
    export TOKEN_FILE="${BATS_TEST_TMPDIR}/token"
    export ACTIONS_ID_TOKEN_REQUEST_URL="https://token.invalid/?x=1"
    export ACTIONS_ID_TOKEN_REQUEST_TOKEN="request-token"
    TOKEN="eyJhbGciOiJSUzI1NiJ9.$(b64url '{"iat":1000,"exp":1300}').sig"
}

@test "writes the token, masks it and reports its lifetime" {
    CURL_BODY="{\"value\":\"$TOKEN\"}" run "$SCRIPT"
    [ "$status" -eq 0 ]
    [ "$(cat "$TOKEN_FILE")" == "$TOKEN" ]
    [[ "$output" == *"::add-mask::$TOKEN"* ]]
    [[ "$output" == *"identity token valid for 300s; refreshing every 120s"* ]]
}

@test "the token file is readable only by the job user" {
    CURL_BODY="{\"value\":\"$TOKEN\"}" run "$SCRIPT"
    [ "$status" -eq 0 ]
    [ "$(find "$TOKEN_FILE" -perm 600 | wc -l | tr -d ' ')" == "1" ]
}

@test "a token whose claims cannot be read still works, with a warning" {
    CURL_BODY='{"value":"eyJhbGciOiJSUzI1NiJ9.not-base64!.sig"}' run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$output" == *"::warning::identity token lifetime could not be read"* ]]
}

@test "a failed mint exits 1 and writes no token" {
    CURL_EXIT=22 run "$SCRIPT"
    [ "$status" -eq 1 ]
    [[ "$output" == *"::warning::identity token refresh failed"* ]]
    [ ! -e "$TOKEN_FILE" ]
}

@test "a reply that is not a token exits 1" {
    CURL_BODY='{"message":"denied"}' run "$SCRIPT"
    [ "$status" -eq 1 ]
    [ ! -e "$TOKEN_FILE" ]
}

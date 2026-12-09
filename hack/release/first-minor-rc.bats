#!/usr/bin/env bats

setup() {
    SCRIPT="${BATS_TEST_DIRNAME}/first-minor-rc.sh"
    unset GITHUB_OUTPUT
}

@test "first RC of a Platform minor notifies with the Platform release" {
    EVENT=platform-released VERSION=v5.1.0-rc.1 run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$output" == *"first_minor_rc=true"* ]]
    [[ "$output" == *"product=vCluster Platform"* ]]
    [[ "$output" == *"line=v5.1"* ]]
    [[ "$output" == *"version=v5.1.0-rc.1"* ]]
    [[ "$output" == *"release_url=https://github.com/loft-sh/loft-enterprise/releases/tag/v5.1.0-rc.1"* ]]
}

@test "first RC of a vCluster minor notifies with the vCluster release" {
    EVENT=vcluster-released VERSION=v0.39.0-rc.1 run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$output" == *"first_minor_rc=true"* ]]
    [[ "$output" == *"product=vCluster"$'\n'* ]]
    [[ "$output" == *"line=v0.39"* ]]
    [[ "$output" == *"release_url=https://github.com/loft-sh/vcluster-pro/releases/tag/v0.39.0-rc.1"* ]]
}

@test "first RC of a new major notifies" {
    EVENT=platform-released VERSION=v6.0.0-rc.1 run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$output" == *"first_minor_rc=true"* ]]
    [[ "$output" == *"line=v6.0"* ]]
}

# The alpha is the 2026-12-09 false positive: its release summary read
# "since v5.0.0-rc.1", which the old Slack keyword match fired on.
@test "alphas, betas, later RCs, patch RCs and stable releases do not notify" {
    for version in v5.1.0-alpha.0 v5.1.0-beta.1 v5.1.0-rc.2 v5.1.0-rc.10 \
        v5.1.0-rc.11 v5.0.1-rc.1 v4.12.8-rc.1 v5.1.0 v5.0.0 \
        v5.1.0-next.internal.1; do
        EVENT=platform-released VERSION=$version run "$SCRIPT"
        [ "$status" -eq 0 ]
        [[ "$output" == *"first_minor_rc=false"* ]]
        [[ "$output" != *"release_url="* ]]
    done
}

@test "a first RC tagged without the leading v still notifies" {
    EVENT=platform-released VERSION=5.1.0-rc.1 run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$output" == *"first_minor_rc=true"* ]]
    [[ "$output" == *"line=v5.1"* ]]
    [[ "$output" == *"version=5.1.0-rc.1"* ]]
    [[ "$output" == *"release_url=https://github.com/loft-sh/loft-enterprise/releases/tag/5.1.0-rc.1"* ]]
}

@test "malformed versions do not notify and are not echoed" {
    for version in "" vv5.1.0-rc.1 V5.1.0-rc.1 v5.1.0-rc1 v5.1.0-rc.1x v05.1.0-rc.1 \
        v5.01.0-rc.1 v5.1.00-rc.1 'v5.1.0-rc.1;id' $'v5.1.0-rc.1\nx=y' \
        'v5.1.0-rc.1 ' v123456.1.0-rc.1; do
        EVENT=platform-released VERSION=$version run "$SCRIPT"
        [ "$status" -eq 0 ]
        [[ "$output" == *"first_minor_rc=false"* ]]
        [[ "$output" != *"version="* ]]
        [[ "$output" != *"x=y"* ]]
    done
}

@test "vcluster-cli-released defers to the paired vcluster-released run" {
    EVENT=vcluster-cli-released VERSION=v0.39.0-rc.1 run "$SCRIPT"
    [ "$status" -eq 0 ]
    [[ "$output" == *"first_minor_rc=false"* ]]
    [[ "$output" == *"paired vcluster-released"* ]]
}

@test "unknown or missing events do not notify" {
    for event in "" docs-released 'platform-released;id'; do
        EVENT=$event VERSION=v5.1.0-rc.1 run "$SCRIPT"
        [ "$status" -eq 0 ]
        [[ "$output" == *"first_minor_rc=false"* ]]
    done
}

@test "outputs are appended to GITHUB_OUTPUT" {
    export GITHUB_OUTPUT="${BATS_TEST_TMPDIR}/output"
    EVENT=platform-released VERSION=v5.1.0-rc.1 run "$SCRIPT"
    [ "$status" -eq 0 ]
    grep -qx 'first_minor_rc=true' "$GITHUB_OUTPUT"
    grep -qx 'product=vCluster Platform' "$GITHUB_OUTPUT"
    grep -qx 'line=v5.1' "$GITHUB_OUTPUT"
}

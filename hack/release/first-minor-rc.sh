#!/usr/bin/env bash
#
# first-minor-rc.sh: decide whether a release dispatch is the first release
# candidate of a new minor (vX.Y.0-rc.1). That is when the docs team cuts the
# docs for the line, so the receiver tells them in their Slack channel.
#
# This replaced a Slack workflow that matched "rc.1" in any #product-releases
# message, thread replies included. The AI summary of Platform v5.1.0-alpha.0
# read "since v5.0.0-rc.1", so it fired on an alpha (DEVOPS-2188). Matching
# the dispatched version exactly cannot.
#
# Inputs (env):
#   EVENT     vcluster-released | vcluster-cli-released | platform-released
#   VERSION   Released version, e.g. v0.39.0-rc.1
#
# Outputs (key=value on stdout, also appended to $GITHUB_OUTPUT when set):
#   first_minor_rc  true | false
#   reason          why not, when false
#   product, line, version, release_url  when true
#
# Always exits 0: most releases are not a first minor RC, and that is not a
# failure. Both inputs come from an untrusted client_payload; nothing is
# emitted from VERSION until it matches the exact shape below.

set -eo pipefail

emit() {
    printf '%s=%s\n' "$1" "$2"
    if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
        printf '%s=%s\n' "$1" "$2" >>"$GITHUB_OUTPUT"
    fi
}

no() {
    emit first_minor_rc false
    emit reason "$1"
    exit 0
}

case "${EVENT:-}" in
    vcluster-released)
        product="vCluster"
        repo="loft-sh/vcluster-pro"
        ;;
    platform-released)
        product="vCluster Platform"
        repo="loft-sh/loft-enterprise"
        ;;
    vcluster-cli-released)
        no "the paired vcluster-released dispatch covers this release"
        ;;
    *)
        no "not a release event"
        ;;
esac

# No leading zeros, matching classify-version.sh. Patch must be 0 and the
# prerelease exactly rc.1: rc.2+, patch RCs, alphas, betas and stable
# releases all fall through. The leading v is optional here: a tag cut
# without it (loft-enterprise 4.12.2-rc.1) fails the sync job loudly, but the
# release still happened and the docs team still needs the notice.
num='(0|[1-9][0-9]{0,4})'
if ! [[ "${VERSION:-}" =~ ^v?${num}\.${num}\.0-rc\.1$ ]]; then
    no "not the first release candidate of a minor"
fi

emit first_minor_rc true
emit product "$product"
emit line "v${BASH_REMATCH[1]}.${BASH_REMATCH[2]}"
emit version "$VERSION"
emit release_url "https://github.com/${repo}/releases/tag/${VERSION}"

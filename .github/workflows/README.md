# Workflows

This directory contains GitHub Actions workflows for the vCluster documentation.

## Test release scripts and the Platform generator

`test-release-scripts.yml` runs the release-script bats suites, shellcheck,
and `go test ./hack/platform/...`. It also runs the receiver's Platform
generator against the committed vendor tree, writing docs to a temporary
folder. Changes to Go dependencies, vendored code, Platform generator code,
release scripts, or either workflow trigger these checks.

This catches incompatible dependency updates before a release dispatch.
For example, `external-types` v0.1.0-alpha.4 removed Argo types still used by
`loft-sh/api`. PR #2726 introduced that failure; PR #2745 restored the
compatible dependency. The shell tests mock Go and cannot catch such errors.

Run the same generator checks from the repository root with the Go version
in `go.mod`:

```bash
export GOFLAGS=-mod=vendor
go test ./hack/platform/...
export EVENT_TYPE=platform-released
export TARGET_FOLDER="$(mktemp -d)/platform-generator"
bash hack/release/run-generator.sh
```

When diagnosing `handle-source-release`, check the dispatch version, the
classifier's `skip` output, and the bump step's `pinned at` notices. Platform
dispatches change the API pins before generation, so the committed pins may
differ from the failed build. A green run that skips an alpha or stale release
does not test the generator. The PR check covers the committed dependencies;
the receiver still validates newly released API versions after bumping them.

## Check partials (`check-partials.yml`)

`_partials/` holds generated content only, and hand-written reusable snippets
go in `_fragments/` (see "Partials vs fragments" in `CLAUDE.md`). On PRs into
`main` and `next`, this runs `hack/check-partials.sh`, which fails when the PR
adds a file under any `_partials/` folder in `vcluster/`, `platform/`, or
`docs/`, other than the generated paths in `GENERATED_PATTERN`. Edits and
moves of existing files pass (moves are detected as renames), and versioned
docs aren't checked. The workflow first runs `hack/check-partials_test.sh`.

Break-glass: the `partials-check-skip` label skips the job.

## Stacked PR preview (`stacked-pr-preview.yml`)

Netlify builds Deploy Previews only for PRs against branches it deploys:
`main`, `next`, and the archived `vcluster-v*` and `platform-v*` branches. For
any other base, this workflow runs `netlify build --context deploy-preview`,
then `hack/preview/deploy-stacked-preview.sh` uploads a draft deploy at the
alias `pr-<number>` and a sticky comment posts the URL. It never passes
`--prod`. PRs from forks are skipped because they don't receive secrets.
`hack/preview/needs-stacked-preview.sh` also skips PRs in a native GitHub stack
based on `main`, since Netlify already previews those.

It reads the org secret `NETLIFY_ACCESS_TOKEN`, a Netlify token with deploy
access to the `vcluster-docs-site` project, and passes it to the Netlify CLI as
`NETLIFY_AUTH_TOKEN`. The job fails if the secret is missing.
`test-preview-scripts.yml` runs shellcheck and the bats suites for the preview
scripts:

```bash
shellcheck hack/preview/*.sh
bats hack/preview/*.bats
```

## Sync next branch (`sync-next-branch.yml`)
Keeps `next` current with `main`. Runs on every push to `main`, or manually. It never syncs in reverse: `next` → `main` is the release PR.

`hack/sync-branches.sh` classifies the two branches without changing either one:

- **Fast-forward** (`next` has no commits of its own, as between major releases): the workflow fast-forwards `next` to `main`. The `next` ruleset requires pull requests, so the `GH_ACCESS_TOKEN` account must be allowed to bypass it. Without that, the run fails with an error saying so.
- **Diverged** (`next` has its own commits, during a major release cycle): nothing is pushed. The workflow opens or updates one issue labeled `sync` that says whether `main` merges cleanly and lists any conflicting files. Someone who can bypass the ruleset merges `main` into `next` by hand, because the merge commit breaks the linear-history rule.
- **Up to date** or **`next` ahead**: nothing to do. Any open `sync` issue is closed.

Tests: `bats hack/sync-branches.bats` (run in `test-release-scripts.yml`).

## Community label sweep (`community-label-sweep.yaml`)

Outside contributors' PRs get the `community` label. `linear-pr-comments.yaml`
adds it when the `pull_request` relay for an `opened` event completes, but a
first-time contributor's fork run waits for a maintainer's approval, and GitHub
starts no `workflow_run` consumer until then. This workflow closes that gap.
Every 10 minutes it lists open fork PRs opened in the last 24 hours and runs the
same checks as the opened-event path: outside author association, not a bot, no
write access to the repository, and the label never added or removed before. So
a maintainer's removal sticks, and older PRs are never backfilled.

It runs from the default branch with `pull-requests: write` and reads PR
metadata through the API only. It never checks out or runs PR code and passes
no PR value to a shell. `pull_request_target` is not an option here: GitHub
blocks it by default in public repositories from 2 December 2026, and
`tests/test_pr_event_workflows.py` forbids it.

Tests: `tests/test_community_label.py` and `tests/test_community_label_sweep.py`.

## Validate glossary terms

The `validate-glossary.yml` workflow checks that all terms referenced in `<GlossaryTerm>` components throughout the documentation exist in the glossary data file.

### When it runs:
- On all PRs to the main branch that change MDX files or the glossary data
- When someone runs it from the GitHub Actions UI

### What it checks:
- Scans all MDX files in the docs, vCluster, and platform directories
- Looks for `<GlossaryTerm term="...">` usage
- Validates that each referenced term exists in `src/data/glossary.yaml`
- Fails if any referenced terms are missing

### Fix failures:
If this workflow fails, you have two options:
1. Add the missing term to the glossary data file
2. Fix the typo in the term reference in your MDX file

### Run locally:
You can run the same check locally with:
```bash
npm run validate-glossary
```
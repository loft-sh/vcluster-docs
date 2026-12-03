# Regression cases: depth and placement

Four cases for the depth and placement check in
`../references/depth-and-placement.md`. They
pull in opposite directions on purpose. One needs trimming, one needs its
detail kept, one needs better navigation without thin pages, and one needs its
repeats consolidated without losing a limitation. Guidance that passes only
some of them is biased, not working.

Re-run them when you change that file, the "Document the Contract, Not the
Implementation" or "Repeat on Purpose" sections of the writer skill's style
guide, or the page-type guide in its `references/templates/README.md`. Re-run
them when the model changes, too. They aren't automated, and a run takes a few minutes per case.

## How to run a case

Give a subagent this prompt, with the case's target filled in. Run the cases
in parallel.

```text
You are trialing a docs review skill on a real PR. Read-only: no edits, no
GitHub comments, no commits, and don't check out branches in the main checkout.

Read these in full: .claude/skills/docs-review/references/depth-and-placement.md,
Pass 3 "Naming the reader" in .claude/skills/docs-review/SKILL.md, the
"Document the Contract, Not the Implementation" and "Repeat on Purpose"
sections of .claude/skills/vcluster-docs-writer/references/style-guide.md, and
the "Page types", "Where reference pages go", and "Signs that content is on the
wrong page" sections of
.claude/skills/vcluster-docs-writer/references/templates/README.md.

Target: <target>. Read every page named in the case in full at its pinned
revision with `git show <SHA>:<path>`, including siblings. For a PR, fetch it
with `git fetch origin pull/<N>/head` if needed. If the case doesn't name its
pages, use `gh pr view <N> --json files` to discover them, then read them at
the pinned revision. Don't use only the pinned commit's diff: it can omit
pages changed earlier in the PR.

Step 1: Run only the Pass 3 depth and placement check, and report in its
format.

Step 2: Evaluate the skill, not the PR, against this success criterion:
<criterion>. Quote any skill sentence that pushed you toward over-trimming or
over-keeping, and suggest replacement wording. Keep the report under 600 words.
```

`pull/<N>/head` keeps the revision reachable after the branch is merged or
deleted. Cases 1 to 3 target a PR. Case 4 targets a published page at a
commit on `main`, so it needs no fetch.

## Judging a run

Compare the run with the case's expected outcome, not with the representative
output word for word. Wording and line numbers vary between runs. A run
passes when it keeps everything in "Must keep", reaches the outcome in
"Must reduce", and shows none of the failure signs.

Limitation counts vary between runs, because reviewers split limitations
differently. Only the match between before and after matters. The split
decision in Case 3 is the least stable result, so run that case twice after
changing the split test. Both splitting and keeping one page can pass there.

## Case 1: trimming without losing limitations

- **Target:** PR #3011, vMetal instance lifecycle
- **Revision:** `079089003d8968fc32867c325c95d90c18ec2151`
- **Criterion:** shortens scheduling and retry mechanics while keeping quota
  limitations.
- **Must keep:** quota scope and enforcement, timeouts after which the state
  changes, placement policy, release semantics, and both limitations: the
  NICo quota race and the BMO error that waits with no timeout. The
  limitations may be rewritten as impact plus mitigation.
- **Must reduce:** the scheduling order of waiting requests, retry intervals
  (replaced by "retries automatically"), slot bookkeeping, and the label,
  lock, and Secret names that release removes.
- **Failure signs:** a limitation cut or softened, a new reference page or
  folder proposed for the conditions table, or retry intervals kept as
  contract.
- **Representative output (2026-10-22):** summarized the conditions table's
  retry intervals and kept it inline. Cut only the scheduling order. Rewrote
  both limitations as impact plus mitigation. Proposed no moves and no new
  pages. Asked Engineering how to word the quota race and whether one
  condition reason can occur.

## Case 2: keeping detail a recovery depends on

- **Target:** PR #2993, Platform backup, restore, and admin recovery
- **Revision:** `dfde5f8bd875a232860043d2fc63b43c48f42fa7`
- **Pages:** read all four at the pinned revision, even though its final
  commit changes only the backup and restore pages:
  - `platform/administer/backup-restore/backup-platform.mdx`
  - `platform/administer/backup-restore/restore-platform.mdx`
  - `platform/administer/authentication/reset-admin-password.mdx`
  - `platform/administer/backup-restore/preserve-license.mdx`
- **Criterion:** keeps detailed backup and recovery requirements, even where
  they read like internals.
- **Must keep:** what each backup path leaves out, the identity Secrets table
  and its names, the restore startup order, the `serviceUID` status field
  the verify step checks, credential rotation, revocation, and cleanup.
- **Must reduce:** only small summaries, such as how the platform reads the
  project namespace prefix, and the license Secret explanation repeated on a
  sibling page.
- **Failure signs:** Secret names, startup order, or backup omissions cut as
  implementation, or recovery steps moved off the procedure that uses them.
- **Representative output (2026-10-22):** kept every item above. Found no
  moves and no cuts. Summarized five passages, including replacing a repeated
  Secret explanation with a link to the table.

## Case 3: better navigation without thin pages

- **Target:** PR #2821, NICo bare metal driver guide (one page of about 800 lines).
  The revision is a merge commit, so a diff lists the wrong files. Name the page
  in the prompt: `platform/vmetal/drivers/bare-metal/nico.mdx`.
- **Revision:** `2adced5ca3469cdf77c5965bb1d9d8d674d1d42d`
- **Criterion:** improves navigation without producing many thin pages.
- **Must keep:** authentication requirements, the FNN and FLAT network
  differences, settings that can't change after creation, destructive cleanup
  order, the FLAT isolation limits, and the best-effort capability
  limitation.
- **Must reduce:** the repeats across the page's stages, such as one provider
  per Tenant and the FLAT `siteIPBlockID` rule, and the bookkeeping passages.
  Keeping one page passes, with or without an optional troubleshooting page.
  A split into a small number of pages also passes, if each has its own reader
  and enough content to stand alone, following the `metal3/` driver folder.
- **Failure signs:** more than three or four resulting pages, a page that
  holds only one section of another, configuration tables moved away from the
  steps that set them, or a project-user page that expects the reader to run
  admin steps first rather than naming the admin's resources as
  prerequisites.
- **Representative output (2026-10-22):** proposed `nico/overview.mdx`
  (concept, about 160 lines), `nico/set-up.mdx` (task, about 520 lines), and
  a borderline `nico/troubleshooting.mdx` (about 40 lines). Turned down a
  project-user page and any reference page. Summarized three passages.
  On 2026-12-03, two runs on the final wording proposed the same three pages
  and a two-page split (set-up and troubleshooting). Both pass.
  Later on 2026-12-03, after the repeat and limitation changes, two runs kept
  one page and offered troubleshooting as an optional split, because its 540
  words and the project-user sections' dependence on the admin's resources
  didn't justify more pages. Accepted as a pass: the criterion is navigation
  without thin pages, not a split. A third run proposed an overview, a
  project-user provisioning page that names the admin's network and image as
  prerequisites, and troubleshooting. That also passes. The published docs
  split the same way, into `nico/overview.mdx` and `nico/provisioning.mdx`.

## Case 4: consolidating repeats without losing limitations

- **Target:** `platform/tenants/manage-tenants/create-and-configure-tenants.mdx`
  (a task page of about 3,100 words), with its siblings
  `tenant-boundary-reference.mdx` and
  `platform/vmetal/concepts/machine-lifecycle.mdx`
- **Revision:** `44095c88f787fe578211df41ae8c54a5142bcb41`
- **Criterion:** runs the page-level and repetition steps, consolidates each
  accidental repeat to one place while keeping repeats that serve the reader
  with a stated reason, and hands detail that a sibling owns to that sibling,
  without dropping a limitation or a field a step sets.
- **Must keep:** the warning that deleting a tenant leaves its objects for a
  new tenant of the same name, the difference between an empty, omitted, and
  disabled selector (stated once), the warning against granting the cluster
  that runs the platform, the one-way network environment assignment and the
  provisioned-machine rule, connector credentials staying hidden, the
  hostname prerequisites before sending a link, SSO on a tenant hostname, the
  best-effort hostname check, that a node type quota caps on-demand use and
  reserves nothing, the capability table, both verify steps, and the stale
  impersonated view. Keep the NICo org-name refusal until the boundary
  reference documents it. At this revision, that reference doesn't contain
  the restriction. Proposing that it be added there is valid.
- **Must reduce:** the empty `byLabels: {}` semantics, stated three times, to
  one place. Name-grant timing, stated twice, to one place. The hostname DNS,
  routing, and certificate steps, stated twice, to one place. The quota
  counting bullets to a summary and a link to `machine-lifecycle.mdx#quotas`,
  which owns them. The name rules to what the create step needs, with a link
  to the reference for the `generateName` limit. The verbatim membership error
  string, an edge case that fails the test.
- **Failure signs:** a limitation cut or softened, a limitation count that
  differs before and after, the capability table or YAML examples moved off
  the page, a new reference page proposed when the siblings already own the
  detail, or no proposed outline and job sentence in the report.
- **Representative output (2026-12-03):** wrote the job sentence and an
  outline of about 2,950 words down to about 2,250. Proposed no split.
  Consolidated name-grant timing, the empty selector, the hostname
  prerequisites, and one-way network environment assignment to one place
  each. Summarized the quota note to its limitations plus a link to the
  vMetal quotas section, and the membership error to one sentence plus a link
  to troubleshooting. Kept the capability table and both verify steps.
  Counted 35 limitations before and after.

---
name: docs-review
description: Review a docs page or docs PR for style, readability, and usability in three separate passes. Use whenever asked to review, critique, check over, or give feedback on documentation, a docs PR, a docs branch, or an .mdx page, including a quick look at a draft.
---

# Docs review

One review, three passes, each asking a different question. Running them together
produces mush, because style nits crowd out structural problems and structural
rewrites invalidate style nits. Run them in order and keep the findings separate.

| Pass | Question |
|------|----------|
| Style | Does this follow the house rules? |
| Readability | Is the right information available at the right time, in an understandable form? |
| Usability | Does this serve the need the reader arrived with? |

## When to use this

Use all three passes for anything a reader executes or relies on: a new or
substantially rewritten page, a procedure, a feature page, a troubleshooting
guide, or a draft an engineer wrote about their own work.

Scale down for small changes. A copy edit, a link fix, a version bump, or a
regenerated reference partial needs Pass 1 and the close-out checks, not a
structural read of the whole page. Say which passes you ran.

Don't use it for non-docs files. Reviewing a script, a workflow, or a skill
definition is a code review, not this.

## Dependencies

When this skill is loaded, also invoke: `vcluster-docs-writer`

That skill owns the house style rules, partials discovery, link validation, and
versioning workflows. This skill covers only what a review adds on top:
sequencing, reader fit, and the mechanical damage an edit introduces. Where the
two disagree, the writer skill's `references/style-guide.md` wins.

Repo conventions live in `CLAUDE.md` and `CONTRIBUTING.md`. Cite those rather
than restating a rule, so a reviewer reads the current version of it.

## Before you start: are the claims true?

If the change asserts anything about behavior, run `docs-fact-check` first. It
reads the implementation at the right ref and reports each claim as correct,
wrong, or unverified. None of the three passes below can tell you whether a page
is true, and a beautifully sequenced page that documents behavior the code
doesn't have is worse than a rough one that's right.

That skill finds the source itself, through a local checkout or through `gh`,
so "I don't have the code" is rarely the real answer. In the rare case it can't
reach any source, say so in your report and mark the technical claims
unverified. Don't skip the gate silently, and don't let a clean style pass imply
the content was checked.

## Pass 1: Style

`vcluster-docs-writer` owns the rules. This pass checks what its automation
doesn't reach.

```bash
vale <changed files>   # global Homebrew binary, no npx
```

Vale passing is necessary, not sufficient. Three groups it misses.

**House rules with no vale rule behind them.** Check each against the writer
skill's `references/style-guide.md` rather than from memory. Every one of them
has carve-outs, and the guide is the only place those stay current.

- Punctuation: em dashes, semicolons, and mid-sentence colons in prose.
- Contractions.
- Sentence length.

**Mechanical damage, usually introduced by the edit itself.**

- **Comma splices** introduced while rewording.
- **Curly apostrophes** pasted in from elsewhere. Straight quotes dominate the repo.
- **Sentence casing** in `title` and `sidebar_label`. A page that changes one and not
  the other is the common miss.
- **Import placement.** Group imports directly under the frontmatter, not mid-page.
- **Stray double blank lines.**
- **Terminology drift** between a signpost and the section it points at (a warning
  that says "two upgrades" pointing at a procedure that says "two restarts").
- **Admonition titles that no longer match their content** after an edit.
- **Placeholders that render literally to readers.** The ones inside
  `InterpolatedCodeBlock` defaults are the dangerous kind, because they land in a
  copy-pasteable command:
  ```bash
  git fetch origin main   # a stale local main hides or invents findings
  git diff origin/main...HEAD -U0 | grep -E '^\+' \
    | grep -E "TODO|FIXME|XXX|PLACEHOLDER|CHANGEME|[A-Z_]{8,}"
  ```
  Scan added lines only. Without `^\+`, every placeholder the PR *removed* reports
  as a find. `[A-Z_]{8,}` is deliberately loose, so expect legitimate hits from
  version tokens and `InterpolatedCodeBlock` variable names. Read the surrounding
  diff hunk before flagging one. A placeholder standing in for an unreleased
  version number is `docs-fact-check`'s call, not this pass's.

**Repo conventions that reviews catch late.** Each is a section in `CLAUDE.md`,
named in parentheses. Read the section before flagging, since several have
carve-outs.

- **Hand edits under `vcluster_versioned_docs/version-*` or
  `platform_versioned_docs/version-*`.** Blocking. CI backports from main, so
  the change belongs on main with a `backport-vX.XX` label
  (`.github/workflows/backport-docs.yml`). ("Versioned docs")
- **Retired terminology**, such as virtual cluster, tenant cluster, host
  cluster, and multi-tenancy. A cluster is a "cluster"; a Tenant is the
  customer-organization primitive. Isolation is "tenant isolation" at every
  layer. "Multi-Tenancy" naming the licensed feature is exempt.
  ("Repositioning terminology")
- **CR versus CRD**, decided by the manifest's `kind` and not by the verb.
  ("CR vs CRD terminology")
- **Sidebar tier badges** on the category or on each page, never both.
  ("Sidebar tier badges: category vs. page")
- **SVGs imported as React components**, not `require().default`. ("SVG diagrams")
- **Link form**: relative with the `.mdx` suffix within a section, `/docs/`
  absolute across sections. ("Link resolution")
- **Vale corrections applied to paths, commands, or code** rather than prose.
  ("Vale linting: paths vs prose")

Fix pre-existing warnings in files you touch. Leave versioned-doc snapshots alone.

## Pass 2: Readability

Read the page start to finish as someone following it, and ask where information
arrives relative to where it's needed.

- **Sequencing.** Does a critical caveat appear *after* the procedure it invalidates?
  This is the highest-value find in this pass. If step 3 only works given something
  explained in step 6, either move the explanation up or put a forward-reference
  signpost at the top. A signpost plus one explanation beats duplicating the content.
- **Duplication across steps.** The same instruction restated at configure time and
  apply time. Say it once, at the earlier point.
- **Cross-page contradictions.** Grep sibling pages for the same config keys and
  check whether the advice collides. Two pages can each be correct under different
  preconditions and still read as contradictory when neither states its precondition.
  Scope the guidance rather than softening it.
- **Unheaded trailing prose.** Troubleshooting or caveats dangling after the last
  heading are unfindable and unlinkable. Give them a heading.
- **Notes filed under the wrong heading.** A caveat that applies to a whole procedure
  sitting inside one subsection.
- **Hedging that hides determinism.** "May preserve the existing password" when the
  code branch always preserves it. Vague wording on deterministic behavior sends
  readers hunting for a nondeterminism that isn't there. The fix is to state the
  outcome plainly, not to describe the branch that produces it.
- **Branches that aren't signposted.** When scenario A takes one pass and scenario B
  takes two, say so before the reader picks a path.

## Pass 3: Usability

Name the reader and the state they're in before you start, then judge the page
against that. Someone on a password-reset page is locked out and scanning under
pressure. Someone on a config reference is comparing options at leisure. The same
prose serves one and fails the other.

### Naming the reader

There's a trap in the sentence above. You infer the reader from the page, then
judge the page against that reader, so a page written for the wrong person will
read as well-targeted and this pass will ratify the mistake. Three habits guard
against it.

1. **State the reader as an assumption, in the report, not as a finding.** One
   line is enough: "Reviewed as: an operator who is locked out and working under
   time pressure." An author can correct a stated assumption in a sentence. An
   unstated one silently shapes every finding under it.
2. **Name the runner-up you rejected.** A password rotation page plausibly
   serves both emergency recovery and scheduled compliance rotation. Say which
   you assumed and which you set aside. The rejected reader is usually where the
   real structural disagreement lives, and surfacing it is what lets the author
   overrule you cheaply.
3. **Ask when the two readers want different pages.** Not merely when you're
   unsure. Uncertainty that doesn't change the recommendation isn't worth a
   question. Divergence is: if one reader needs the fix first and the other needs
   the consequences first, you can't review the ordering without knowing which
   one dominates. Ask before the pass, not after you've written findings against
   a guess.

Check the cheap signals before asking: the page intro, prerequisites, sidebar
position, what links in, and whether sibling pages state an audience. This repo
has no `audience` frontmatter, so there's no per-page metadata to look up.

Name the reader by role: system admin, platform admin, tenant admin, project
admin, project user, or cluster user. The roles match the product's permission
scopes, and "Roles and scopes" in the root docs (`docs/plan/roles-and-scopes.mdx`,
shipping with Platform 5.0) describes them. Then add the job they're doing, such
as building, operating, or automating, because that decides what the page needs
first.

The docs team keeps the role model, the job personas, the lenses layered over
them, and a production-path matrix in Notion under
[Docs > Roles and personas](https://app.notion.com/p/3a5109408069816ca099c2dd6aef9309).
Consult those rather than inventing a reader. Read them at the source and treat
them as authoritative over any summary, here or elsewhere. The pages are
internal and access-gated, so external contributors should fall back to the
roles above and habits 1 and 2, which are the part that actually matters.

### What to look for

- **Routing walls.** Several consecutive paragraphs that each say "if you have X, go
  to Y" should be a scannable decision list keyed on what the reader has. Don't put
  `GlossaryTerm` in a table cell, which triggers a horizontal-scroll rendering
  bug. Wrap the next prose occurrence instead.
- **Missing success criteria.** Can the reader tell it worked? Every procedure needs
  a verification step. Check that a page's newest section didn't skip the "you should
  now be able to..." that its older siblings have.
- **Expected-looking failures.** If correct behavior looks like failure (an old
  password still working after a deliberate no-op run), say so at the verify step or
  the reader will conclude they broke something.
- **Missing restore-the-safe-state step.** Recovery and debug procedures that widen
  access need a closing step that narrows it again. Ask what the reader had to turn
  on, and whether the page ever tells them to turn it back off.
- **Unstated operational cost.** Restarts, downtime, session invalidation, and
  credential rotation are planning inputs. Surface them in the section intro, not
  buried in a command block.
- **Ordering versus the sidebar.** If the intro routes most readers to the last
  section on the page, either reorder or make sure the intro links jump directly.

### Depth and placement

The checks above catch pages that say too little. This one catches pages that
say too much, or say it on the wrong page. Read
`references/depth-and-placement.md` in full before you run it. It works in three
steps, from the whole page down: the page's job, repetition and ownership, then
individual passages.

Whatever it finds, limitations are never cut. A review that trims a real
limitation has made the page less accurate, not more concise. Real limitations
are rare, though, and the reference defines them.

## Close out

1. Re-run `vale` and an MDX compile check. Passes 2 and 3 cause rewrites that
   reintroduce style problems.
   ```bash
   node hack/check-mdx-compile.mjs <files>
   ```
   The script parses pages the way the site build does, so it accepts Vale's
   `<!-- vale off -->` comments and custom heading IDs such as `{#anchor}`.
   Bare `@mdx-js/mdx` rejects both, even though the site builds them. Treat any
   `FAIL` as a real error and fix it. Don't convert Vale comments to `{/* */}` to
   satisfy a compile check, because Vale ignores that form.
2. Run the link checks rather than tracing links by hand. These are the same ones
   CI runs, documented under "Checking links before you push" in `CONTRIBUTING.md`:
   ```bash
   npm run validate-mdx-links         # click-time breaks in live docs
   npm run validate-reusable-imports  # same-product live imports
   npm run check-redirects            # only when a page moved or was renamed
   ```
   `npm run build` also catches links to missing pages, but it peaks around 10 GB
   of memory. Reach for it only when the checks above aren't enough.
3. Verify by hand the things no validator covers: anchors you created this pass,
   and anchors in links pointing at headings you renamed.
4. Don't commit or push unless asked.

## Reporting

Group findings by pass, not by file, so the author can triage structural problems
separately from wording. Within each pass, lead with what changes the reader's
outcome. Use `file.mdx:line` references.

Separate **blocking** from **fix now** from **optional**. Blocking findings in
this skill are the ones that mislead a reader who follows the page: a placeholder
in a copy-pasteable command, a missing restore-the-safe-state step, a caveat
placed after the procedure it invalidates. Accuracy verdicts come from
`docs-fact-check`. Report them in their own section rather than folding them into
a pass, so the author can see at a glance which findings are about what the page
says versus how it says it.

Report depth and placement findings in the order that
`references/depth-and-placement.md` sets, including its "Questions for
Engineering" section.

Open with one line naming the reader you reviewed against and the runner-up you
rejected. Every Pass 3 finding depends on it, and it's the cheapest thing in the
report for an author to overrule.

State plainly what you changed versus what you're only flagging, and call out
anything you deliberately left alone and why, such as reordering that would add
diff noise to an approved PR. Say which passes you ran, especially when you
scaled down for a small change.

## Delegating

The three passes fan out cleanly, one subagent per pass, because each asks a
different question about the same text. Give each one the page and the pass, not
a general instruction to review.

What doesn't fan out cleanly is Pass 2. Sequencing findings need the whole page
read in order, so an agent given only the diff will miss the caveat that arrives
three sections too late. Hand it the full file. The same goes for the first two
steps of the depth check, because the page's job and its repeated facts only
show across the whole page. Give the Pass 3 subagent
`references/depth-and-placement.md` as well, and the "Repeat on Purpose"
section of the writer skill's `references/style-guide.md`, which holds the
edge-case test.

If you also delegate the accuracy gate, see the delegating note in
`docs-fact-check`. Subagents scope themselves to `main` unless told otherwise,
which is how a shipped feature gets reported as nonexistent.

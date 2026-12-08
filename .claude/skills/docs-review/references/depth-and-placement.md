# Depth and placement

The full check behind Pass 3's "Depth and placement" in `../SKILL.md`. Name the
reader first, as that pass describes, because every test here judges the page
against that reader.

The checks above catch pages that say too little. This one catches pages that
say too much, or say it on the wrong page. Source-grounded writing produces both,
because detail read in the code while verifying a claim tends to end up in the
prose.

Run it in three steps, from the whole page down. Judging passages one at a time
isn't enough on its own. Almost every true, relevant sentence passes by itself,
so a page can repeat itself and drift across readers without one passage failing.

A page that already fits its job is a valid result. Say so, rather than trimming
to show the check ran.

## Step 1: The page's job

Before reading closely, write the page's job in one sentence: its reader, what
they arrived to do, and what they can do when they leave. "A platform admin
decides whether the WEKA integration fits and what it requires" is a job.
"Everything about WEKA storage" isn't. If the sentence needs an "and" to join
two readers, the page serves two readers. Decide which one it's for, or whether
to split it. A short verify or first-use step at the end of a procedure is part
of that procedure, not a second reader's section.

Test each H2 against that sentence. A section that serves a different reader
belongs on the page that reader uses. Common cases are setup steps on an
evaluator's overview, a security reviewer's threat detail on a task page, and
design trade-offs before the steps of a task. Leave a one-sentence summary and
a link behind.

Then check proportion. Note a rough word count for each H2. The longest
sections should be the ones the job needs most. A section that outweighs the
decision or step it supports is a sign of the wrong depth, such as a mechanism
explained at setup depth on an overview. Compare with a sibling page of the
same type to calibrate, not as a target length. Two adjacent H2s that support
the same decision usually read better merged under one heading.

**Splitting a long page.** Decide whether to split before judging passages.
Split only when each resulting page has its own reader, its own way in (search,
the sidebar, or a link from a decision), and enough content to finish that
reader's job without going back. A section that only makes sense inside another
page stays a heading. That test rules out thin pages, not splits. A long page
that walks through several stages, such as evaluating, setting up, and
troubleshooting, often splits into two or three pages. Take page types and
paths from an existing sibling folder, not its page count, and keep field
tables with the steps that set them. A section only stands alone if its reader
can follow it without first running the steps on another page in the same
sitting. Steps that use resources the same reader just made, such as a network
or an image, stay with those steps. A lasting object from an earlier sitting or
another role, such as an existing tenant or a network a platform admin set up
for project users, is a prerequisite. The new page names it in "Before you
begin" and links to the page that creates it. Shared placeholders such as page variables
don't count, because the new page can declare its own.
Report a split as one finding that lists each target path, its page type, and
the source line ranges. For a published page, add the redirects the split
needs.

## Step 2: Repetition and ownership

List each fact and limitation the page states, one line each, with every place
it appears. Note any fact that appears more than once, then decide whether the
repeat serves the reader. Writers restate facts at
different zoom levels without noticing. An intro, a benefits list, and a body
section can each make the same point. A summary list of limits can repeat
limits the body already states. A requirement can show up in the prerequisites
and again in a step. A caption and a paragraph can each retell what a diagram
shows. Alt text is exempt, because it serves readers who can't see the diagram.
A summary that states only the outcome, while the body gives the mechanism,
isn't a repeat. A summary that restates the mechanism is.

Parallel tabs, such as UI and YAML, and alternative paths the reader picks
between, aren't repetition, because the reader follows one. Text that a tab
repeats from outside the tabs is repetition. Keep the copy outside the tabs,
unless only one tab's path uses it.

Flag facts that another page or source owns, too:

- **A sibling page.** Keep supporting detail on the page whose procedure uses
  it, and link to it from the others. An overview that explains how a step
  works repeats the task page that runs the step.
- **A troubleshooting page.** It owns error strings and condition tables keyed
  to symptoms. A task page names the condition to check and links there.
- **The other product's docs.** An integration page documents the vCluster
  side and links to the partner's docs for theirs. See "Integration Pages" in
  the writer skill's `references/style-guide.md`.
- **A reference page.** A reference page owns full field lists, rule tables,
  and condition reasons, whether it's hand-written or generated (vcluster.yaml,
  Platform API, or CLI). A task page keeps the rows and fields a step uses,
  including a table the reader fills in at that step, and links to the
  reference for the rest. A hand-copied generated list also
  drifts from its source.

Some repeats serve the reader. Keep one when:

- The reader is likely to arrive on this page, or this stage of a long page,
  without reading the other mention, and the fact changes a step or decision
  here.
- It's a warning at the step where the reader could lose data or break
  something, even if the overview already mentions it.
- The fact is in a section the reader may have skipped, and it changes the
  step in front of them.

Report a kept repeat with its reason. Consolidate the rest, the accidental
repeats, to the place where the fact changes what the reader does. That isn't
always the first mention. A fact about timing often matters most at the verify
step, where correct behavior would otherwise look like a failure. Replace the other
mentions with a link, or drop them when the first mention is in the same
section. When a whole chunk, such as prerequisites, a procedure, or a warning,
appears by hand on several pages that each need it, suggest moving it to a
fragment in `_fragments/` so the copies stay in step.

When a page has several limitations, put each where the reader makes the
decision it affects, and state its detail once. A page that evaluators also
read may keep one limitations section that names each limit in a line and links
to the step that states it. A troubleshooting row that names the symptom a
limitation causes isn't a repeat, because the reader arrives there from the
symptom.

Consolidating never drops a limitation. Every limitation on your list must
still be stated afterward, on this page or on the sibling page it moved to.
Name where each moved one lives, and count across the pages before and after.
A limitation or guarantee that affects a decision on this page stays on this
page, even when a reference page also states it. That includes what a grant
exposes, such as credentials a tenant can or can't read. If the page that would
own moved detail is stale or doesn't hold it yet, keep the detail here and ask
for the owner to be fixed.

## Step 3: Passages

First pick out the limitations. A limitation changes a choice or a step on
this page, because the reader would otherwise rely on something the page
promises or they'd assume, such as a quota, a timeout, or isolation. It's a
limitation even when it's rare or reads as a race. The tests below don't apply
to it. See "Limitations are never cut". When one sentence mixes a limitation
with bookkeeping, split it and keep the limitation.

Pages about isolation, capacity, security, or recovery, and alpha or beta
features, often carry several limitations. Many other pages carry none. Don't
reclassify a limitation to reach a smaller count. A shortfall that changes
nothing the reader does isn't a limitation, even under a "Limitations"
heading. Test it
as an edge case. If it fails the test, suggest cutting it and ask Engineering
whether it's a bug they plan to fix. List each passage you reclassify this way
in your report, so the author can check the call.

Test each substantial passage against the reader you named. Keep it if it helps
them choose a design, configure it, verify it works, diagnose a likely failure,
or upgrade, remove, or recover it safely. Ask it for this page's reader, not
any reader. A field name, label, resource kind, or class name helps the reader
who configures it, on the task page where they do. On a page where the reader
decides, keep mechanism only as far as it explains a guarantee or a limit they
decide on. The goal is the right detail for this reader, not a shorter page. "Document the Contract, Not the
Implementation" in the writer skill's `references/style-guide.md` has the full
rule and examples. Each passage you question gets one of four outcomes:

- **Keep** it as it is, because it passes the test for this page's reader at
  its current length.
- **Summarize** it, because the reader needs the outcome but not the detail
  around it. State the necessary outcome in fewer words.
- **Move** it, because a reader you can name needs to look the detail up, and
  this page's reader doesn't. Name that reader, the target type (concept, task,
  reference, or troubleshooting), and the target path. Leave a one-sentence
  summary and link behind. If the target page doesn't exist yet, name the path
  to create and leave the content in place until it does. The page types,
  where reference pages go, and the signs of misplaced content are in the
  writer skill's `references/templates/README.md`.
- **Cut** it, because no reader needs it.

Try summarizing first. Move supporting detail only when a named reader needs to
look it up. Moving is not a way to avoid cutting: a new reference page that
holds detail nobody looks up adds a page to maintain and a thin page to the
sidebar, and the reader is no better off.

Detail that usually fails the test: scheduling or arbitration order, retry and
backoff mechanics, locks and bookkeeping annotations, where the product stores
data, admission or validation code paths, and lists of the fields each response
strips. Keep one of these details when it's necessary to perform or verify a
supported operation, such as Secret names a restore extracts, an annotation the
reader checks before reusing a machine, or the order a restore must follow. A
step that exists only to justify the detail doesn't count. Replace a narrative
of code paths with a short behavior table that has one row per situation and
the outcome the reader sees. Keep the fields a step needs, and the caveats
that change what the reader does, at that step. The exhaustive remainder of a
large table can live on a reference page linked from the step.

Detail that usually passes: API fields, defaults, permissions, public condition
reasons, operational cost, cleanup and deletion semantics, and anything a
recovery procedure depends on. Passing decides whether detail is published,
not which page holds it. Step 2 settles that.

Timing sits on both sides. A timeout after which the state changes is
contract, because the reader plans around it. Retry intervals usually aren't,
and "retries automatically" is enough. Keep an interval when it changes an
operational decision, such as how long to wait before stepping in, or how much
load the retries put on an external API.

**Edge cases.** An edge case is behavior off the path the page describes, such
as an unusual input, a rare failure, or an interaction between two settings.
Keep one in prose only when at least one of these is true:

- It can lose data or weaken tenant isolation.
- The reader is likely to hit it while following this page.
- Correct behavior would otherwise look like a failure.
- A failure would otherwise look like success, such as a backup that reports
  success while it's incomplete.

Otherwise, move it to a surface the reader scans when something goes wrong,
such as a status reasons table or a troubleshooting page, or cut it. For
example, a setup page that shows how to grow a volume doesn't need a note that
WEKA can refuse to shrink one below the data it holds. Shrinking isn't a step
on that page, and the refusal protects the data. Don't ask "should the page
also cover X" about an edge case that fails the test.

Moving an edge case to a troubleshooting page doesn't settle it. A
troubleshooting entry needs a symptom that readers are likely to see. If no
reader would arrive at the entry from a symptom, cut it rather than move it.

Edge cases creep in through a few patterns:

- **Stacked conditions.** One sentence carries several conditions, exceptions,
  or "in this release" qualifiers. Fact check corrections grow a page this way,
  because each one appends a clause. State the common case plainly, then apply
  the test to each condition on its own.
- **Callout clusters.** Two or more admonitions in one section usually mean edge
  cases were promoted to callouts. Test each one. Keep warnings for data loss,
  isolation, and steps that can't be undone, and demote the others to prose. A
  callout that states a limitation loses its box, not its content.
- **Several examples of one decision.** Two examples that differ only in a
  value make the same point twice. Keep one.

Limitations aren't edge cases, so this test never removes one.

**Other signs of too much.** These aren't edge cases, but they lengthen a page
the same way:

- **Version history.** "Starting in 0.38", "Previously", or "Before 5.0" on a
  current page narrates past releases. Describe current behavior. History
  belongs in release notes or an upgrade guide, unless the reader is likely to
  run mixed versions while following the page.
- **Whole manifests and full output.** Show the fields a step sets, not the
  whole manifest, unless the reader applies it as written. Trim command output
  to the lines the verify step checks.
- **Rationale.** A clause that explains why the product works the way it does
  stays only when it changes what the reader does, or stops a workaround that
  would fail.
- **Choices without a recommendation.** A list of equal options makes the
  reader weigh every one. Lead with the default or the recommended option, and
  say when to pick another.

**Limitations are never cut.** This means limitations as Step 3 defines them,
not every shortfall a page lists. If a limitation is described through its
mechanism, rewrite it as impact plus mitigation. Don't remove it while the page
still promises the guarantee it weakens. A review that trims a real limitation
has made the page less accurate, not more concise. This holds even when the
limitation also raises a disclosure question, or a question about whether it's
a bug. Ask Engineering for wording and a mitigation, not for permission to
drop it.

**Possible disclosure.** Some passages describe internals that a competitor
could learn from and that have no reader consequence. Flag them. Whether a
mechanism is proprietary is Product's and Engineering's call, not the
reviewer's, so report it as a question for them rather than a verdict. A link to
a private repository or a path into product source is always a finding.

## Reporting

Report findings from the whole page down:

1. The page's job sentence, and any H2 that serves a different reader.
2. When proposing substantial trimming or restructuring, a proposed outline
   with a rough word count for each H2 now and after your changes. For a page
   that already fits its job or needs only minor edits, give a short verdict
   instead.
3. Each repeated fact, with the place it stays, or the reason the repeat
   serves the reader. Note any chunk that would work better as a fragment.
4. Passage findings as keep, summarize, move (with the reader who needs it,
   the target page type, and the path), or cut.
5. The limitation count before and after. The two numbers must match. List
   separately any passage you reclassified from limitation to edge case.

Put possible disclosure findings, and limitations that need wording or a
mitigation from Engineering, in their own section headed "Questions for
Engineering", so the author can send them on as a group.

## Changing this check

When you change this file, re-run the regression cases in
`../evals/depth-placement.md`.

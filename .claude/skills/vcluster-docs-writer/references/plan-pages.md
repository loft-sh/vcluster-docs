# Plan the pages before drafting

Most pages that say too much were planned for nobody in particular, or for
everybody at once. Decide who each page is for before you write it. Review
catches the rest, but by then the detail is written and verified, and it's
hard to cut.

How much planning you need depends on the scope of the request:

- **A whole feature.** Start with a reader map. A feature usually serves
  several readers, and one page rarely serves them all.
- **One page.** Write its job sentence. If you can't, the page needs a reader
  map after all.
- **An edit to an existing page.** Read the page's job from what's there, and
  check before you add. See "Editing Existing Documentation" in `../SKILL.md`.

## The job sentence

A page's job is one sentence: its reader, what they arrived to do, and what
they can do when they leave. "A platform admin decides whether the WEKA
integration fits and what it requires" is a job. "Everything about WEKA
storage" isn't.

If the sentence needs an "and" to join two readers, the page serves two
readers. Pick one, or plan two pages. A short verify or first-use step at the
end of a procedure is part of that procedure, not a second reader's section.

The job sentence often seeds the frontmatter `description`. Keep it in front
of you while you draft, and test each section against it. A section that
serves a different reader belongs on that reader's page.

The job also sets the depth. Give the reader what they need for this job, and
leave out internal explanation that doesn't apply to most readers. On a page
where the reader decides, explain how the feature works only as far as it
explains a guarantee or a limit they decide on. Resource kinds, field and label
names, and class names belong on the task page whose steps use them. The goal
is the right detail for this page's reader, not a shorter page.

## The reader map

For a whole feature, write the map before any page. Keep it in your working
notes or the PR description, not on a published page.

1. **List the readers.** Name each by role, the actor who holds the
   permission, such as platform admin, tenant admin, or project user. The roles
   and what each can do are on `docs/plan/roles-and-scopes.mdx`. Then use a
   persona from [Docs > Roles and personas](https://app.notion.com/p/3a5109408069816ca099c2dd6aef9309)
   in Notion to sharpen the job inside
   the role, such as an evaluator, a security reviewer, or the operator doing
   setup. Personas shape a page. Roles name the actor in a procedure. If Notion
   isn't accessible, use the repository's roles and state the assumed job in
   your working notes or PR description. Don't invent a Notion persona.
2. **Give each reader a job.** What do they arrive to do? One reader can have
   two jobs, such as deciding whether to adopt a feature and then setting it
   up.
3. **Give each job a page type.** Use the page types in
   `templates/README.md`, with Diátaxis as a guide, not a rule. Deciding is
   concept work, doing is a task, looking up a value is reference, and
   recovering from a symptom is troubleshooting.
4. **Name the page that holds each job.** Two jobs can share a page when the
   same reader does them in one sitting. Then write each page's job sentence.
5. **Give each shared fact a home.** List the requirements, defaults, and
   any limitations that more than one page needs. Give each one a home page,
   where the reader makes the decision it affects, and state it in full there.
   Other pages link to it, or restate it briefly when their reader needs it
   at that point.
   Keep requirements that determine whether the feature fits, such as supported
   versions and required network reachability, on the overview too. Put the
   instructions for meeting them, such as configuring a project setting, in
   the task page's "Before you begin" or its steps.

A map for a storage integration might look like this:

| Reader | Job | Page type | Page |
|--------|-----|-----------|------|
| Platform admin, evaluating | Decide whether the integration fits and what it requires | Concept | `overview.mdx` |
| Platform admin, setting up | Connect the storage and make it available to tenants | Task | `set-up.mdx` |
| Project user | Request a volume in a cluster | Task | A section of `set-up.mdx`, or its own page if it stands alone |
| Platform admin, operating | Fix a volume that doesn't provision | Troubleshooting | `troubleshooting.mdx` |

Shared facts in that map would include the supported storage versions, at
home on the overview where the reader decides, and the network access the
storage needs, also visible on the overview as an adoption requirement. The
setup page restates that requirement at the step that
depends on it, because a reader who arrives from search may not have read the
overview.

### Deciding the pages

The map decides pages by reader and job, not by a target count. Don't aim for
a number, and don't copy the number of pages a sibling folder has. Take page
types and paths from a sibling folder, such as another driver or integration,
and let the jobs decide how many you need.

A job gets its own page only when all of these are true:

- Its reader arrives some other way, such as search, the sidebar, or a link
  from a decision.
- The page has enough content to finish the job without going back.
- Its reader can follow it without first running the steps on another page
  in the same sitting.
- It's more than a setting or a few steps. A small job stays as a section of
  the page its reader is already on.

Steps that use resources the same reader just made, such as a network, a
credential, or an image, stay with those steps. A lasting object from an
earlier sitting or another role, such as an existing tenant or a network a
platform admin set up for project users, is a prerequisite. Name it in "Before
you begin" and link to the page that creates it. Shared placeholders such as
page variables don't count, because a new page can declare its own. A job that
fails these tests is a section of another page, not a page.

A feature that only one reader uses, with one job, is one page. That's a
valid map.

### Engineer-written first drafts

The feature template in `templates/feature.md` is a deliberate mix of concept
and task, because it's the first draft an engineer writes. When you rework one
of those drafts, map it the same way. The map tells you whether it stays one
page or splits along page types.

## Limitations

Don't plan a limitations section by default, and don't carry every gap in the
source material onto a page. Plan one when the reader would otherwise rely on
something the product doesn't do, and it changes a choice or a step. Give
each one a home where the
reader makes the decision it affects. See "Repeat on Purpose" and "Document the
Contract, Not the Implementation" in `style-guide.md`.

## Checking changes to this guidance

When changing reader planning or depth rules, run the cases in
`../evals/writer-depth.md` as well as the depth and placement cases in
`../../docs-review/evals/depth-placement.md`.

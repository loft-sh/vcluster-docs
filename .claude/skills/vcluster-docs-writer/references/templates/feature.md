# Feature page template

Docs for a new vCluster or platform feature or setting. Engineers usually
write the first draft of these pages for the features they build.

## Frontmatter

- `title` names the feature or setting, in sentence case.
- `description` says what the feature does and why someone would turn it on, in one
  sentence of 100 to 160 characters. See the `description` note in
  `section-overview.md` for why the range matters.

## 1. Overview

- **What:** a high-level description of the feature.
- **Why:** the use cases it solves, and why someone would turn it on.
- Include a diagram if the feature changes the architecture.

## 2. How to use the feature

- Describe the fields or settings the feature adds, with their defaults.
- **Always say if the feature changes default behavior**, in an info or warning
  admonition near the top of the section, before any procedure it affects.
- Start with the defaults. Add an example only for a choice the reader makes,
  one example per choice. Two examples that differ only in a value make the
  same point twice.

## 3. YAML examples

- **Add context before the YAML**, explaining the use case.
- **Comment the YAML**, explaining what each section does.
- **Add the effect after the YAML**, explaining what happens.
- Give the code block a `title`, for example `yaml title="vcluster.yaml"`.
- Give each example a heading that names the choice it shows, for example
  "Production namespace with specific naming". Skip use cases that need no
  different configuration.

## 4. Step-by-step examples

- Use `<Flow>` and `<Step>` components for multi-step procedures.
- Give each step a clear description before its commands.
- Include expected output where it helps.
- Group related examples under descriptive headings.
- For platform procedures, keep screenshots to a minimum, since the UI changes
  often. Use one where a layout or dashboard is hard to describe in words.

## 5. Verify it worked

Tell the reader how to confirm the feature is working, with a command and its
expected output where possible.

## 6. Known limitations

- Most features don't need this section. Include it for an alpha or beta
  feature, or for a gap that changes whether or how a reader uses the feature.
  Don't list bugs that don't change what the reader does. Report those to
  Engineering instead.
- Document limitations at the end of the page. If a step already states one in
  full, name it here in a line and link to the step.
- Give workarounds or alternatives where they exist.
- Include failing and working examples where they make a limitation clearer.

## 7. Admonitions

- `:::info` for neutral information and default behaviors.
- `:::warning` or `:::caution` for important limitations or immutable settings.
- `:::note` for additional helpful context.
- **Never place admonitions inside JSX components** such as `<Step>`.

## 8. Writing style

Follow [style-guide.md](../style-guide.md). The rules feature pages miss most
often: sentence case for headings, present tense, no first-person plural, and
writing from the reader's point of view.

## Before you open the PR

- Where else should the docs mention or link to this feature?
- Does it change how a user moves through an existing task?
- Does the page match the structure of similar pages in the same section?
- Does the feature need a tier badge or a version note? If it's licensed, add
  or update its entry in `src/data/features.yaml`.
- Run Vale on the page and fix what it reports.

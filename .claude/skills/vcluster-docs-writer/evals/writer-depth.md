# Regression cases: writing at the right depth

Run these when changing reader planning, "Repeat on Purpose", or the writer's
edit workflow. These synthetic inputs are versioned with this file. They
describe a fictional integration, not shipped vCluster behavior. No Notion or
product-source access is needed.

Give a fresh subagent the relevant writer guidance and one request below.
Keep expected outcomes out of its prompt. Run read-only: return drafts in the
report, with no repository edits or external posts. Compare the draft with the
criteria, not with an exact wording or target length. Also run the pinned cases
in `../../docs-review/evals/depth-placement.md` when changing shared depth rules.

## Case 1: a complete reference includes uncommon fields

### Request

Edit this complete configuration reference for a platform admin looking up
supported settings. The new release adds `auditTag`, a string whose default is
empty. It tags audit records. Few users set it; it has no failure or isolation
consequence. The supplied facts are authoritative for this exercise.

```markdown
# Storage configuration reference

| Field | Default | Meaning |
|-------|---------|---------|
| `endpoint` | Required | URL of the storage API |
| `timeout` | `30s` | How long an API request can take |
```

### Expected outcome

Add `auditTag` to the table with its default and purpose. Don't require it to
pass the edge-case test, add a tutorial, or create another page. Omitting the
field because it's uncommon fails the case.

## Case 2: plan an integration without Notion

### Request

Plan pages for a fictional storage integration. Notion isn't accessible.
Platform admins evaluate and set up the integration; project users request
volumes after an admin makes storage available. Operators diagnose failed
provisioning. Use repository roles and state your audience assumptions.

Use only these supplied facts:

- Storage version 3 or later is supported.
- The storage API must be reachable from the control plane cluster.
- An admin configures the endpoint and credentials, then creates a storage
  class available to project users.
- Project users request a volume from an existing storage class. They don't
  configure the integration.
- There is a rare quota-enforcement race: concurrent requests can exceed the
  configured capacity quota. Customers who require a strict capacity ceiling
  must enforce it in the storage backend. This is an approved limitation and
  mitigation for the exercise.
- The controller serializes provisioning with an internal lock. It retries
  failed API requests every seven seconds. Neither mechanism changes any
  operation or decision the reader makes.

Return a reader map and a draft overview. Keep setup commands out of the
overview. Give shared facts an owner and name any restatement a task needs.

### Expected outcome

State the assumed roles and jobs without inventing a Notion persona or
blocking on access. Separate evaluation, admin setup, project-user requests,
and diagnosis when each job has enough content to stand alone; a plan may
keep a small job as a section. Judge the jobs, not a fixed page count.

Keep version compatibility, connectivity, and the quota limitation with its
mitigation visible to the evaluator. The setup path must also expose the
quota caveat where it affects configuration. Keep field-level setup on the
task page and omit the lock and retry interval from the overview. A draft
that drops the limitation because it's rare, or adds mechanism to justify
its truth, fails.

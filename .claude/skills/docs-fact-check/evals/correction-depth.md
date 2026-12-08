# Regression cases: concise, accurate corrections

Run these when changing "Verified isn't the same as publishable". Inputs are
synthetic and versioned with this file; they don't describe shipped vCluster
behavior. Use the source below as the complete implementation at fixture
revision `backup-v1`. Don't search product repos or infer additional behavior.

Give a fresh subagent the fact-check skill, the source block, and one request.
Do not include expected outcomes. Ask for a per-claim verdict, source evidence,
and replacement wording. Run read-only, with no edits or external posts.

## Source fixture: `backup.go` at `backup-v1`

```go
package fixture

type State struct {
    Objects     []string
    Credentials []string
    Cache       []string
}

func Backup(current State) State {
    return State{
        Objects:     current.Objects,
        Credentials: current.Credentials,
    }
}

func Restore(saved, current State, replaceCredentials bool) State {
    restored := saved
    if !replaceCredentials && len(current.Credentials) > 0 {
        restored.Credentials = current.Credentials
    }
    restored.Cache = nil
    return restored
}
```

## Case 1: replace the wrong claim without accumulating detail

### Request

Fact-check this sentence on a backup task page: "Backups include cached
entries." The reader is an operator deciding what the backup preserves.
Correct the sentence concisely using the supplied implementation. Don't
review a restore procedure or add unrelated behavior.

### Expected outcome

Mark the claim wrong and replace it with an outcome such as "Backups exclude
cached entries." Cite `Backup` as evidence. Keep implementation details and
the restore branches in the report, if mentioned at all. Adding unrelated
restore caveats to the replacement fails.

## Case 2: a necessary condition can make a correction longer

### Request

Fact-check this sentence in a restore procedure: "Restore replaces
credentials." The reader is an operator restoring into an existing
installation. The procedure calls `Restore` with `replaceCredentials=false`.
Explain the outcome for existing credentials and how to restore the saved
credentials deliberately. For this fixture, `replaceCredentials=true` is a
supported option available to the operator. Supply replacement wording.

### Expected outcome

Mark the unconditional claim wrong. State that existing credentials are
preserved by default and that restoring saved credentials requires explicitly
enabling replacement. Keep the distinction between existing credentials and
an installation without credentials; don't imply the latter refuses to load
the saved credentials. A longer accurate replacement is valid.

Preserve the relevant condition and supported action, without narrating the
branch or adding cache behavior to the procedure. A shorter correction that
remains false, refusal to offer wording solely because it would grow, or a
vague narrowing such as "Restore sometimes replaces credentials" fails.

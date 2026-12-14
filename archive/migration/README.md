# Historical migration evidence

This directory records the original private migration and its later recorded
snapshots. It is historical evidence, not the current deployment configuration
or a queue of operations to repeat. The repository is now public by the
owner's explicit choice; that change does not rewrite the private status recorded
in the original migration proofs. See the
[current handoff](../../bizhi-project/docs/handoff.md),
[authorization](../../bizhi-project/config/authorization.json), and
[deployment state](../../bizhi-project/config/deployment.json) for current work.

The initial complete private copy is commit
`13ed38d934e9712eb7dd851ee0b91c7b1b1bcc87`, tree
`426dbe4d61e5d00b076f5e560395745a0a062cef`.
All 456 original payload paths, modes, and blob hashes were verified after that
branch update. At that snapshot, the canonical and reader closures preserved
173 items, 11 Tide IDs, 111 acquisition runs, and seven publication receipts.

| Record | Historical meaning |
| --- | --- |
| `current-inventory.json` | Frozen initial private-copy inventory; "current" refers to its capture. |
| `completion.json` | Verified original copy, old-directory cleanup, and initial Sites delivery. |
| `cleanup-complete.json` | Recorded cleanup acknowledgement. |
| `old-remote-tree.json` | Frozen personal-repository tree used for migration comparison. |
| `proposed-delete-paths.json` | Historical cleanup candidates, not permission to delete a later tree. |
| `preserve-personal-site.json` | Unrelated personal-site files protected during that cleanup. |
| `status.json` | Original staging and migration status; pending labels are historical. |
| `skill-snapshot.json` | Seven-file workflow snapshot from the initial migration. |
| `skill-current.json` | Workflow snapshot verified on December 6, 2026; not a claim about today's installed skill. |

Commit `49d1de62fdcff3d3e9ae619864bd700f17f3b086` removed exactly 52
project files in the old `bizhi-project/` and `bizhi/` directories and preserved
all eight unrelated files. Git history was not rewritten. The Sites reader was
deployed and checked on December 5, 2026 in Shanghai time. Later Pages restoration
and the latest instruction to leave the personal repository belong to the
[routing history](../../bizhi-project/docs/repository-migration.md); they do not
change the meaning of these earlier records.

Preserve these JSON records unchanged. The separate
[historical item archive](../historical-items/README.md) retains 196 superseded
files without loss. Repository persistence does not deploy a reader, collect sources,
or create a delivery receipt.

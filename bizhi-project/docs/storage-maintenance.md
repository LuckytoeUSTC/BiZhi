# Storage maintenance

Maintenance reduces obsolete working files while retaining every current Stream
item and the complete canonical history. `config/retention.json` defines the
policy. It does not delete content because it is old, missing from Tide, already
read, or hidden by Clean.

## Retention rules

| Material | Rule |
| --- | --- |
| Current canonical and public item references | Always retain the current index/feed closure. |
| Unreferenced canonical item shards | Normally wait 30 days from the first verified unreferenced observation, then archive and verify before removing the redundant working copy. |
| Exact copies already present in a verified archive | Remove without another grace period only after verifying their exact archived bytes and confirming they are still unreferenced. |
| Obsolete public item shards | Remove immediately under `public_history: latest_only`; these are replaceable reader projections. |
| Current workflow plan, active/blocked/in-flight checkpoint | Protect them; any active, blocked, or in-flight workflow causes maintenance to skip cleanup. |
| Older completed workflow plans | Require a matching completed receipt and plan hash, both the 30-day completion-age threshold and the 30-day first-unreferenced grace, then archive before removing. Exact archive proof can bypass only the unreferenced grace, not the completion-age requirement. |
| Plans without proven completion | Preserve indefinitely and skip the entire maintenance run; an orphaned file or old timestamp is not proof that work finished. |
| Small completed receipts, current canonical history, archives | Retain; maintenance does not rewrite logical acquisition or delivery history. |

The journal tracks the first unreferenced observation, not filesystem modification
time. A file that becomes referenced again loses its accumulated unreferenced age.
Removing it from the reference closure later starts a new grace period.
Read-only planning does not start or advance that persisted clock.

Only the latest public reader is supported. Maintenance does not keep old feed
generations for old open tabs; reload a stale tab to use the current reader.
Canonical format compatibility is separate from public-version retention.

## Automatic execution and receipt meaning

The durable workflow runs maintenance once when its final required successful
action is recorded: canonical persistence for a workflow without delivery, or the
actual verified delivery receipt when delivery is required. It first saves the
completed checkpoint and real phase receipt, then runs maintenance under the same
state lock. A build alone, an unfinished workflow, or a blocked final action does
not trigger this hook. Starting a later workflow preserves the preceding completed
checkpoint as a small completion receipt.

Maintenance returns a bounded summary in the completed checkpoint. Changed
journals, archives, and deletion proofs set `private_persistence_required` as a
follow-up hint: include those files in the next normal canonical synchronization.
The compatibility field name does not promise private repository visibility.
The completed acquisition, build, persistence, and delivery receipts remain valid.
Do not reopen those phases, create a new Feed on a continuation request, or make
repeated commits merely to clear a self-referential saved flag. An explicitly
requested new Feed may proceed; its normal canonical sync includes pending evidence.

A maintenance failure is recorded separately with a bounded error. It does not
turn a completed Feed into a failed acquisition or invent a new delivery receipt.
Recording the same completed action again returns its saved result; it does not
rerun either successful or failed maintenance. Inspect the saved result and use
the explicit maintenance command only when a retry is appropriate.
An interruption with maintenance still `pending` can recover by recording the
exact saved final result again after inspecting the journal.

This is a local post-success hook, with no independent polling task or scheduled
collection. `status` and continuation inspection remain read-only.

To resolve a historical persistence hint without another acknowledgement write,
use the matching verified complete tree when inspecting a completed workflow:

```bash
python tools/workflow_progress.py --root PROJECT --snapshot VERIFIED_SNAPSHOT_JSON \
  --base-tree VERIFIED_RECURSIVE_TREE_JSON show
```

The summary compares actual maintenance changes with that tree. A completed
workflow's inputs may have been superseded by later work; active-workflow guards
remain strict.

## Commands and archive adoption

Run from the verified project checkout:

```bash
python tools/storage_maintenance.py --root PROJECT plan
python tools/storage_maintenance.py --root PROJECT run
```

`plan` inspects without applying cleanup. `run` uses the same retention rules,
reference checks, state lock, archive verification, and bounded work limits as
the automatic hook. Keep the compact output in chat; full manifests stay in
files and the canonical repository. Never substitute a shell directory-age deletion for these checks.
Use the actual clock for live maintenance and omit `--now`. That option is for
isolated fixtures and deterministic review, never for shortening the grace period.
Maintenance does not require starting another source collection.

An existing archive may justify immediate duplicate-copy pruning only after
registration against an independently verified public canonical Git snapshot:

```bash
python tools/storage_maintenance.py --root PROJECT register-archive \
  --archive-root ARCHIVE_DIRECTORY --snapshot VERIFIED_SNAPSHOT_JSON \
  --base-tree VERIFIED_RECURSIVE_TREE_JSON \
  --archive-prefix archive/historical-items
```

The current snapshot supplies `repository_full_name`, integer `repository_id`,
`private: false`, `branch: main`, `head`, and `tree_sha`. The recursive tree must have that exact
tree SHA, `recursive: true`, `truncated: false`, and the complete matching blob
inventory under the archive prefix. The caller verifies remote identity and
freshness; this helper makes no network requests. Historical archive proofs
may retain their original `private: true` provenance, but a new registration
uses the actual current public-main snapshot. It independently checks every
archive file's Git blob SHA and every decoded gzip/tar member's content hash
before trusting the archived copy. A filename, earlier claim, or archive directory
alone is insufficient evidence.

## Canonical synchronization and deletion proofs

`tools/publication_manifest.py --mode plan` consumes the saved maintenance proof.
It selects only obsolete item paths whose actual Git blob SHA in the verified
base tree still equals the proof's expected SHA. Canonical removals also require
the matching archive and proof to be included in the desired canonical inventory
or already present with exactly verified base-tree SHAs. A concurrent change,
current reference, missing archive, or unproved candidate cannot be silently
deleted. Other reviewed deletions retain the existing explicit `--delete-path`
route. Receipt-only plans never delete files.

Remote-only obsolete public shards are also selected from that complete base tree
and the validated current public closure under the latest-only policy. Remote-only
canonical shards remain protected until valid archive/deletion evidence exists;
a local directory scan cannot establish their eligibility by itself.

Treat a nonzero `missing_restore_candidates` count as bounded follow-up work, not
as completed canonical cleanup. After successful collection/publication, inspect
the next candidate page and restore at most eight blobs and 8 MiB per pass. Fetch
each exact blob or raw path pinned to the same verified canonical commit. Require
both its expected Git blob SHA and the SHA-256 encoded in its filename; accept
only canonical `bizhi-project/data/items/<sha256>.json` paths and materialize them
as `data/items/<sha256>.json` without symlinks or overwriting different bytes.
Defer a blob that cannot be fetched, verified, or fitted within the remaining
budget. Keep bodies in tool orchestration/files and report only counts.

Run maintenance after this bounded restoration. A newly observed unreferenced
canonical shard starts the normal grace period unless its exact verified archive
proof already exists. Preserve missing or unverified backups and carry remaining
work forward; do not delay source acquisition with an unbounded restore loop.
Skip restoration entirely when the count is zero.

The maintenance journal and deletion candidates use immutable, hash-checked pages
of at most 128 rows and less than 240,000 serialized bytes. Unchanged pages are
reused. Both small root indexes are saved and verified before unreferenced derived
pages are pruned; a partial write preserves the previous complete page closure.
Only the live page closure is uploaded. The planner removes obsolete remote GC
pages by their exact base SHA, while retaining archives and proof payloads.

Keep archives, journals, completion receipts, and deletion manifests on the
public canonical `main` branch. The `gh-pages` reader branch receives only the
latest validated reader closure; this separation does not make main private. Commit with the expected-head lease, then verify the resulting tree;
neither local cleanup nor a prepared deletion plan proves remote persistence.

## Bounds and limits

The defaults cap each run at 256 deletions and 32 MiB of raw material added to
archives. Archive parts use at most 170,000 raw bytes to keep each serialized
ASCII part below 240,000 bytes. Additional eligible work remains pending for a
later successful workflow or explicit maintenance run. Normal reports contain
counts, reclaimed bytes, pending work, and a manifest reference, not full file
inventories or original content.

A direct maintenance report describes changes in that invocation, not proof of
remote persistence. Use the completed-workflow verified-tree comparison above to
decide whether current evidence still needs canonical synchronization.

Do not remove lock files, unknown temporary candidates, sessions, or unrelated
repository paths. Archives can continue growing because history is retained.
Removing active-tree copies does not erase Git objects from earlier commits or
shrink historical repository storage. This workflow does not force-push, rewrite
Git history, or claim to clean up the hosting provider's own deployment history.

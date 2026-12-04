# Snapshot and private persistence workflow

Use the current GitHub connector and the project `tools/publication_manifest.py`. Keep transport in the connector and deterministic path/difference logic in that helper. Do not copy its implementation into chat or the skill.

Read `project.json` first. Use only the configured `LuckytoeUSTC/BiZhi` destination and verify its repository metadata reports private and matches the configured repository ID before writing project content. The owner created this repository and its private visibility was verified on December 3, 2026. Its recorded migration status is `destination_private_verified_copy_pending`, not evidence that copying succeeded. If creation, access, or visibility verification is blocked, retain the prepared candidate and stop remote persistence. Never fall back to `LuckytoeUSTC/luckytoeustc.github.io`. That repository and its URLs are historical migration sources only; cleanup requires a verified private copy and explicit authorization.

The active mode is `private_git_only`, with no reader or public-feed URL. Private Git persistence does not deploy Pages or establish reader delivery. Do not enable Pages or run `mark-published` for this mode. Keep existing historical receipts as evidence; do not create a new delivery receipt for migration alone.

## Verify a consistent snapshot

Resolve the intended private repository's metadata, default branch, branch head, and the commit's actual tree SHA. Read the tree recursively at that same head and reject a truncated response. Do not substitute the commit SHA for the tree SHA, even if a tree lookup accepts a commit. An empty newly created repository has no existing commit/tree to invent; create and verify its authorized initial snapshot separately before routine incremental operations.

Read or materialize the project subtree with its prefix removed once. Compare Git blob SHAs and reuse unchanged local files; fetch only missing or different content at the exact head. Read the current project instructions, source policy, permission registry, and state after that verification. A cached path or an old helper receipt is not freshness evidence.

When built output exists, use manifest `--mode index` for local paths, byte counts, and SHAs without content. On a first restore, the remote tree supplies the source inventory; restore/verify source files before building. Never build from unverified code just to obtain an index.

Keep the complete remote tree in scratch. For the plan helper, set `sha` to the verified actual tree SHA and `recursive: true` only after a real recursive read; retain `truncated: false` and the returned entries. Keep transport checkpoints, session material, and local scratch paths outside committed project data. Preserve the migration candidate instead of replacing it with the older historical-source ledger.

## Build and prepare a small difference plan

Run `launch` once. Build already validates canonical state and the public payload; do not repeat the same validation subprocess by default. Keep the standalone `validate` command for diagnosis or a concrete additional risk.

Use the same `--output` for build, manifest, and committed-artifact comparison. The default is `dist`.

```bash
python tools/publication_manifest.py --root PROJECT --output dist --mode index
python tools/publication_manifest.py --root PROJECT --output dist \
  --mode plan --base-tree /absolute/scratch/remote-tree.json
```

Review the returned changed paths, unique blobs, and tree entries. Unchanged files need no upload. If the plan has no changes, skip a new commit and verify the existing private snapshot. Report private persistence, not deployed reader delivery.

An obsolete candidate is not authorization to delete it. For a verified redundant project file, remove the local file and pass its exact repository path with `--delete-path`. The plan must retain everything outside the two configured project/site prefixes; never reconstruct the repository tree from only this checkout.

Read a planned blob through the same allowlist and require its expected SHA:

```bash
python tools/publication_manifest.py --root PROJECT --output dist --mode content \
  --path REPOSITORY_PATH --expect-sha GIT_BLOB_SHA --offset 0 --limit 24000
```

Read the returned content chunks until `eof`, checking offsets and total size. A changed file must produce a new plan, not an upload under its old SHA. Keep large payloads inside tool orchestration; do not print original bodies or a full manifest into chat.

## Persist and verify

1. Verify the exact configured destination is private. Upload each changed unique blob once, awaiting mutations sequentially and verifying each returned SHA. Reuse confirmed objects after an interrupted transport only within that verified repository.
2. Create a tree based on the verified current base tree with the plan's entries, including only reviewed explicit deletions. Create the commit on the expected parent.
3. Update the default branch with `expected_sha` and `force: false`. A mismatch requires a fresh snapshot and reconciliation; never overwrite intervening changes.
4. Read back the committed tree and verify source/configuration files, canonical-state index and all referenced items, and prepared reader artifacts against their expected paths and blob SHAs. Preserve logical items, run history, and existing publication receipts. A commit acknowledgement alone is insufficient evidence of a complete migration.
5. Report the private persistence result and unresolved migration stages. Update the pending migration status only after its actual stage changes. Keep active reader/public-feed URLs null until a separately authorized deployment is established and verified.

Do not create delivery receipts or set delivery flags for a build, private commit, or migration. A future deployment must separately verify its active page and exact data before any `mark-published` operation; historical personal-site URLs cannot satisfy that requirement.

## Recover without duplicating work

After a disconnection, inspect the ref and known object results before retrying. Resume a running call where supported; retry an unconfirmed upload at most once after checking what completed. On a concurrent head change, reconcile and retry at most three times with fresh expected-head leases.

Keep all approved source/state paths within the project prefix and generated assets within the public prefix. Do not publish internal operational metadata, browser/session material, or unapproved originals. An approval rejection is not a transport-size error and must not be evaded by another upload shape.

Follow standing authorization for the requested private migration without asking again. If destination creation, privacy verification, or persistence fails, preserve completed work and report the exact unfinished stage.

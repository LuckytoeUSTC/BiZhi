# Public project storage and independent reader delivery

## Two branches with separate purposes

Use public `LuckytoeUSTC/BiZhi`, ID `1482265102`, for both purposes, with separate snapshots and exact branch checks:

| Purpose | Branch | Allowed tree |
| --- | --- | --- |
| Project persistence | `main` | Project code, canonical data, permissions, workflow, archives and prepared `bizhi/` reader copy |
| Public reader publishing | `gh-pages` | Validated `dist` closure at the root, plus empty `.nojekyll` |

The expected project-site URL is `https://luckytoeustc.github.io/BiZhi/`. The owner personally made the repository public on December 14 and explicitly transferred existing upload and publication permissions to it. Both branches are public; main holds the full authorized project and gh-pages holds the reader projection. Read current `config/deployment.json` for activation and verification status. Never substitute a prepared commit for live delivery.

The owner requires complete separation from `LuckytoeUSTC/luckytoeustc.github.io`. That repository must receive no further Feed output. Its old `bizhi/` subtree is authorized only for exact migration cleanup after independent delivery is verified. Preserve unrelated personal-site files and all history. Historical routing records remain provenance; do not globally rewrite them.

## Verify and materialize

Read the repository identity, visibility and exact selected branch head, followed by its actual complete recursive tree. Reject truncation. Compare local Git blob SHAs and fetch only missing/changed bytes pinned to that head. Preserve unrelated local edits.

Snapshot JSON includes `repository_full_name`, integer `repository_id`, `private: false`, exact `branch`, `head` and `tree_sha`. The main and reader snapshots are not interchangeable. Save the actual tree SHA with `recursive: true`, `truncated: false` and returned entries. Helpers validate the supplied bindings but do not independently query GitHub.

## Build and persist main

Begin the durable build action, build once, retain its exact digest and reuse the same output directory. Build validates canonical and public references.

```bash
python -m bizhiproof --root PROJECT build --output dist
python tools/publication_manifest.py --root PROJECT --output dist \
  --mode plan --base-tree /absolute/scratch/main-tree.json
python tools/publication_manifest.py --root PROJECT --output dist --mode content \
  --path REPOSITORY_PATH --expect-sha GIT_BLOB_SHA --offset 0 --limit 24000
```

Freeze project transport against a verified `main` snapshot. Upload changed unique blobs only and check exact content hashes. The default serialized request budget is a transport size limit, not an approval boundary. When needed, measure the full request and use the helper's supported bounded `--max-request-bytes` option; never alter canonical data to fit a request or relabel an approval refusal as a size problem.

Use the verified base tree, exact planned elements, a parent commit and an expected-head lease with `force: false`. Read back the committed tree and the affected closures. Skip commits for no-op plans. On concurrent changes, reverify, reconcile and retry at most three times; never overwrite another change.

Record main persistence with a fresh main snapshot and previous base head. A checkpoint's saved base may be the parent of its own persistence commit. Reconcile active workflow drift only after confirming unchanged logical inputs and real receipts. Completed workflow evidence remains historical. Do not create repeated acknowledgement commits to chase self-reference.

## Prepare and publish gh-pages

Verify public `LuckytoeUSTC/BiZhi`, branch `gh-pages`, and its complete tree independently. Freeze only the current canonical public projection:

```bash
python tools/prepare_pages.py --root PROJECT \
  --snapshot /absolute/scratch/gh-pages-snapshot.json \
  --base-tree /absolute/scratch/gh-pages-tree.json \
  --staging NEW_SCRATCH_DIRECTORY --expect-feed-sha256 VERIFIED_FEED_SHA256 \
  --output dist
```

The helper returns bounded transport batches, an exact final tree, expected files and a checkpoint. It rejects the personal repository, `main` as a reader target, nonpublic repository visibility, the old URL, and any bundle that differs from the current canonical public projection. The reader branch owns its whole tree; it contains only the current closure and empty `.nojekyll`. Do not copy the source tree, internal manifests, permission records or workflow evidence into it.

Push the frozen plan through the supported GitHub tools with an expected-head lease, then verify every resulting path, mode and blob SHA. On drift, rebuild the plan from fresh verified metadata without forcing. Pages setup uses `Deploy from a branch`, `gh-pages`, `/(root)`. The branch must exist first. The current public repository supports this branch-based Pages route. Future visibility, account-plan or hosting-provider changes require their own owner instruction; do not make them automatically to work around a blocker.

After deployment, verify the configured Pages source, successful workflow tied to the exact reader commit, actual project URL, current feed bytes, every referenced shard and reader rendering. Verify access without a GitHub login. An old personal-site page serving the same digest does not prove this independent deployment succeeded.

```bash
python -m bizhiproof --root PROJECT mark-published \
  --feed PROJECT/dist/data/feed.json --url https://luckytoeustc.github.io/BiZhi/
```

Persist the genuine new-URL receipt to public main. Receipt identity is URL-aware: unchanged bytes at the new destination require that destination's receipt; old receipts stay intact. Host migration does not collect sources or advance Tide/source freshness.

## Finish the current migration

Follow `config/deployment.json.hosting_migration` and its evidence reference. Keep it separate from the completed Feed checkpoint. After independent delivery is fully verified, re-read the personal repository's fresh head/tree and delete only its reviewed `bizhi/` subtree. Preserve the eight audited personal-site files and any newer unrelated paths by exact hashes. Verify the resulting tree, the personal site's deployment, and the independently served reader after cleanup. Only then mark the migration complete.

The earlier Sites retirement is owner-managed, with `automatic_followup: false` and `retiring_site: null`. Do not reopen login or deletion from a stale skill setting or historical receipt. Preserve its evidence without treating it as a current migration action.

## Maintain storage without another collection

The final successful workflow action triggers maintenance once. Preserve its success receipt even if later cleanup fails. Follow `docs/storage-maintenance.md` and `config/retention.json`; status/resume is read-only and never starts a polling task.

Unreferenced canonical shards normally wait 30 days from first verified unreferenced observation and require a verified archive. Exact duplicate copies already independently verified in an archive may be pruned immediately. Completed workflow plans require proven completion and the specified age checks. Preserve active checkpoints and unproved plans. Obsolete reader shards and derived GC pages may be removed only through verified current-closure and base-SHA proofs. Keep current Stream content, logical history and existing Git history.

Run maintenance with the actual clock, never a fabricated `--now` to shorten retention. Include changed archives, journals and proofs in the next normal project sync. Treat `private_persistence_required` as a hint to compare with the current tree, not a reason for endless receipts or a new Feed.

For missing canonical restore candidates, fetch at most eight blobs and materialize at most 8 MiB per pass from the same verified public main snapshot. Accept only `bizhi-project/data/items/<sha256>.json`, verify both Git blob SHA and filename SHA-256, avoid symlinks and preserve differing existing bytes. Defer unverified or over-budget files. Then run ordinary maintenance, retaining grace unless exact archive proof allows immediate reclamation. Skip a zero candidate count.

## Honor current authorization

Use the December 12 recurring content/upload approval and December 6 project inheritance together with the independent-repository requirement and `owner-approval-20261214-public-repository-transfer`. This latest instruction permits full project uploads to public main and reader publication from public gh-pages; it supersedes earlier private-only restrictions at this repository and the old personal-site destination. Historical approval text remains evidence. Never upload credentials, session cookies or unrelated personal information. Do not ask again solely because a new task or chat began. Do not change plugin permissions. Report an actual platform rejection with its exact action and stated reason; never retry it through a disguised upload or alternate transport.

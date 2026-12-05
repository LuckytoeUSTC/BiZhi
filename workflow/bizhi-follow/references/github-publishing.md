# Private persistence and public reader delivery

Use the current GitHub connector, project `tools/publication_manifest.py`, and Sites skill. Read `project.json` for routing. Source repository `LuckytoeUSTC/BiZhi` (ID `1482265102`) must remain private. Its public reader has a separate Sites project; deploy only validated generated `dist` output. Keep canonical data, configuration, instructions, authorization, workflow, and source internals private.

The old personal-site project directories were removed in cleanup commit `49d1de62fdcff3d3e9ae619864bd700f17f3b086`, tree `107f6619c94fa240bb05fc24be941dc8eb22d558`. All 52 old project files were removed while eight unrelated personal-site files were preserved. This is completed history, not a pending confirmation or repeatable migration action. Do not use the old repository or historical URL as a fallback reader destination.

## Verify and materialize a snapshot

Verify the configured repository's identity, private visibility, default branch, exact head, and actual commit tree SHA. Read the complete recursive tree at that head and reject truncation. Compare local Git blob SHAs and fetch only missing/changed content at that exact head; preserve unrelated local edits. Never trust a path, saved head, or previous receipt as freshness evidence.

Retain the complete remote tree in scratch. For manifest planning, `sha` is the actual verified tree SHA; set `recursive: true` only after a recursive read and keep `truncated: false` plus returned entries. Workflow snapshot JSON contains repository name/ID, private visibility, branch, head, and tree SHA. Helpers validate caller-supplied facts and local bindings; they do not query GitHub independently.

## Build and prepare a small difference

Begin the durable build action, run the project's build once, and record its feed digest. Build already validates canonical state and public projection. Repeat validation only for a concrete additional risk. Use the same output directory throughout; default `dist`.

```bash
python -m bizhiproof --root PROJECT build --output dist
python tools/publication_manifest.py --root PROJECT --output dist --mode index
python tools/publication_manifest.py --root PROJECT --output dist \
  --mode plan --base-tree /absolute/scratch/remote-tree.json
python tools/publication_manifest.py --root PROJECT --output dist --mode content \
  --path REPOSITORY_PATH --expect-sha GIT_BLOB_SHA --offset 0 --limit 24000
```

Keep full inventories/content in files or tool orchestration. Show counts and changed paths only when useful. Upload each changed unique blob once; check expected SHA and chunk offsets through EOF. If local bytes changed, replan. Skip a new commit when no paths changed. The planner may select exact obsolete item paths from verified maintenance proofs only when the base Git blob SHAs still match and required canonical archives/proofs are present. Other deletions require explicit reviewed paths; an unproved redundant-file candidate alone is insufficient. Preserve unrelated repository paths and history.

## Persist privately

Use the current verified tree as the base, create the exact planned entries and commit, then update the branch with an expected-head lease and `force: false`. Verify returned blob SHAs, the committed tree, canonical item-reference closure, and expected source/config/prepared artifact paths. Reuse confirmed objects only inside this verified repository after an interrupted transport. On conflict, reverify, reconcile, and retry at most three times; never overwrite concurrent changes.

Record private persistence using a freshly verified snapshot and previous base head. Keep workflow files private. Persist useful checkpoints at meaningful boundaries so a new chat can restore the current action without reading conversation history. A commit containing a checkpoint necessarily has a newer SHA than that checkpoint's saved base. Active workflows fail closed on this drift; after verifying unchanged logical inputs, reconcile with the current checkpoint digest, previous head, and snapshot evidence. Completed workflows retain historical receipts and report superseded inputs; use the optional verified-tree comparison for current maintenance needs. Do not use `--unblock` unless an actual external blocker was resolved, and do not create repeated commits to chase self-referential head equality.

## Deploy and verify the public reader

Use the configured Sites project and its documented deployment workflow. Package only the generated public output, with index/assets and projected `data/feed.json` plus its referenced item shards. Never include the private source tree, full canonical ledger, operational configuration, authorization registry, or workflow checkpoints. Keep repository visibility private.

The expected URL is not proof of a live deployment. Keep active `reader_url` and `public_feed_url` null while deployment is pending. After Sites reports a completed deployment, verify the actual page and the exact feed/shard bytes or their recorded digests. Then record the actual active URLs and, when appropriate, create the delivery receipt through the existing `mark-published` contract. Preserve historical receipts. Never mark delivery for a build, private commit, or pending deployment.

## Consume automatic storage maintenance

The final required successful workflow receipt triggers the repository's maintenance hook once. It saves completion first; a cleanup error remains separate from that successful Feed. Repeating a result record or reading status does not rerun cleanup. Report its bounded counts, pending work, and proof reference; keep inventories private on disk.

Follow `docs/storage-maintenance.md` and `config/retention.json`. Unreferenced canonical shards normally wait 30 days from first observation, then require a verified archive. Exact copies already verified in an archive may be pruned immediately. Completed plans require a matching completion receipt and both age checks; archive proof can bypass only the unreferenced grace. Active checkpoints and unproved orphan plans block cleanup. Obsolete public shards may be removed immediately because only the latest reader is supported. Upload only live GC metadata pages; unchanged pages are reused and obsolete derived pages are removed with verified SHA/closure checks. Keep all current Stream content and canonical history; do not rewrite Git history or promise archives stop growing.

Run live maintenance with the actual clock, omitting `--now`; use that override only in isolated fixtures or deterministic review, never to shorten the grace period. Maintenance alone requires no new source collection.

`private_persistence_required` is a follow-up hint: include new archives, journals, completion receipts, and deletion proofs in the next normal private sync. It does not reopen acquisition/build/delivery, require a new Feed on resume, or block an explicitly requested new Feed. Do not create a self-referential loop of commits to clear a stored flag. Never add independent polling, re-register an archive from its name alone, or assume local cleanup proves remote deletion. Use the verified recursive-tree/archive adoption recipe in the project guide when existing archives need to establish duplicate-copy proof.

When the compact summary reports `missing_restore_candidates`, read only the next bounded candidate page from its saved plan/metadata. After successful collection/publication, fetch at most eight canonical blobs and materialize at most 8 MiB per pass from that same verified private snapshot. Use exact Git blob SHAs or raw paths pinned to its commit; check both Git SHA and the filename SHA-256. Accept only `bizhi-project/data/items/<sha256>.json`, restore to the matching local `data/items/` path without symlinks, and preserve any differing existing bytes. Keep payloads inside orchestration/files; report counts only. Defer unavailable, unverified, or over-budget blobs and all remaining pages. Run ordinary maintenance after the bounded restore: new unreferenced files enter the grace period unless exact archive proof permits immediate pruning. Skip a zero count. This follow-up must not become an unbounded prerequisite for the next collection, and it never establishes total physical Git shrinkage.

## Recover and authorization

Use original authorization evidence already available in the session and repository's authorization registry. Retrieve a missing applicable original evidence reference once; do not re-ask merely because this is a new chat. Recorded authority cannot change platform controls or override an actual approval rejection. Do not change GitHub permission settings. If review blocks an action, use only a materially safer authorized alternative; otherwise report the exact action/reason and request the needed confirmation. Never retry the same rejection through another upload shape.

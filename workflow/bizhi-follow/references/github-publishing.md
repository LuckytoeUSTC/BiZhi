# Private persistence and public reader delivery

Use the current GitHub connector and repository helpers. Read `project.json` for the two distinct destinations. Source repository `LuckytoeUSTC/BiZhi` (ID `1482265102`) remains private. The owner explicitly restored the original GitHub Pages destination: public `LuckytoeUSTC/luckytoeustc.github.io` (ID `1450026826`), branch `main`, prefix `bizhi/`, URL `https://luckytoeustc.github.io/bizhi/`. Only validated generated `dist` output belongs there. Keep canonical data, configuration, instructions, authorization, workflow, archives, and source internals private. Preserve every public repository path outside `bizhi/` and all history.

Cleanup commit `49d1de62fdcff3d3e9ae619864bd700f17f3b086`, tree `107f6619c94fa240bb05fc24be941dc8eb22d558`, removed the old project directories while preserving eight unrelated personal-site files. Retain that historical evidence. The current explicit instruction reauthorizes only the generated public `bizhi/` subtree; never restore `bizhi-project/` or private records publicly. The assistant selected the temporary Sites host under the earlier public-reader authorization; it was not the owner's selection of a replacement domain. Do not switch provider or domain automatically again.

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

For private transport, the preparation helper's 350,000-byte default is a conservative request budget, not an approval boundary. If one exact serialized request exceeds it, measure the full escaped request and use the existing `tools/prepare_transport.py --max-request-bytes` option with a verified sufficient bounded value. This Pages-restoration private save uses `500000`: its intact 397,779-byte state index needs a 443,570-byte request. Keep complete payloads inside orchestration/files and use supported exact content reads; never drop receipts, rewrite canonical data, or start a format refactor merely to fit that default. Public Pages transport remains at 350,000 bytes for this operation. An actual approval rejection is separate and must not be relabeled or bypassed as a size issue.

## Persist privately

Use the current verified tree as the base, create the exact planned entries and commit, then update the branch with an expected-head lease and `force: false`. Verify returned blob SHAs, the committed tree, canonical item-reference closure, and expected source/config/prepared artifact paths. Reuse confirmed objects only inside this verified repository after an interrupted transport. On conflict, reverify, reconcile, and retry at most three times; never overwrite concurrent changes.

Record private persistence using a freshly verified snapshot and previous base head. Keep workflow files private. Persist useful checkpoints at meaningful boundaries so a new chat can restore the current action without reading conversation history. A commit containing a checkpoint necessarily has a newer SHA than that checkpoint's saved base. Active workflows fail closed on this drift; after verifying unchanged logical inputs, reconcile with the current checkpoint digest, previous head, and snapshot evidence. Completed workflows retain historical receipts and report superseded inputs; use the optional verified-tree comparison for current maintenance needs. Do not use `--unblock` unless an actual external blocker was resolved, and do not create repeated commits to chase self-referential head equality.

## Prepare and publish the public Pages subtree

Verify the public repository's exact identity, public visibility, `main` head, and complete recursive tree separately from the private source snapshot. Save a public snapshot with `repository_full_name`, integer `repository_id`, `private: false`, `branch: main`, `head`, and `tree_sha`; optional `tree` must equal `tree_sha`. Never pass this public snapshot to private workflow or persistence helpers. Build once from the verified private source, retain its exact feed SHA-256, and freeze only the validated public closure:

```bash
python tools/prepare_pages.py --root PROJECT \
  --snapshot PUBLIC_SNAPSHOT_JSON --base-tree PUBLIC_RECURSIVE_TREE_JSON \
  --staging NEW_SCRATCH_DIRECTORY --expect-feed-sha256 VERIFIED_FEED_SHA256 \
  --output dist
```

The helper creates bounded `batches/*.json`, `final-tree.json`, `plan.json`, `expected-files.json`, and `checkpoint.json`. Its compact `bizhi-frozen-pages-transport-v1` summary reports counts, digest, expected head, and no-op status without file bodies. It independently checks that the bundle equals the current canonical public projection, rejecting unexpected private material; it performs no remote write or independent remote verification. Use its frozen bytes and expected-head lease. Upload only the required unique blobs, preserve every path outside `bizhi/`, and remove stale regular blobs within that subtree only through the plan's exact base-SHA checks. Keep only the latest public closure; never copy the whole private repository or an internal source manifest into the public target. The final tree uses SHA references and preserves the personal-site root. If the branch advances, reverify and prepare a new plan; never force-push.

After the public commit, read the complete resulting tree and compare it with `expected-files.json`, including all preserved personal paths. Wait for the existing GitHub Pages deployment, then verify the original URL, exact current feed bytes, every referenced shard, and reader rendering. A successful commit or build is not live-delivery proof. Record a genuine Pages receipt using the actual original URL even when the feed digest matches a previous Sites delivery; receipt idempotency is URL-aware, and legacy receipts remain history. This host restoration does not collect sources or advance Tide/source freshness.

```bash
python -m bizhiproof --root PROJECT mark-published \
  --feed PROJECT/dist/data/feed.json --url https://luckytoeustc.github.io/bizhi/
```

Persist that new receipt privately. The same feed at the same URL reuses its receipt; the same bytes at the newly restored Pages URL require the corresponding Pages receipt. Do not rebuild or reacquire solely to manufacture a different digest.

## Retire the extra Sites project

Only after the Pages reader and complete current public closure are verified, remove the specifically identified extra Sites project `appgprj_6b133223e54c8191b54ce6161528544f`. Prefer the supported management capability; use the documented cloud browser only when the connector cannot perform the authorized deletion. Verify the actual resulting state. Do not delete another project, remove personal-site files, or create another host. Preserve historical deployment/receipt evidence privately. Keep deletion marked pending if a real review or access blocker remains, and report that exact blocker without claiming success or using a different transport to evade review.

Use `config/deployment.json.retiring_site` as the current continuation record. Its exact project ID, status, and recorded blocker must survive completion of the Pages launch; the skill wrapper surfaces them as a compact `retirement` follow-up. On a new-chat `resume`, continue that authorized retirement after Pages verification instead of starting another Feed or treating a completed delivery receipt as proof of deletion. If a cloud sign-in is actually required, first complete all authorized Pages work, then use the documented browser handoff for that observed blocker. Do not solicit login speculatively or mark the Sites project deleted until its actual state is verified.

## Consume automatic storage maintenance

The final required successful workflow receipt triggers the repository's maintenance hook once. It saves completion first; a cleanup error remains separate from that successful Feed. Repeating a result record or reading status does not rerun cleanup. Report its bounded counts, pending work, and proof reference; keep inventories private on disk.

Follow `docs/storage-maintenance.md` and `config/retention.json`. Unreferenced canonical shards normally wait 30 days from first observation, then require a verified archive. Exact copies already verified in an archive may be pruned immediately. Completed plans require a matching completion receipt and both age checks; archive proof can bypass only the unreferenced grace. Active checkpoints and unproved orphan plans block cleanup. Obsolete public shards may be removed immediately because only the latest reader is supported. Upload only live GC metadata pages; unchanged pages are reused and obsolete derived pages are removed with verified SHA/closure checks. Keep all current Stream content and canonical history; do not rewrite Git history or promise archives stop growing.

Run live maintenance with the actual clock, omitting `--now`; use that override only in isolated fixtures or deterministic review, never to shorten the grace period. Maintenance alone requires no new source collection.

`private_persistence_required` is a follow-up hint: include new archives, journals, completion receipts, and deletion proofs in the next normal private sync. It does not reopen acquisition/build/delivery, require a new Feed on resume, or block an explicitly requested new Feed. Do not create a self-referential loop of commits to clear a stored flag. Never add independent polling, re-register an archive from its name alone, or assume local cleanup proves remote deletion. Use the verified recursive-tree/archive adoption recipe in the project guide when existing archives need to establish duplicate-copy proof.

When the compact summary reports `missing_restore_candidates`, read only the next bounded candidate page from its saved plan/metadata. After successful collection/publication, fetch at most eight canonical blobs and materialize at most 8 MiB per pass from that same verified private snapshot. Use exact Git blob SHAs or raw paths pinned to its commit; check both Git SHA and the filename SHA-256. Accept only `bizhi-project/data/items/<sha256>.json`, restore to the matching local `data/items/` path without symlinks, and preserve any differing existing bytes. Keep payloads inside orchestration/files; report counts only. Defer unavailable, unverified, or over-budget blobs and all remaining pages. Run ordinary maintenance after the bounded restore: new unreferenced files enter the grace period unless exact archive proof permits immediate pruning. Skip a zero count. This follow-up must not become an unbounded prerequisite for the next collection, and it never establishes total physical Git shrinkage.

## Recover and authorization

Use original authorization evidence already available in the session and repository's authorization registry. Retrieve a missing applicable original evidence reference once; do not re-ask merely because this is a new chat. Recorded authority cannot change platform controls or override an actual approval rejection. Do not change GitHub permission settings. If review blocks an action, use only a materially safer authorized alternative; otherwise report the exact action/reason and request the needed confirmation. Never retry the same rejection through another upload shape.

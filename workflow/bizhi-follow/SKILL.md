---
name: bizhi-follow
description: Continue and operate Liqi Ding's BiZhiProof-Tool with resume, feed, status, seek, and launch. Use when the user says continue or resume this project, checks Bilibili and Zhihu updates, inspects saved progress, completes selected entries, or maintains the private source and public reader. Reuse verified GitHub state and compact durable checkpoints; keep chat in Chinese and controls in English.
---

# BiZhi Follow

Keep chat concise and Chinese, controls English, and all code/comments ASCII. Reuse repository collectors, normalizers, storage, and publishing helpers. Keep work manual unless scheduling is explicitly requested.

| Request in this project's context | Module | Action |
| --- | --- | --- |
| Continue, resume, or carry on in a new chat | `resume` (`continue` alias) | Read the existing checkpoint and its next action. Never start a new Feed pass. |
| Check current followed-creator updates | `feed` | Start one discovery run within the requested window, or resume unfinished work. |
| Inspect saved progress | `status` | Read compact status and checkpoint; no collection or writes. |
| Complete selected entries or retry saved gaps | `seek` | Supplement selected targets; do not advance Tide. |
| Build and deliver prepared work | `launch` | Prepare or resume the durable build, private persistence, and requested public delivery stages. |

Do not trigger on unrelated uses of these words.

## Restore only necessary context

1. Read [project.json](references/project.json). Keep source, canonical state, history, and workflow in private `LuckytoeUSTC/BiZhi`, ID `1482265102`. The owner now explicitly requires the original GitHub Pages reader at `https://luckytoeustc.github.io/bizhi/`: only validated public output may enter `bizhi/` on public `LuckytoeUSTC/luckytoeustc.github.io`, ID `1450026826`, branch `main`. Preserve every personal-site path outside that subtree. This instruction supersedes the previous Sites route and old blanket prohibition on that public subtree; it does not authorize public source or canonical records.
2. Use current GitHub capabilities to verify repository identity/private visibility, default branch, exact head, actual tree SHA, and complete recursive tree. Reuse local files only after comparing their Git blob SHAs at that same head; preserve unrelated edits. Never run project initialization on continuation.
3. Read verified `AGENTS.md`, `config/authorization.json`, `config/deployment.json`, and `data/workflow/current.json` when present. Read the short `docs/handoff.md` for current maintenance progress or when no workflow checkpoint exists. Read `docs/authorization-and-continuation.md` for authorization or handoff work, `docs/collection-contract.md` for collection, and `docs/reader-contract.md` for UI changes. Load only the relevant contract sections and source/creator configuration. Do not print the full canonical ledger, full plan, known-ID lists, originals, or manifest into chat.
4. Save the caller-verified private source snapshot as scratch JSON with `repository_full_name`, integer `repository_id`, `private: true`, `branch`, `head`, and `tree_sha`. Both hashes are actual 40-character Git SHAs. Workflow commands always use this private snapshot. Pages publishing uses a separate public snapshot and tree as described in the publishing reference. Helpers check supplied bindings; they do not independently query or verify GitHub.
5. For a continuation request, run `resume` first. Follow its saved next action and stable run IDs. A completed Pages launch does not complete a pending Sites retirement: read the compact `retirement` follow-up from the verified deployment config and retain any recorded access blocker. A missing checkpoint means inspect saved status/task evidence; it does not authorize or start a replacement Feed pass.

Use standing authorization already supported by the session. If original authorization evidence is missing, retrieve the applicable original conversation or evidence reference once, record its provenance, and continue within its scope. A saved grant/checkpoint documents authority; it cannot transfer platform permissions, override automatic review, or guarantee one-word approval. Keep the current GitHub permission setting unchanged. Ask only when an actual approval block cannot be resolved through an authorized safer action; explain the blocked action and reviewer reason.

```bash
python /absolute/skill/path/scripts/run_workflow.py resume \
  --repo-root PROJECT --snapshot /absolute/scratch/verified-snapshot.json \
  --base-tree /absolute/scratch/verified-recursive-tree.json
python /absolute/skill/path/scripts/run_workflow.py feed \
  --repo-root PROJECT --snapshot /absolute/scratch/verified-snapshot.json \
  --days 10 --authorization-ref ORIGINAL_EVIDENCE_REF --delivery-requested
python /absolute/skill/path/scripts/run_workflow.py seek \
  --repo-root PROJECT --snapshot /absolute/scratch/verified-snapshot.json \
  --item-id PLATFORM_CONTENT_ID --delivery-requested
python /absolute/skill/path/scripts/run_workflow.py status \
  --repo-root PROJECT --snapshot /absolute/scratch/verified-snapshot.json
```

The wrapper returns compact JSON. `feed`, `seek`, and `launch` prepare durable work; perform only the reported next action. `launch --output dist` returns the build command, which must run after `begin`. Optional `--base-tree` compares completed maintenance with the matching caller-verified remote tree without writing an acknowledgement. The old `--remote-head` option remains a matching assertion with `--snapshot`; without a snapshot it permits only read-only compact status/planning. It never establishes remote verification.

## Execute one bounded action at a time

Read [collection.md](references/collection.md) for source collection and the progress helper's exact begin/record recipe. Preserve original text, verified permissions, default comment-preview evidence, and current fingerprint-bound AI Reviews. Comments are best effort: stop at the first issue and record it; do not reopen a comment-only backlog automatically.

Use compact `status --compact --limit 5` or `plan --mode feed|seek --compact --limit 5`. Request only the next needed plan section/page. Cursor tokens freeze the time window and reject changed plans. Read the frozen plan from its saved path when its exact action target is needed; do not emit the whole file. Keep `--root` before project CLI subcommands.

Use the documented cloud browser for source interaction. Do not use the user's computer browser or export sessions, hidden state, cookies, or private requests. Pause video pages before other work and keep automatic playback disabled. Keep official external embeds only.

Read [github-publishing.md](references/github-publishing.md) for persistence and Pages publishing. Use only the authorized repository, `main` branch, `bizhi/` prefix, and original domain; never switch provider or domain automatically. Public delivery may contain only validated `dist` output. Never deploy canonical data, source configuration, authorization records, workflow checkpoints, or source-tree internals. A private commit and a prepared build are separate from a verified live public reader. Restoring the host requires no new Feed. Delete the specifically identified extra Sites project only after the Pages reader and complete current closure have been verified; keep any actual deletion blocker explicit.

## End with a small, durable handoff

Checkpoint each meaningful action and privately persist useful work. Keep completed stages and blockers on disk; report only the result, relevant counts, active URL when actually verified, and one next action. Avoid reprinting plans, policy text, inventories, and repeated validations. On resume, inspect in-flight results before retrying; use `record_existing_ingest` when supplied. Keep actual failure evidence and never relabel missing coverage as success.

After the final successful durable action, consume its compact automatic maintenance result. Follow verified `config/retention.json` and `docs/storage-maintenance.md`; do not install a polling task or rerun cleanup on each status/resume. Include changed archives/journals/proofs in the next private sync when `private_persistence_required` is reported, without reopening completed phases or chasing a saved flag with repeated commits. Retain all current Stream items and canonical history; only the latest public reader is supported. Use verified archive and deletion proofs, never directory age or unreviewed shell removal.

If the compact publication/maintenance summary reports missing canonical restore candidates, perform the bounded post-success restore in `github-publishing.md`: at most eight blobs and 8 MiB per pass, then normal maintenance. Skip a zero count, defer unverified or over-budget work, and never claim all remote history copies were reclaimed while candidates remain.

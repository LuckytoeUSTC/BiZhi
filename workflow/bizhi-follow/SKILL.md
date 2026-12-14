---
name: bizhi-follow
description: Continue and operate Liqi Ding's BiZhiProof-Tool with resume, feed, status, seek, and launch. Use for saved project work, Bilibili and Zhihu updates, selected-entry completion, repository maintenance, or delivery of the independent public reader. Restore verified GitHub project state and durable checkpoints; keep chat Chinese and reader controls English.
---

# BiZhi Follow

Keep chat concise and Chinese, controls English, and code/comments ASCII. Reuse the repository collectors, normalizers, storage and publishing helpers. Keep work manual unless scheduling is explicitly requested.

| Project request | Module | Action |
| --- | --- | --- |
| Continue or resume | `resume` (`continue` alias) | Follow the saved action and any current hosting-migration follow-up. Never infer a new Feed. |
| Check current creator updates | `feed` | Start one requested discovery run, or resume unfinished work. |
| Inspect saved progress | `status` | Read compact state; do not collect or write. |
| Complete selected entries | `seek` | Supplement selected targets without advancing Tide. |
| Deliver prepared work | `launch` | Build, save to the public project repository and verify the requested reader delivery. |

Do not trigger on unrelated uses of these words.

## Restore the current project

1. Read [project.json](references/project.json). Use public `LuckytoeUSTC/BiZhi`, ID `1482265102`: `main` holds the project and canonical records; separate `gh-pages` holds only the validated reader at its root. The expected public URL is `https://luckytoeustc.github.io/BiZhi/`. The owner requires complete independence from the personal website repository. Never publish BiZhi into `LuckytoeUSTC/luckytoeustc.github.io` again. Its old `bizhi/` subtree is authorized only for reviewed migration cleanup after the independent reader is live and verified.
2. Verify repository identity and public visibility, then the exact `main` head, actual tree SHA and complete recursive tree. Reuse local bytes only when their Git blob SHAs match that snapshot; preserve unrelated edits. Verify `gh-pages` separately for reader writes. Never initialize a replacement project on continuation or pass a reader-branch snapshot to main persistence.
3. Read verified `AGENTS.md`, `config/authorization.json`, `config/deployment.json`, `data/workflow/current.json` and the concise `docs/handoff.md`. Read other contracts only for the relevant action. Do not print the canonical ledger, full plans, bodies or transport payloads into chat.
4. Record the caller-verified public repository snapshot in scratch with `repository_full_name`, integer `repository_id`, `private: false`, `branch: main`, `head` and `tree_sha`. Helpers check these bindings; they do not independently query GitHub. Reader transport uses another snapshot with `branch: gh-pages`, even though the repository identity is the same.
5. Run `resume` first for continuation. Keep completed Feed receipts complete. A prepared reader branch is not live delivery: follow `config/deployment.json.hosting_migration` until its exact activation, verification and old-subtree cleanup steps are complete. Do not open a replacement Feed to resolve a hosting issue. The old Sites retirement belongs to the owner and has no automatic follow-up.

Combine standing content/upload authority `owner-approval-20261212-recurring-uploads-and-pages`, project inheritance `owner-approval-20261206-project-inheritance`, the independent-repository requirement, and current public repository authority `owner-approval-20261214-public-repository-transfer`. The owner personally made BiZhi public and transferred all existing upload and publication permission to it, including full canonical state, workflow records and project archives on main. This later instruction supersedes earlier private-only restrictions and the historical personal-site destination. Keep indefinite authorization across project chats; do not ask again merely because the date, size or task changed. Evidence cannot override platform review or grant plugin permissions. Report an actual rejected action and its stated reason; never evade it through another transport.

```bash
python /absolute/skill/path/scripts/run_workflow.py resume \
  --repo-root PROJECT --snapshot /absolute/scratch/main-snapshot.json \
  --base-tree /absolute/scratch/main-recursive-tree.json
python /absolute/skill/path/scripts/run_workflow.py feed \
  --repo-root PROJECT --snapshot /absolute/scratch/main-snapshot.json \
  --days 10 --authorization-ref ORIGINAL_EVIDENCE_REF --delivery-requested
python /absolute/skill/path/scripts/run_workflow.py seek \
  --repo-root PROJECT --snapshot /absolute/scratch/main-snapshot.json \
  --item-id PLATFORM_CONTENT_ID --delivery-requested
python /absolute/skill/path/scripts/run_workflow.py status \
  --repo-root PROJECT --snapshot /absolute/scratch/main-snapshot.json
```

The wrapper returns compact JSON. Perform only the saved next action. `launch --output dist` supplies a build command to run after `begin`. Optional `--base-tree` checks current maintenance persistence without an acknowledgement write. Legacy `--remote-head` alone permits only read-only status/planning, never a claimed remote verification.

## Perform bounded work

Read [collection.md](references/collection.md) for source collection and the begin/record recipe. Preserve source originals, author identity, permissions, default comment previews and fingerprint-bound AI Reviews. Comments are best effort: stop at the first issue, preserve valid partial material, and continue. Never automatically reopen a comment-only backlog.

Use compact `status --compact --limit 5` and bounded plan pages. Preserve the frozen plan and stable run IDs; do not emit whole inventories. Keep `--root` before project CLI subcommands.

Use only the documented cloud browser `cdp`. Never inspect or control the owner's computer browser, export sessions/cookies, use hidden state or issue private browser requests. Pause video pages before other work and keep official external embeds only.

Close finished project source, duplicate and intermediate cloud tabs after saving their evidence at phase boundaries and before ending. Keep the useful result tab and any active authentication or unsaved-work handoff. Leave unrelated or unknown tabs alone. Routine tab cleanup is authorized normal work; it needs no separate confirmation and creates no scheduled task.

Read [github-publishing.md](references/github-publishing.md) for separate `main` persistence and `gh-pages` delivery. Publish only validated `dist` output plus an empty root `.nojekyll` to gh-pages. Canonical state, permissions, workflow records, archives and source internals are authorized public main content; exclude them from the reader branch. Never upload credentials, session cookies or unrelated personal information. Do not switch repository visibility, provider, account plan or domain to work around a blocker. Record and surface actual Pages setup or authentication requirements.

## Finish with durable evidence

Persist meaningful checkpoints to the authorized public main branch. Report the observed outcome, relevant counts, an actually verified live URL, and a remaining action when blocked. A Git commit, prepared build and live deployment are separate facts. Preserve failed or partial observations honestly.

Consume the completed-workflow maintenance hook once. Follow `config/retention.json` and `docs/storage-maintenance.md`: keep all current Stream items and logical history; only the latest reader is supported. Apply archive/deletion proofs and real age checks. Include changed maintenance records in the next normal project sync without reopening completed collection or chasing a self-referential saved flag.

When a compact maintenance summary reports missing canonical restore candidates, follow the publishing reference's bounded restore: at most eight blobs and 8 MiB per pass. Skip zero, defer unverified or over-budget work, and never claim unverified remote/history reclamation.

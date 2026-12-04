---
name: bizhi-follow
description: Operate Liqi Ding's BiZhiProof-Tool reader with feed, status, seek, and launch. Use for manually checking Bilibili and Zhihu updates, inspecting saved progress, completing selected entries, or maintaining the private reader project. Reuse private GitHub state and the existing CLI; keep chat in Chinese and controls in English.
---

# BiZhi Follow

Operate the existing reader through four modules. Keep chat in Chinese and controls in English. Reuse the repository implementation; do not recreate collectors, state storage, or publication code for a routine run. Do not schedule recurring work unless requested.

| Request in this project's context | Module | Scope |
| --- | --- | --- |
| Check followed creators or collect current updates | `feed` | Discover within the current window, resolve planned gaps, refresh requested discussions, and persist to the verified private repository under standing authorization. |
| Inspect saved progress or remaining gaps | `status` | Read saved state and publication evidence; no browser collection or writes. |
| Complete an item, recheck an edit, or retry saved gaps | `seek` | Use selected item targets, or saved gaps when no item is named; supplement without advancing Tide. |
| Persist prepared work | `launch` | Build and validate, then persist and verify the private repository; no source collection or reader deployment. |

Do not trigger on unrelated uses of these common words.

## Establish the current project

1. Read [project.json](references/project.json) for the intended repository, required visibility, migration status, prefixes, and active URLs. The local path is a convenience, not proof of remote persistence. The configured destination is `LuckytoeUSTC/BiZhi`, required to be private. The complete 456-file copy was verified at commit `13ed38d934e9712eb7dd851ee0b91c7b1b1bcc87`, tree `426dbe4d61e5d00b076f5e560395745a0a062cef`. The current stage is `private_copy_verified_cleanup_pending_confirmation`: routine private project work is authorized; only deletion of the two old project directories awaits explicit confirmation. Read the saved checkpoint and verify the current private head before continuing.
2. Discover current GitHub connector capabilities and verify the exact destination's repository metadata reports private and matches the configured repository ID before any project write. Create it as private only when authorized, then verify that metadata. If creation, access, or privacy verification is blocked, preserve prepared files and report that stage. Never substitute the existing personal website repository. Historical URLs are migration references only, not active reader or feed URLs. Resolve the private repository's default branch, exact head, and actual tree SHA, then read a complete recursive tree. For an empty new repository, establish its first verified snapshot without inventing a remote head.
3. Compare local Git blob SHAs with that tree. Reuse a local file only when its bytes match the current remote SHA; fetch missing or changed files at the same head. Preserve unrelated local edits. Never assume an old checkout is current or run `init` during follow-up.
4. Read the verified current `AGENTS.md`, `config/sources.json`, `config/creator-permissions.json`, and `data/state.json`. The project owns collection policies, permission scope, data semantics, and reader behavior. Do not copy those contracts into another skill reference.
5. Use the bundled helper with the verified project path and exact head. The helper records that head; it does not independently verify the snapshot.

The user explicitly applied the historical migration authorization to this conversation, resolving the earlier upload block. All 62 upload batches and the complete private inventory were verified. Do not restart that upload. A separate automatic approval review rejected the commit deleting `bizhi-project/` and `bizhi/` from the personal website repository; that cleanup alone awaits explicit confirmation. Do not bypass this rejection or claim that old paths were removed. Continue authorized private `feed`, `seek`, `status`, and `launch` work independently. Read [github-publishing.md](references/github-publishing.md) before resuming cleanup.

An old source head supplied for offline inspection is not a verified head of the private repository. Do not restore the older personal-site ledger over the verified private state. Preserve newer local source edits and prepare a small reviewed follow-up difference against the current private head. Keep the frozen migration snapshot and its historical evidence intact. Remove old project paths only after the cleanup confirmation and a fresh limited deletion plan; preserve unrelated personal-site files and history. This routing guard follows the owner's migration decision even if older project documents still name the personal repository.

Use `tools/publication_manifest.py --mode index` when the build output is available to compare local paths and SHAs without dumping bodies. See [github-publishing.md](references/github-publishing.md) for missing-output and snapshot handling.

```bash
python /absolute/skill/path/scripts/run_workflow.py status \
  --repo-root /absolute/project/path --remote-head COMMIT_SHA
python /absolute/skill/path/scripts/run_workflow.py feed \
  --repo-root /absolute/project/path --remote-head COMMIT_SHA --days 10
python /absolute/skill/path/scripts/run_workflow.py seek \
  --repo-root /absolute/project/path --remote-head COMMIT_SHA \
  --item-id PLATFORM_CONTENT_ID
python /absolute/skill/path/scripts/run_workflow.py launch \
  --repo-root /absolute/project/path --remote-head COMMIT_SHA --output dist
```

Keep `--root` before subcommands when using `python -m bizhiproof` directly. Inspect current help before using an unfamiliar option.

## Acquire or supplement

Read [collection.md](references/collection.md) for `feed` or `seek`. Consume the repository plan rather than rebuilding selection logic in chat.

- Use the configured source URLs and current following scope. Creator reuse grants do not narrow discovery subscriptions.
- Apply current `comment_policy` exactly. Inspect only requested discussions; full and uploader-selected policies have different completeness requirements. Preserve default-preview evidence before expanding replies.
- Prepare required AI Reviews after complete originals are available, using the current original fingerprint and review generation policy. Reuse an existing current review when both still match.
- Reuse `browser-adapters/` and `tools/prepare_*.py` after checking the visible DOM and current contracts. Keep temporary observations outside published paths.
- Use the installed Browser skill or documented CUA APIs. Never export sessions or substitute hidden state/private requests. Before unrelated work on a video page, verify it is paused; keep automatic playback disabled. Use official external embeds only.
- Preserve partial failures and actual coverage. Never infer complete collection from a screen, count, title, or summary.

## Persist prepared work privately

Read [github-publishing.md](references/github-publishing.md). `launch` reuses the build's internal validation and returns the prepared path and digest. It does not collect, write to GitHub, or acknowledge delivery. The configured mode is `private_git_only`; no active reader or public-feed URL is configured.

Use the repository manifest's small index/plan/content modes, the same build output directory throughout, and the connector's current schemas. Upload only changed unique blobs; skip a publication commit when the plan has no changes. Delete only explicitly reviewed obsolete project files.

Build on the exact current private tree, use an expected-head lease, and never force. Verify the committed paths, bytes, and state reference closure after persistence. Private Git persistence is separate from Pages deployment or reader delivery: do not enable Pages, visit a historical URL as the current reader, or run `mark-published` for this mode. A future reader deployment needs its own authorized destination and verification. Source checks, UI reading/Clean, builds, private persistence, and delivery receipts remain separate events.

Apply the current project's Reader contract for UI work. Reserve `feed` for chat acquisition. Browser reload only loads published data; double-click Clean affects local Tide and update validity, as specified by the project.

## Recover and report

On a head conflict, read the new snapshot, replay permitted observations through the existing ingester, and rebuild; preserve concurrent work. Follow browser handoff rules for an actual sign-in or verification blocker and continue other authorized sources where possible.

For a maintenance request, change concrete defects or demonstrably redundant work. Keep active legacy compatibility and durable evidence unless their replacement has been verified. Report the verified private repository state, actual completed stages, relevant counts, and remaining coverage gaps. Report a reader URL only when an active deployment has separately been configured and verified. Do not equate prepared or privately committed work with reader delivery.

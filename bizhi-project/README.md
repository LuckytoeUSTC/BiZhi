# BiZhiProof Tool

A reader for Bilibili and Zhihu, updated through explicit chat tasks. The static
frontend uses HTML, CSS, and JavaScript. The offline data engine and build tools
use Python's standard library. There is no background collection service.

## Current work and repository boundaries

Source, configuration, canonical state, grants, workflow records, and recoverable
history live on `main` in public `LuckytoeUSTC/BiZhi`, repository ID `1482265102`.
The owner changed its visibility and expressly authorized continued project
uploads and publication there.
Read [the current handoff](docs/handoff.md) for the latest completed Feed and open
work. Historical counts and migration receipts are in
[repository history](docs/repository-migration.md); they are not current totals.

The independent reader uses the root of `gh-pages` in the same public
repository, at <https://luckytoeustc.github.io/BiZhi/>. Pages is configured for
that branch and root. Canonical material stays on `main`; only the validated
reader belongs on `gh-pages`. The independent reader is live and its
296 served files were verified against the current build. The current handoff
links the exact build, delivery and cleanup evidence.

The old personal-site `bizhi/` reader has been removed: 296 files were deleted
and all eight unrelated personal-site files were preserved exactly. Future Feed
publication must use this independent repository. Read
[deployment state](config/deployment.json) and [the current handoff](docs/handoff.md)
for the verified result and current route.

The reader payload is only the validated reader closure. Canonical state,
permission records, source evidence, workflow checkpoints, source code, and
archives are retained on the public `main` branch under the owner's latest
authorization; they do not belong in the `gh-pages` reader output. Branch
separation does not make those source records private. Keep historical receipts
unchanged when the URL changes. [Authorization and continuation](docs/authorization-and-continuation.md)
explains the standing approval and its boundaries.

## Everyday use

Use the installed [bizhi-follow skill](https://chatgpt.com/skills?skill_id=6b0d834e0f448191a49d22216876c410).
It loads the existing verified project instead of creating another copy.
Chinese requests are supported in conversation.

| Request | Purpose |
| --- | --- |
| `feed` | Check the configured source window, save permitted updates, and deliver when requested. |
| `status` | Inspect saved coverage, missing components, and publication evidence. |
| `seek` | Supplement selected existing items or requested saved gaps without a new discovery pass. |
| `launch` | Build and deliver already prepared data, with no source collection. |
| `continue` / `resume` | Load the frozen workflow and perform its next unfinished action. |

A continuation preserves the saved run ID, source window, completed steps, and
unpublished candidate work. Verify repository identity, visibility, exact head,
and complete tree before reusing local bytes or writing. Never run `init` on an
existing project. Follow [AGENTS.md](AGENTS.md),
[the collection contract](docs/collection-contract.md), and the relevant adapter.

## Reader behavior

The dark three-pane reader shows a platform/author directory, a chronological
Timeline, and the selected original. Controls are English; author names, titles,
and original material keep their source language. The exact UI requirements are
in [the reader contract](docs/reader-contract.md).

`Tide` contains newly discovered IDs from the newest collection. `Stream`
contains the complete archive. Opening an item does not clear it from Tide.
Double-clicking `Clean` hides the entire Tide in the current browser, preserves
Stream and the selected mode, and synchronizes the marker across tabs of the
same reader. It changes no canonical data. The update text stays struck through
until a newer successful discovery collection is loaded, including a successful
collection with no new items. Supplements, builds, AI-only work, and publication
receipts do not release Clean.

Freshness uses actual source observation time. Reloading the page loads the
latest publication; it does not collect sources. There is no website Feed button.
The static page cannot use a source login session from another browser tab.

Originals and permitted images appear in the reading pane. An unavailable body
shows `Unaccessible`; the canonical ledger keeps the actual reason and coverage.
Discussions appear under `Reviews`. GalAster originals have a separately
attributed `AI Review` with Summary, Interpretation, and Critique, bound to the
current original fingerprint. Changed originals invalidate earlier reviews.

Bilibili video uses the official player on demand. Autoplay and danmaku are
requested off, but provider controls must be observed before reporting their
actual state. This workflow does not download video or modify the cross-origin
player. Source-page playback is paused after checks.

## Local commands

Run from the project directory with Python 3.11 or newer. These are alternatives
for the requested operation, not an unconditional sequence:

```bash
python3 -m bizhiproof status --compact --limit 5
python3 -m bizhiproof plan --mode feed --days 10 --compact --limit 5
python3 -m bizhiproof plan --mode seek --item-id PLATFORM_CONTENT_ID --compact --limit 5
python3 -m bizhiproof ingest /absolute/path/to/intake.json
python3 -m bizhiproof build --output dist
```

Build validates canonical state and the public payload and returns the exact
feed SHA-256. Reuse this result for routine publication. Standalone `validate`
commands are available for a concrete diagnostic need.

[Browser adapters](browser-adapters/README.md) read the observed DOM through the
supported browser API. They do not fetch hidden endpoints, inspect cookies, or
read internal application stores. Use the documented collectors and normalizers:

| Helper | Input purpose |
| --- | --- |
| `tools/prepare_intake.py` | Discovery metadata and source-window evidence. |
| `tools/prepare_originals.py` | Already indexed, authorized original bodies and images. |
| `tools/prepare_comments.py` | Permitted discussion observations and preview evidence. |
| `tools/prepare_ai_reviews.py` | Review drafts bound to the current original fingerprint. |

Inspect the preparation report, then ingest its generated batch files. A report
is not an intake batch. Reuse ready content and stable identities. Begin the
saved acquisition action before ingesting its discovery or selected supplements;
record the action only after those mutations finish. This keeps the checkpoint's
state fingerprint aligned with the work it acknowledges. If interrupted, inspect
the existing canonical runs before collecting again.

Comments are best effort under the current per-author policy. Preserve default
previews before expansion and save valid partial results. Stop that discussion
at the first issue; do not retry it, audit counts exhaustively, or clear historical
comment-only gaps automatically. The planner's `discussion_refresh` array is a
candidate list, not a requirement to revisit every recent discussion. Seek is
the route for explicitly requested follow-up work.

## Content and authorization

Metadata, body, images, comments, and video have independent states. A title is
not a saved original, and a player URL is not a video backup. A source window is
complete only when its documented boundary was observed. Edits and supplements
do not create new discovery membership or change source freshness by themselves.

[Creator permissions](config/creator-permissions.json) record the owner's grants.
Resolve them by verified platform and creator ID, preserve the grant reference,
and include the applicable reuse evidence on each protected import. The December
6 clarification includes third-party reposts, quotations, images, and visible
link cards rendered inside a permitted creator's public Bilibili dynamic. It
does not recursively authorize linked course contents or unrelated pages.
Separate recorded scopes govern comments under five creators and GalAster AI
interpretation. These grants do not expand the configured source list or permit
video downloads. See [the data model](docs/data-model.md) for exact import and
merge contracts.

The existing project authorization carries across project tasks and chats,
including similar future project uploads and authorized reader releases. A new
date, larger index, or final receipt sync does not alone require confirmation.
Apply later owner changes to the destination and scope. Stored approval is
evidence; it does not alter plugin settings or override a platform rejection.

## Persistence and delivery

Build once and use that output directory consistently. Freeze the canonical
delta against a freshly verified `main` snapshot. Freeze the reader separately
against the independently verified `gh-pages` snapshot. Both snapshots identify
public `LuckytoeUSTC/BiZhi`; their branch heads and trees are not interchangeable. Preserve unrelated paths and use expected-head
leases for Git writes; do not force push or rewrite history.

Canonical state and public content use immutable item files with small indexes.
An update changes only the affected shards and indexes. Recording publication
changes the canonical index without pretending that another source check ran.
Use the existing canonical manifest and transport helpers:

```bash
python3 tools/publication_manifest.py --mode index --output dist
python3 tools/publication_manifest.py --mode plan --output dist --base-tree /absolute/path/to/canonical-main-tree.json
```

The plan includes exact Git blob SHAs and preserves unreviewed paths. A no-op
needs no upload or commit. Content reads support exact slices with `--path`,
`--expect-sha`, `--offset`, and `--limit`. Use `tools/prepare_transport.py` for a
frozen canonical transport to `main`. Host-specific helpers must match the verified current
deployment configuration; a historical helper command does not select a host.

Verify the actual public URL, feed bytes, every referenced content file, and
reader behavior before recording delivery:

```bash
python3 -m bizhiproof mark-published --feed dist/data/feed.json --url "$VERIFIED_READER_URL"
```

Set the variable to the observed, authorized URL. This command records supplied
verification; it does not deploy or check the network itself. A canonical commit,
prepared build, or successful host build alone is not live-reader proof. Persist
the returned receipt on the canonical `main` branch. Identical feed bytes at a new
verified URL require separate delivery evidence and preserve the earlier receipt.

Build rejects a complete, available GalAster original with a missing or stale
required AI Review. Incomplete originals do not block other ready material.
Do not mark a restricted or clipped source complete to pass a gate.

## Maintenance and further documentation

Completion runs bounded storage maintenance once. It preserves every current
Stream item and canonical history, protects active work, and normally gives
unreferenced canonical shards 30 days before verified archival removal. Exact
archived duplicates and obsolete public projections have separate rules. Changed
journals, archives, and proofs join the next normal canonical sync; do not reopen a
completed Feed or make repeated commits to clear a saved maintenance hint.

- [Storage maintenance](docs/storage-maintenance.md): exact retention and deletion proofs.
- [Authorization and continuation](docs/authorization-and-continuation.md): standing scope and interruption recovery.
- [Maintenance history](docs/maintenance.md): recovery guide and dated incidents.
- [Repository history](docs/repository-migration.md): routing provenance and immutable migration evidence.
- [December 5 hardening report](docs/hardening-20261205.md): historical measurements and validation.

Archives and Git history can continue growing. Removing redundant active-tree
files does not erase older Git objects. No independent schedule is created.

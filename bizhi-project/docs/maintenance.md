# Maintenance record

## Current handoff

The December 3 feed recovered the interrupted 162-item candidate from the older
41-item remote baseline and discovered 11 further IDs. This handoff describes
the current candidate; use the ledger's publication receipts to establish the
last verified delivered digest. A source commit alone is not a delivery receipt.
Derive current counts and gaps from the actual ledger before continuing.

### Current action: private copy verified; old cleanup awaits exact approval

The owner created `LuckytoeUSTC/BiZhi` (repository ID `1482265102`) and explicitly
applied the historical move-all-project-files authorization to this conversation.
The prior private-upload review block is resolved. All 62 upload batches completed,
and the complete private snapshot was committed and verified at
`13ed38d934e9712eb7dd851ee0b91c7b1b1bcc87`, actual tree
`426dbe4d61e5d00b076f5e560395745a0a062cef`. The verified initial copy has 456
files totaling 20,293,227 bytes, preserving 173 items, 11 Tide items, 111
acquisition runs, creator grants, and seven historical publication receipts.
Both current canonical and generated-reader item-reference closures were verified.
This establishes private persistence, not reader deployment or a new receipt.

Old-repository cleanup remains pending. Its `main` branch is unchanged at
`ecce017f23669e9a984313dfbe5ac12d5c00ef2e`, actual tree
`f5d06a2f5b75c5a208b7584fe8ea3fa2a82fed4a`. The prepared cleanup tree
`107f6619c94fa240bb05fc24be941dc8eb22d558` was verified to remove exactly 52
project files under `bizhi-project/` and `bizhi/` while preserving the eight
unrelated personal website files by exact mode and blob SHA. Automatic approval
review rejected creation of the cleanup commit because it required explicit
wording authorizing deletion of those two directories. No cleanup commit or
old-branch update occurred. The owner has been asked to approve that exact scope.
Do not execute the rejected deletion until that current approval is available;
do not bypass it through another transport or deletion shape. After approval,
recheck the old head and use an expected-head lease. Preserve unrelated files and
existing Git history; no force push or history rewrite is part of this move.

For incident history: batch 055 initially failed automatic approval review, then
passed reassessment after independent retrieval of the original user-authored
migration instruction. Batch 058 was subsequently rejected because review did
not accept retrieved historical authorization and tool-confirmed private visibility
as authorization in the trusted current transcript. The owner's later direct
instruction applying the historical authorization to this conversation resolved
that upload boundary. Do not treat these historical upload rejections as a current
block on the already-authorized private copy or ordinary permitted private updates.
The separate directory-deletion review boundary above remains active.

The frozen initial payload and its receipts remain recovery evidence. Its
456-file inventory SHA-256 is
`3e891eb75d91107c826c52a6af643d83cc5faa5922b16021585501413ed42d61`, matching the
verified initial tree. Preserve those bytes unchanged. Later source-workdir edits
to `AGENTS.md`, `README.md`, `docs/maintenance.md`, `docs/repository-migration.md`,
`docs/data-model.md`, and `config/creator-permissions.json` belong in a fresh small
manifest, together with reviewed skill updates. Do not restore older frozen
payload copies over these newer edits. A later metadata-only commit does not
alter the initial migration evidence or source acquisition timestamps.

The read-only routing investigation is recorded in `docs/repository-migration.md`:
the first implementation reused the existing Pages host and persisted that
routing in project instructions. No inspected evidence demonstrates an attempted
or failed creation of a separate repository. Active project routing now uses only
the verified private `LuckytoeUSTC/BiZhi` destination.

Private source/data synchronization is not public Pages deployment. No active
reader or public-feed URL is configured. Do not enable Pages, claim a new reader
URL, or call `mark-published` for this migration. The earlier public-write block
below remains applicable to public writes.

### Prior public publication attempt

The December 3 incremental candidate has NOT been publicly published. Automatic approval
review rejected the combined source/state upload, then also rejected the next
public-reader-only batch because it contains full third-party comment histories,
user identifiers, permission/provenance records, and AI Review content without
the required explicit approval of that public disclosure. Stop public writes
until the owner resolves that scope or a materially safer authorized alternative
is established. One detached public tree and some blobs were created, but no
commit or branch update was made. Do not call `mark-published` for this candidate.
The private recovery package contains the current code, logical state closure,
and validated reader build. That rejected attempt left the historical personal
repository at its older 41-item baseline. The verified private repository now
preserves all 173 items; never restore the older personal-site state over it.

- Configured destination: `LuckytoeUSTC/BiZhi`, private, ID `1482265102`.
  Identity/private visibility and the complete initial copy are verified at
  `13ed38d934e9712eb7dd851ee0b91c7b1b1bcc87`. Read the latest private head before
  each subsequent operation; later metadata commits may advance it.
- Historical repository: `LuckytoeUSTC/luckytoeustc.github.io`, branch `main`.
  Its last verified unchanged head was `ecce017f23669e9a984313dfbe5ac12d5c00ef2e`.
  Obtain a fresh head and complete recursive tree before the later limited
  project cleanup; the 41-item baseline is not the current canonical candidate.
- Stream has 173 items. Discovery collection `collection-20261203T085711Z` has
  11 new Bilibili IDs: five posts and six videos. The four configured source
  windows were checked; Zhihu contributed no new IDs in this run. The previous
  121-ID discovery remains in history and is not this collection's Tide.
- All 11 new originals were inspected. Existing third-party repost limitations
  remain three partial bodies; one video has no creator-body grant. Eighteen
  GalAster AI Reviews remain bound to their unchanged originals.
- All 35 requested PiKaChu discussions and all 46 full-policy discussion targets
  have fresh source observations. UID 2061331764's discussion refresh includes
  partial supplement groups. The owner subsequently instructed that comments
  need not be exhaustive: stop at a problem and prioritize quick updates.
  Preserve acquired groups and honest gaps; the remaining comment traversal is
  no longer a required or automatically resumed backlog.
- The collaborative video `BV1uM1QzZEPU` has reverified primary uploader UID
  `441167301`. UID `2061331764` is a performer. An explicit metadata supplement
  corrected the earlier feed-actor overwrite and restored `not_requested`
  discussion scope. It is not one of the 46 UID 2061331764 discussion targets.
- Nineteen reliable interrupted discussion supplements were recovered from saved
  DOM observations on the next continuation. Their source timestamps, default
  previews, and prior valid replies were retained; ambiguous identities and
  unfinished traversal remain explicit partial gaps. Revisit the actual pending
  plan rather than treating an evidence filename as a completed source check.
- The current project passed 129 Python tests and 24 reader JavaScript tests,
  including item storage, lazy content loading, selection races, and existing
  Clean/Reviews behavior. The comment adapter's nine affected contract tests
  passed, including both observed decorative-link icon shapes. Build,
  expected-head publication, deployed-byte/UI verification, and receipt
  persistence remain separately verifiable stages.
- Canonical state and public data now use a small index plus immutable item
  files. The whole-state upload was not acknowledged and did not advance the
  remote branch. The format migration preserves the 173 logical items and their
  existing history; future updates publish changed records, and receipts change
  only the state index. Current reference closures exclude unreferenced old
  item files from new uploads without deleting history automatically.
- The owner requires the cloud browser only. Follow the current `AGENTS.md`
  browser selection rule; the owner's computer and local browser extension are
  not available as collection or recovery routes.

Keep private checkpoints, raw browser observations, transport results, and local
paths outside both synchronized project prefixes. A manifest or checkpoint can identify
the exact files to resume, but hashes alone are not a backup: candidate bytes
must also exist in a recoverable copy or an explicitly identified repository
commit before a temporary workspace can be discarded.

## Recovery guide

Choose a recovery branch from observed evidence. Preserve successful independent
work, record unresolved coverage, and resume at the failed stage. A recovery
branch must not expand source scope, reinterpret an access denial, or turn an
unverified stage into a completed one. The detailed contracts remain in
`AGENTS.md`, `docs/data-model.md`, and `browser-adapters/README.md`.
Report browser failures with their actual environment and stage. A diagnostic
from a different surface does not establish failure of the authorized cloud
browser or of the source service.

For comments, the later December 3 owner instruction overrides retry and deeper
traversal suggestions in historical incident records: stop that discussion at
the first problem and proceed to publication. Visible pagination that works
normally can be used directly; exhaustive reading and count audits are optional
and must not delay an update.

| Symptom and evidence | Recovery | Verification or prevention |
| --- | --- | --- |
| A new chat finds 41 remote items but 162 local items after an interrupted run. | Compare the current remote head/tree and local file hashes. Preserve local candidate bytes, identify their base and intake, and reconcile them before restoring anything. A changed remote head needs a fresh comparison. | Save a resumable checkpoint after a meaningful intake group and before publication. Verify its recorded files against their actual bytes on resume. A local path or an old head string is not proof of current remote state. |
| A file named `status.json` or `writer-status.json` reports 41 or 126 items while the actual ledger has 162. | Read the ledger and current build. Use an old summary only when its state digest still matches; otherwise regenerate a summary without altering business state. | Checkpoints bind summaries to exact file hashes. Filenames and modification times alone never select the authoritative version. |
| New Clean markup loads an older script that still accesses the removed reload control. | Rebuild the matching HTML and assets using the existing content-hash URL scheme, then inspect the deployed versions together. | `tests/test_build_assets.py` covers versioned asset output. Verify the served HTML references the prepared asset versions; a successful page request alone does not establish a working reader. |
| An adapter result is empty, is a function instead of an observation, or disagrees with the visible page. | Inspect the current DOM, loading/expansion state, source URL and creator identity. Invoke the stored function expression as documented. Adapt selectors only to the observed page; keep any incomplete body partial. | Use the existing adapter/normalizer contracts and focused regression fixtures for the actual changed DOM shape. An empty capture is not proof of absent content or an empty source window. |
| A following-feed actor disagrees with an already identified uploader. | Inspect the direct item page and its explicit main-uploader role. Ordinary ingestion rejects the UID conflict. Use an owner-only `author_correction` supplement only when direct evidence establishes that the saved owner was wrong. | `tests/test_author_identity.py` verifies rejection, same-UID refresh, explicit correction prerequisites, retired owner-dependent content, policy recomputation, and safe replay. Never transfer another creator's permissions along with a changed UID. |
| A comment gains repeated tiny images when inline search links appear. | Inspect the image's rendered parent. Exclude decorative images inside `a[data-type="search"]` from inline attachments; preserve actual pictures and link text. Keep raw evidence before correcting a derived capture. | The adapter regression fixture checks genuine attached and inline images alongside a late no-alt search icon, including unchanged preview media identity. Do not filter arbitrary images by size or a guessed URL. |
| A reply click is acknowledged but its expander remains, its page is empty, or the expected replies never appear. | Inspect the new UI state before one permitted transient retry. Record actual loaded replies and each traversed page; preserve the remaining control or count discrepancy when unresolved. | A click acknowledgement is not source evidence. Keep initial previews separate and leave participation/completeness partial when replies remain unknown. |
| A root-list end marker appears while displayed comment totals, hidden reply branches, default previews, or uploader-participation checks remain unresolved. | Preserve already acquired comments and explicit initial-preview evidence. Continue only the requested discussion work; record the unresolved traversal or source discrepancy as partial. | Require the appropriate independent traversal flags and source-count evidence. Selection does not establish completeness, and a partial retry must not erase valid prior content. |
| A readable original changed and its required AI Review no longer matches. | Read that original revision and regenerate only the stale review through the existing fingerprint-bound helper. Leave unrelated current reviews reusable. | The build gate identifies missing/stale required reviews. Review work remains separate from source checks, discovery membership, and freshness. |
| A permitted operation times out or returns an uncertain result. | First inspect the visible page or the acknowledged remote object/ref. Retry only a confirmed transient operation under the existing bounded retry policy; reuse confirmed blobs and stable intake identities. | Recheck observed state before repeating a mutation. A retry must preserve planned bytes and cannot silently repeat a whole discovery or publication. |
| An earlier Zhihu attempt displayed BlockSite in the local browser extension, while later cloud checks succeeded. | Scope the earlier diagnostic to that local environment. Continue only in the owner-authorized cloud browser selected directly as `cdp`; never inspect the local browser to test or recover source access. | Bilibili and Zhihu were both observed accessible and signed in in the cloud on December 3. Availability is not source-window coverage, and a local extension result is not a cloud-source failure. |
| The authorized cloud browser explicitly refuses a host/operation, or the site requires login or a verification challenge there. | Record that cloud blocker and stop the blocked route. An authority refusal must not be routed through another surface. Use the documented cloud handoff for a required sign-in/challenge, and continue independent authorized offline work or accessible sources. | Preserve `blocked`/`failed` outcomes and distinguish them from successful zero-new checks. An attempt timestamp cannot establish successful freshness, an empty source, or complete coverage. The local browser is never a fallback. |
| Fault injection kills a writer while it holds the state lock. The old exclusive-file lock survived process exit. | Current writers use an OS-held advisory lock, which is released on process exit. Leave the persistent root `.bizhi-state.lock` file in place. If legacy `data/.state.lock` exists, stop old-version writers and verify its owner has exited before manually removing only that legacy file. | `tests/test_storage_recovery.py` kills a real holder and verifies reacquisition, live-writer exclusion, exception cleanup, and preservation of old bytes after failed writes. Do not infer ownership from file age or delete a live lock. |
| A build exists, a commit is acknowledged, or an upload disconnects, but the deployed result or receipt is unknown. | Inspect the exact known objects and current branch before retrying. Continue from the unresolved upload, commit, deployment, verification, or receipt stage rather than restarting acquisition. | Match deployed feed bytes and relevant asset/UI behavior to the prepared output before `mark-published`. Persist its receipt against a fresh head; source checks, publication, and delivery remain distinct. |
| Reading a large publication blob produces invalid JSON with its middle missing, even with a large token budget. | Use hash-checked content slices, verify every offset and returned byte count, and concatenate each planned item file before its blob upload. Resume confirmed small blobs by SHA. Do not trim collected evidence to reduce transport size. | A 1 MiB content request exceeded the observed command-output limit. Content mode now defaults to 256 KiB, leaving room for JSON escaping. Its regression reconstructs a larger escape-heavy file through the default CLI and checks exact bytes. Upload acknowledgement, branch advancement, deployment, and receipt remain separate gates. |
| Incremental collection still rewrites a 24 MB canonical file, and that upload has no acknowledgement. | Preserve the full candidate, inspect the expected remote blob and branch, then migrate to the tested item-file format. Publish only current referenced files that differ from the verified tree. Do not retry the monolithic upload. | State and public bundles use immutable content-addressed item files with small indexes. Exact roundtrip, one-item change, receipt-only behavior, write failures, hash/path safety, and lazy reader selection are covered by focused regressions. The initial migration writes existing item files once. |
| The largest individual canonical item still exceeds 1 MiB, while the 307 KB public index uploads successfully. | Preserve its full logical payload and use the canonical writer's lossless gzip/base64 envelope for items larger than 256 KiB. Reuse acknowledged smaller blobs; verify the new stored SHA before continuing the same plan. | The actual candidate's largest encoded item is below 279 KB. Stored and decompressed hashes are both checked, old raw shards remain readable, and public reader payloads are unchanged. Compression does not discard comments, observations, or attempt history. |
| Individual connector requests introduce excessive latency even for small files. | Use bounded serialized Git tree batches with inline planned file content, chaining each returned tree as the next base. Verify the complete resulting tree against expected paths and blob SHAs before advancing the branch. | Preserve acknowledged objects and per-batch tree checkpoints. Immutable object creation is separate from the final branch update; batch transport must not expand the publication allowlist or bypass a rejection. |

### Private checkpoints

`tools/checkpoint.py` captures a digest-bound inventory using the publication
manifest's existing allowlist. Keep its JSON file outside the project root:

```sh
python3 tools/checkpoint.py --root /absolute/project \
  --base-tree /absolute/private/remote-tree.json --remote-head VERIFIED_COMMIT_SHA \
  --output dist --mode capture --file /absolute/private/checkpoint.json
```

Before resuming, obtain the current remote head and its complete tree, then run
the same command with `--mode verify` and those freshly observed base arguments.
Verification rejects a changed base, changed/missing/added files, or inconsistent
recorded summaries. Review the difference and reconcile it before creating a new
checkpoint; do not replace evidence merely to make verification pass.

The helper records actual ledger/build summaries and labels any existing receipt
as historical evidence. It does not verify the remote service, validate a build,
perform a publication, prove delivery, or copy file contents. No build output is
required for a source-only checkpoint; an incomplete existing output is rejected.
Keep a recoverable copy or repository commit of candidate bytes separately.

### Recording the next incident

Record the date and stage, observed symptom and reproducible evidence, confirmed
cause (or explicitly unknown cause), smallest safe recovery, and the check that
shows recovery succeeded. Reference the affected code or existing test when
available. Keep credentials, browser/session data, raw captures and private
operation metadata out of this public record.

Promote a repeatable failure into a narrow guard or regression test when the
program can detect it: identity mismatch, changed bytes during upload, stale
review fingerprints, concurrent writers, and failed writes are suitable cases.
Keep source-layout inspection and unresolved access conditions explicit when
they still need an operator. Add a fallback only when it has a recognizable
trigger, preserves the same content/permission contract, and has a verifiable
success condition. Remove a superseded fallback after its replacement has been
verified; do not accumulate parallel implementations without a current consumer.

## 2026-11-30: initial reader release

- Published the reader at <https://luckytoeustc.github.io/bizhi/> using the
  existing root Pages deployment. All pre-existing homepage files were preserved.
- Persisted 41 records: 20 Bilibili entries and 21 Zhihu entries. Six older sample
  records were migrated with their historical delivery labels, without treating
  earlier summaries as original bodies.
- Bilibili discovery covers 20 loaded entries, not the whole ten-day window.
  The three configured Zhihu lists reached the requested ten-day boundary.
- Sixteen Bilibili entries have official player links. Full bodies, original
  images, and Bilibili discussion threads remain missing; the initial release is
  a metadata index with playable video embeds. Zhihu comments are not requested.
- Eighteen automated state/normalization tests passed. Browser checks covered
  filters, dynamic/repost classification, search, detail metadata, and playback.
  On the deployed reader, playback advanced from 0.39 to 12.45 seconds with
  readyState 4, then was paused. No media file was downloaded for this test.
- The live feed matched SHA-256
  `cffae107be42089c8d9de28e78c2f01937e80845218fb415e33e28da188892be`.
- Installed the reusable `bizhi-follow` skill with follow-up, status, supplement,
  and publication modules. The canonical state is the repository ledger.

## Test-artifact cleanup

After migration and repository persistence, removed 50 local test or staging
files totaling 385,369,725 bytes. This includes the old download/transcode test
directories, delivery bundle, raw captures, normalization batches, and obsolete
bundle generator. A final scan of the task's scratch and shared directories found
no remaining video, audio-stream, or ZIP test files.

The four previously provided test artifacts were moved to the file service's
recoverable trash:

- `creator_updates_20261130.html`
- `creator_updates_20261130.zip`
- `BV1Tg1SzUEvK.mp4`
- `BV1Dy1SzsE4w.mp4`

Do not regenerate those packages. The current workflow uses original-source
player embeds and repository-backed records; it has no video-download branch.

## 2026-11-30: minimal dark reader

Replaced the reader with a dark directory, timeline, and content layout. Removed
the previous search, help dialog, branding, slogans, filters, badges, provenance
toolbar, open-source navigation, and local read-state implementation. Interface
controls are English and source names/content retain their original language.
At that release, the common left footer contained the Tide/Stream switch, Beijing
collection time, and the former reload control. Missing or partial bodies
displayed only Unaccessible.

Added persistent collection membership independently of item versions or reading
state. The current archive is 41 items; the current collection contains 35 new
items (17 Bilibili and 18 Zhihu), excluding the six earlier samples. No state
migration was needed. Supplement runs, builds, and publication receipts do not
advance Tide. Empty and failed new collection attempts remain distinguishable
in the underlying records.

The installed workflow now exposes feed, status, seek, and launch. Its old helper
mode names were removed, and its four modes passed isolated checks without
changing the canonical state or configuration.

Twenty-five state/normalization tests passed. Browser checks verified platform
and author selection, Tide/Stream counts, absence of source navigation, complete
self-authored fixture rendering, and suppression of partial fixture bodies and
discussions. Both temporary fixtures and their backup file were removed before
building the release; no test content is included in the publication.

The deployed reader and feed were verified after Pages completed successfully.
The raw public feed matched SHA-256
`c214598b0be03fb183fdcf118c27cc7b8cf5c4871e59e5c722277a8558577c38`.
The live mode switch showed 17 Bilibili records in Tide and 20 in Stream,
with 35 and 41 records respectively across both platforms.

Actual embedded playback advanced from 0.25 to 12.50 seconds with readyState 4,
then was paused. The provider rendered its danmaku checkbox checked despite
`danmaku=0`. A separate test with the documented `danmaku=false` also rendered
the checkbox checked. Preserve the supported off-request parameter, but do not
report the actual danmaku default as off until verified. Do not inject into the
cross-origin provider or treat a browser preference change as an application fix.
No media file was downloaded during verification.

## 2026-12-01: authorized original supplements

Recorded the owner's November 30 permission report for 13 creators in
`config/creator-permissions.json`. All identities are resolved to observed
canonical profiles: 11 Bilibili UIDs and the two configured Zhihu accounts. The
six previously unindexed Bilibili creators were checked against their official
profiles and the current signed-in following list. This registry does not freeze
the following list or expand the Zhihu subscription scope.

Revisited the existing 41 records without starting a new discovery collection.
All 21 Zhihu originals (19 answers and two articles) now retain their full source
bodies, question titles where applicable, reference links, and 26 original body
images. The four Bilibili dynamic/repost bodies are complete, including a
same-author quoted original and two images opened through the source's large
image viewer. Thirteen video descriptions are complete; three videos explicitly
have no description. All 16 videos retain official external-player links.

The resulting archive has 38 ready bodies, three not-applicable bodies, and 28
image records. No body or image component remains missing or partial among these
41 items. A not-applicable description no longer produces a misleading empty
Unaccessible region. The footer now shows the latest observed source-check time,
including supplements, without counting publication itself as source collection.
Tide retains 35 IDs; Stream retains 41 IDs.

Two uploader-owned chapter comments are complete at the recorded observation
time: each source page displayed one comment, one loaded root thread, and no
reply expansion controls. They use explicitly derived content-evidence IDs, not
fabricated platform comment IDs. Eighteen other Bilibili discussion components
remain missing or partial. Two additional uploader statements with unexpanded
replies remain in `data/pending-comment-evidence.json`; they are not displayed as
complete discussions. The same file preserves the provenance of the two imported
comments. Other commenters and third-party repost originals are not automatically
covered by the creator grants.

The installed skill and repository workflow now reuse permission-aware original
collectors and `tools/prepare_originals.py`. Supplements match existing item IDs,
observed author profiles, and exact resolved creator grants before normalization.
They cannot add newly discovered IDs or alter Tide. No videos, media streams, or
download packages were created for this operation.

## 2026-12-01: timeline types and footer

Added the requested Post, Video, Answer, and Article labels only before titles
in Timeline. Text/image posts and reposts share Post; the directory and reading
pane remain free of type labels. Labels use a small monospace face and a thin
rectangular outline. The former reload control received a subtle outlined button
treatment, and the shared footer prefixed its Beijing source-check time with
Last update:.

The existing 41-item archive and 35-item Tide collection are preserved. The
27-test suite and canonical/public-feed validation passed. Browser preview
checks verified all four labels, footer and button styling, retained archive
counts, full article rendering, source image loading without duplicates, and
the complete uploader chapter comment on a video with no description.

A follow-up check revisited the four dynamic discussions and two previously
pending uploader-root video discussions. Six supplements retain 16 complete
uploader statements and explicitly identified short parent-context excerpts.
All six discussions remain partial: traversal or third-party original content
is incomplete. No new item or source-window completion is claimed. The newer
creator-comment evidence reconciles earlier captures instead of inventing
platform IDs. The two already complete chapter comments remain complete.

## 2026-12-02: author-scoped Reviews and AI Review

Recorded the supplemental all-comment grants for exactly five verified Bilibili
creators. Three creators use full discussions; PiKaChu345 and UID 2061331764 use
substantive uploader-participating floors with every original default preview
reply preserved in each retained floor. Other creators' discussions are not
requested and are excluded from both collection and the public projection.

Revisited the 19 requested discussion pages in the existing 41-item archive.
The 13 full-mode video pages retain 20 comments, including names, source-displayed
minute precision, and reply relationships. Twelve pages are complete. On
BV1qd1XzyEv9, both hot and newest order reached the terminal marker with four
comments while the header reported five; this source discrepancy remains partial.

The four selected-mode dynamic pages were fully traversed: 15/15, 51/51, 42/42,
and 49/49 observed comments matched their respective displayed totals. The two
selected-mode videos reached 106 and 140 root comments; all 24 and 48 initial
reply expanders were opened, respectively. Their observed totals were 232/267
and 437/576. Deeper reply pages were intentionally not exhausted, and hidden
uploader participation remains unverified. Both videos remain partial. Semantic
selection across these six pages publishes 18 floors and 49 comments, retaining
default previews while excluding unrelated floors and empty expanded banter.
The dynamic whose uploader participation was entirely casual publishes no empty
Reviews section. The complete public projection now contains 69 comments.

The verified UID 1625306005 profile has no entry in the current discovery window;
its latest visible dynamic, video, and article predate that window. No historical
backfill or new discovery collection was started. Tide still has 35 IDs and
Stream still has 41. Every inspected source video was paused, with automatic
playback disabled in the inspection browser and checked again after navigation.

All 16 archived GalAster originals now have specific Summary, Interpretation, and
Critique fields under AI Review, with 20 supporting reference links. Reviews are
bound to the exact title/question/body/image/reference fingerprint. Unchanged
reviews are reused; a changed original invalidates its review. A readable,
complete original with a missing or stale required review now blocks build with
explicit item IDs and repair instructions. AI-only work does not advance source
check times, discovery coverage, or Tide.

Reviews and AI Review use centered fine-rule dividers after the original content.
Names, displayed times, all retained nesting levels, explicit reply targets, and
comment attachments are supported. Valid partially collected comments remain
visible. The footer dot is 19px within the unchanged 19.6px line box, and only the
footer's update date omits the year. Authors with zero records in the active
Tide/Stream mode are hidden; historical authors reappear in Stream. A mode switch
that hides the selected author returns to the platform view.

The repeatable workflow separates original-body, discussion, and AI-review
supplements. Body collection never inspects unrequested discussions. A separate
feed-only discussion_refresh queue revisits recent requested discussions even
when previously complete, because new replies need not change the original.
DOM-derived comment identities reconcile nickname/date changes and later real
platform IDs; complete snapshots archive removed records, while partial captures
preserve valid prior observations and selected default previews. Observed comment
image URLs are retained without guessing original variants. Omitted media is
explicit evidence that prevents false completeness. Omitted sources no longer
produce invented empty collection runs. Publication receipts compare the entire
public projection, including current comment selection and AI Review.

Canonical and public-feed validation passed. All 46 Python tests and 11 reader
tests passed. The source, schemas, data, documentation, and generated reader are
ASCII-only. Source and generated output are published together using an
expected-head lease; the receipt is recorded only after live verification.

## 2026-12-02: persistent browser-local Clean

Replaced the webpage's former reload control with `Clean` in the same footer
position and removed its dedicated data-reload action. Initial published-data
loading remains. Source collection still uses the existing chat `feed` module.

Double-click Clean hides every Tide entry in the current browser, independent of
the selected platform or author. It keeps Stream and the current Tide/Stream mode
unchanged. No canonical record, public item, or discovery membership is deleted
or modified. A `localStorage` marker retains the cleaned state across reloads and
reopening, and propagates it among tabs of the same reader. Empty Tide views are
valid; authors with zero entries in the active mode remain hidden.

The complete Last update text, relative age, and numeric timestamp stay struck
through while Clean is active. The normal age calculation continues without
changing the underlying source timestamp. A later chat feed releases this state
only after loaded publication data contains a valid discovery newer than Clean's
recorded batch. At least one real source run must be complete or partial; AI-only
activity and an all-failed/blocked attempt do not qualify. This does not require
or imply complete coverage of every source. A successful zero-new discovery
releases the strikeout while Tide remains empty. Supplements, AI-only work,
code-only publications, and publication receipts do not release Clean.

The comparison uses the batch recorded by Clean, so a newer batch can qualify
after retry while the cleaned batch's own retries cannot. Once released by a
valid later discovery, a subsequent failed attempt does not restore the strikeout.
The selected Tide/Stream mode is retained when published data loads. Reopening or
reloading the page loads the latest publication; no extra fetch control remains.

The reader contract and data-model documentation distinguish this local display
state from durable collection evidence. Historical mentions above identify the
former reload control so they cannot be mistaken for the current interaction.

## 2026-12-02: content-versioned reader assets

Live verification found new Clean markup loading cached JavaScript from the
previous release. That script still attached a listener to the removed reload
control, causing an initialization error. The build now adds content-hash query
versions to the generated JavaScript and CSS URLs. Changed assets receive new
URLs while unchanged assets retain stable versions, preventing cached assets
from an earlier release from being paired with the new HTML.

## 2026-12-02: workflow and publication audit

The audit found that the installed collection guidance still described the older
creator-reply workflow, while the project already supported full and selected
discussions plus required AI Reviews. Detailed reader and collection contracts
belong to the project; skill guidance should route to those current contracts
instead of maintaining another copy. Only one personal skill identity was found,
with matching cloud and executor instructions. No unrelated skill or functional
CLI wrapper was identified for deletion. At this audit snapshot, all 13 original
creator identities were resolved; operational instructions now read the registry
status rather than repeating a fixed pending/resolved count.

Publication previously required manual per-run tree comparison and blob
deduplication around a full-inline manifest. The existing manifest now owns index,
plan, and hash-checked content modes while retaining its default full output and
prepare API. A complete recursive base tree produces a small delta plan, distinct
new blobs, and an explicit no-op result. Obsolete paths are candidates only;
deletions require named owned blobs and preserve unrelated repository paths.
Content can be read in exact ASCII byte slices with a whole-file SHA check on
every read, allowing interrupted transport to resume without changing bytes.

Build and manifest share the same output-directory contract and source inventory.
The common --output argument now reaches the same assets throughout preparation;
source paths, root files, and symlink paths cannot become build destinations.
Verified local files can be reused against one remote head's blob SHAs instead of
fetching unchanged large files again. Routine launch reuses build's existing
validation and exact feed digest; standalone validation remains a diagnostic.

Feed and seek now produce different work plans. Seek has no discovery sources
or general discussion-refresh queue; explicit IDs remain targets even when ready.
Individual source observation times survive grouped original/comment intake,
and failed/blocked source outcomes remain distinguishable from partial checks.
Publication acknowledgement checks the full public payload and records its own
timestamps without advancing source time, state.updated_at, or Tide. Existing
receipt-only timestamp history is retained rather than retrospectively rewritten.

Discussion snapshots now distinguish an explicitly unexpanded initial preview
from expanded or unknown states. Existing stable identity and merge rules retain
the initial evidence across later captures. Reader sanitization preserves table
captions and recognizes the canonical formula marker without copying unsafe
attributes. Bilibili adapters use matching HTTPS host and full-path identities.
Removed unused video-description HTML output, an obsolete disabled-button style,
and an unused review-helper import. Retained compatibility required by five old
runs, six legacy items, and four legacy comment aliases in this snapshot.

The complete Python suite passed 73 tests and the JavaScript suite passed 23,
including adapter-to-ingest preview preservation. An independent skill execution
also produced both explicit-item and saved-gap seek plans without acquisition.
Sixteen focused manifest regressions passed, covering compatible full output,
known Git hashes, custom outputs, deduplication and reuse, no-op plans, explicit
deletions, malformed base trees, symlinks, hash-checked chunk reconstruction,
receipt-only plans, and actual CLI argument routing. Publication and live
verification are separate stages; this audit record does not assert deployment.

## 2026-12-03: interruption recovery

The handoff audit found an interrupted 162-item candidate and its build while the
remote ledger and last publication receipt still described 41 items. Older status
exports in the same operation described 41 and 126 items. Reading the actual
ledger and comparing its digest recovered the correct candidate; no loss of the
candidate data was observed. The new private checkpoint helper records the
allowlisted file inventory, exact hashes, remote base, and derived summaries,
and rejects stale or incomplete resume evidence. It is a diagnostic checkpoint,
not a byte backup or a delivery receipt. `tests/test_checkpoint.py` covers changed,
missing and newly added files, base conflicts, malformed evidence, source-only
capture, incomplete output, and conservative receipt reporting.

Crash behavior was separately reproduced with a real subprocess: the former
exclusive-file mutation lock survived a killed holder. Current POSIX writers use
an advisory lock whose ownership ends when the descriptor closes or its process
exits. The persistent lock file must never be deleted to recover a current writer.
A legacy lock blocks entry until its old owner is confirmed gone; no automatic
PID/timeout-based deletion is used. All concurrent writers must use the current
CLI. Unsupported native platforms reject mutation explicitly; read-only module
use remains available.

Focused fault-injection checks cover killed-holder recovery, live contention,
exception/reentry behavior, legacy-lock handling, and serialization/fsync/replace
failures retaining the prior state bytes and cleaning temporary files. These
checks describe reproduced failure behavior, not a claim that production data
loss occurred. The current handoff above tracks this run's eventual delivery
stage separately.

## 2026-12-03: cloud-only browser correction

The owner explicitly prohibited using their computer or local browser for this
project. Source collection and reader verification must select the cloud browser
ID `cdp` directly through the documented CUA APIs. Local extension tabs must not
be listed, inspected, claimed, navigated, or used as a fallback.

An earlier Zhihu failure displayed BlockSite in the local extension environment.
Subsequent inspection in the cloud browser confirmed that both Bilibili and Zhihu
were accessible and already signed in. The local result therefore must not be
reported as a cloud failure or a general Zhihu outage. These successful page
checks establish access at that time, not completed discovery or discussion
coverage. Future incident records must identify the actual browser environment,
source, stage, and observed blocker before choosing a recovery path.

The durable selection rule is in `AGENTS.md` and the adapter README. If a future
cloud run encounters a genuine login or verification blocker, use its documented
cloud handoff and preserve the observed failure; do not involve the owner's local
browser, export its session, or add a background login workaround.

## 2026-12-03: decorative media and reply-action verification

During live Bilibili comment acquisition, repeated no-alt images appeared inside
rendered search anchors marked `data-type="search"`. They were small interface
icons, not commenter attachments. The old inline-image filter accepted them.
Late insertion also changed the media portion of an otherwise identical reply,
which could prevent an initial-preview identity from matching its expanded copy.

`browser-adapters/bilibili-comments.js` now excludes only images under those
observed search anchors from its inline-attachment candidates. Genuine attached
and inline pictures and the source link text remain intact. A focused fixture in
`tests/test_adapter_contracts.js` compares initial and expanded captures with a
late search icon and verifies stable media identity and retained genuine images.
The initial eight tests in that affected contract file passed. Derived observations from
this run were corrected using the confirmed icon evidence; raw captures were
preserved, and initial default-preview membership was checked again.

The same run showed that a successful click call did not always open its reply
branch. Several controls stayed unchanged until a state-checked retry; a branch
advertising three replies still remained unresolved after that retry. Other
paginated branches ended with fewer rendered replies than their advertised
counts. These are observed acquisition gaps, not proof that the omitted replies
are absent or contain no uploader participation. Preserve the useful comments,
the initial previews, and the precise remaining control/count evidence.

One video displayed a header count of zero while 69 distinct comments were read
across its roots and reply pages. Its raw zero was retained as a diagnostic; the
derived total was marked unknown with an explicit contradiction note, and the
discussion remained partial. The normalizer can carry prior valid context
forward on partial captures, but it cannot infer an unseen branch or turn an
acknowledged click into a verified traversal. Completeness flags must describe
the observed source work independently of semantic selection.

A second observed decorative shape appears before video-link text: a no-alt
image in `a[data-type="link"]`, with both dimensions supplied by explicit
`--icon-width` and `--icon-height` CSS variables. The adapter excludes that
specific interface shape while retaining ordinary linked pictures. The added
fixture verifies unchanged text, genuine linked media, and stable initial versus
expanded media identity. All nine affected contract tests passed. Exact proven
icon URLs were removed only from derived observations; raw captures were kept.

## 2026-12-03: primary uploader identity

Following-feed metadata for collaborative video `BV1uM1QzZEPU` named performer
UID `2061331764`. An ordinary merge replaced the previously verified primary
uploader UID `441167301` and reported the item unchanged. Direct cloud-page
inspection confirmed a unique main-uploader role for `441167301` and a performer
role for `2061331764`. No discussion from this video was collected during the
run. The incorrect owner would have changed permission and discussion-policy
matching, so it was corrected before publication.

Ordinary updates now reject conflicting nonempty author IDs. Same-UID display
name/profile updates remain allowed and are reported as supplements. A genuine
ownership correction must be an explicit source supplement containing the
expected previous UID, same-item source URL, actual observation time, replacement
profile, and evidence description. It cannot bundle protected content. Old
owner-dependent fields are retired from the active item, permissions are reset,
and the source policy is recomputed. Replaying identical correction evidence
cannot discard subsequently acquired content for the corrected owner. The
eight focused identity regressions and the complete 102-test Python gate passed.

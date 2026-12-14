# Hardening and continuation verification: December 5, 2026

## Historical verified outcome and access model

At this historical checkpoint, source and the canonical archive were in private
`LuckytoeUSTC/BiZhi`, repository ID `1482265102`. The owner required a public web
reader; choosing Sites was the assistant's implementation decision. Repository
visibility and reader access are distinct. This report records the earlier
verified checkpoint. Later hosting changes and the latest instruction to leave
the personal website repository are tracked in `docs/handoff.md` and the verified
deployment records. They do not rewrite the measurements or delivery receipts
below. The owner later made the complete repository public and authorized
continued uploads and reader publication there. References to private storage
in this report describe the December 5 checkpoint. This dated report is not a
current deployment or collection checklist.

At this historical checkpoint, the reader was deployed at
<https://lucky-bizhi-reader.oddknoll4.chatgpt.site>. Sites reported successful
deployment at `2026-12-04T21:50:28Z` (December 5, 05:50:28 Asia/Shanghai), with
deployment ID `appgdep_6b13359badd08191aeea5e9413b8506a`. Native deployment proof
is verified. The prepared reader feed SHA-256 is
`15f8b29ce04e0fa10abb51a81157808814d45b6fc1cc576948b6ae73b9fb2d7a`.
The cloud browser subsequently opened the public root without login, rendered
the dark interface and an original body, and switched both platforms and modes.
Stream showed 149 Bilibili plus 24 Zhihu entries (173 total); Tide showed 11.
Canonical receipt `publication-15f8b29ce04e0fa10abb` records that verified
173-item delivery, separately from acquisition and native deployment proof.

Old personal-site cleanup is verified at commit
`49d1de62fdcff3d3e9ae619864bd700f17f3b086`, tree
`107f6619c94fa240bb05fc24be941dc8eb22d558`: 52 project files were removed from
`bizhi-project/` and `bizhi/`; all eight unrelated personal website files were
preserved exactly. Existing Git history was retained. The initial private-copy
commit and original routing evidence remain in `repository-migration.md`.

## Data engine and publication preparation

The ingest path indexes canonical IDs and aliases for matching an incoming
batch, avoiding a fresh scan of the entire archive for each incoming record.
Ambiguous aliases still fail rather than selecting an arbitrary owner. The
existing canonical identity, merge, collection, and replay contracts remain in
force.

Bundle preparation avoids duplicating large complete comment payloads merely to
construct the small reader index. Full originals and selected discussions still
live in the referenced content files. Reduced intermediate allocation does not
mean that input data was truncated or removed.

The public runtime projection includes at most two source-run records: the
newest successful source check and a successful representative of the newest
discovery collection. It preserves the collection's original earliest start,
including an older collection retried later. Canonical acquisition history is
unchanged: the verified archive still contains 173 items and 111 runs. In this
dataset the public run projection shrank from 111 entries to two. This removes
redundant runtime history, not canonical evidence.

Build and manifest preparation now share the existing state lock. Manifest
collection and content reads also bind the canonical/public index generation
and output-directory generation, failing closed if a noncooperating writer or
directory swap changes them during the read. Hidden files, temporary files, and
lock artifacts are excluded. At this checkpoint, workflow progress was kept
as private source data. Site preparation exports the generated reader artifact without adding the
private source ledger, grants, or operational checkpoint files to the reader.

## Measured local performance

These are local synthetic-fixture measurements, not end-to-end feed timings or
service-level promises. The figures exclude browser loading, source pagination,
network transfer, GitHub latency, and approval review. Fixture sizes matter;
real-world gains depend on archive shape and the fraction of time spent in those
external steps.

| Measurement | Before | After |
| --- | ---: | ---: |
| Ingest fixture: 3,000 existing records and 1,000 incoming records | 0.823 s | 0.300 s |
| Bundle fixture: 100 items and 50,000 comments | 2.808 s | 0.782 s |
| Extra traced allocation during that bundle fixture | 31.496 MiB | 0.313 MiB |

The allocation measurement describes additional traced Python allocation for the
measured operation; it is not total process memory, browser memory, or a claim
that the complete archive fits in 0.313 MiB. Canonical item/run counts and current
content-reference closure were checked separately from performance timings.

## Reader responsiveness and bounded resource use

- Verified item caching uses a least-recently-used limit of 32 items and 16 MiB.
  A valid oversized item remains readable but is not retained in that cache.
- Superseded item fetches are aborted. Same-key reselection and promise-identity
  guards prevent an older request from replacing a newer selection.
- Leaving the mobile reading pane removes the player iframe and stops its audio.
- Selection in a 20,000-item fixture updates only the old and new `aria-current`
  entries, rather than replacing the entire timeline HTML.
- Date/relative-time formatting reuses cached `Intl` formatters.
- Iterative comment traversal preserves 4,001 comments at a depth of 4,000 and
  terminates cycles safely.
- Explicit successful source runs take precedence over later failed attempts in
  Tide freshness. The compact two-run projection matches full-history Clean and
  freshness behavior, including retries of old collections.

Initial feed loading and initial timeline construction remain proportional to
the number of entries. This release does not implement or claim virtualization.

## Shorter chat output and reliable continuation

`status --compact` returns bounded counts and source summaries. `plan --compact`
returns one small queue page, omitting original bodies, prior-delivery history,
and known-ID arrays. A cursor binds the whole plan and its original time window;
changed inputs invalidate it. A 10,000-target test stays below 3 KB for a
three-entry page. Full content stays in canonical files.

`tools/workflow_progress.py` persists `data/workflow/current.json` and a frozen
metadata plan under `data/workflow/runs/`. It records the precise next action,
stable ingest run IDs, digest references, and separate acquisition, build,
private-persistence, and optional delivery stages. It does not copy the ledger.

Interruption after ingestion leads to `record_existing_ingest`; it does not
start a second collection. Repeated result acknowledgements are idempotent.
An unfinished workflow cannot silently be replaced. Default feed and implicit
seek do not queue historical comment-only backlog; an explicit item request can
still select that work. A source blocker is retained honestly and work moves on.
A persistence blocker stops at the unresolved external action.

At this checkpoint, resume guards covered repository identity/private visibility, exact head,
canonical index and item closure, source/grant configuration, optional
authorization and deployment configuration, frozen plan hashes, artifact hashes,
checkpoint concurrency, path escapes, and symlinks. An orphan frozen plan from
an interrupted startup can be reused only with matching inputs.

Committing a checkpoint itself changes the remote head. After independently
verifying the new snapshot and unchanged logical inputs, reconcile this known
head drift once using its evidence reference. Do not repeat acquisition or chase
a self-referential commit SHA through endless checkpoint-only commits.

The installed skill now begins with a short resume-first entry. `resume` and
`continue` do not create a new run. Without a checkpoint they return compact
read-only status; with unfinished progress they return its bounded next action.
Legacy status/feed/seek calls retain compact read-only planning compatibility.
Ten isolated wrapper integration calls passed, with representative output sizes
of approximately 1.4-1.7 KB.

## Authorization is evidence, not a platform permission switch

Saved user instructions and standing-scope references help the next chat recover
the actual requested work. They cannot grant platform permissions, change app
approval settings, or guarantee that a later automatic review accepts an action.
The helper explicitly reports that it does not independently verify GitHub or
grant authority. An actual new rejection must be reported with its action and
stated reason; do not evade it through another transport or payload shape.

## Validation record

- Full Python suite: 171 tests passed.
- Reader JavaScript suites: 44 tests passed across seven suites, including the
  new resilience and canceled-request cases.
- Focused continuation coverage includes large-plan boundedness, stale cursors,
  interrupted ingestion, orphan-plan recovery, idempotent acknowledgements,
  stale remote heads, changed configuration/targets, artifact mutation, path and
  symlink escape rejection, shared-lock contention, and phase-specific evidence.
- Native public deployment proof: verified as recorded above.
- Public cloud-browser rendering: verified without login; original body loaded;
  both platforms and modes switched; Stream 173 and Tide 11 checked.
- Delivery receipt: `publication-15f8b29ce04e0fa10abb`, 173 items.
- Live Clean was not invoked; its state effects are covered by regressions.
  Actual embedded playback was not exercised in this deployment check.

Performance, canonical-data integrity, private persistence, deployment, browser
behavior, and delivery receipts remain distinct checks. Passing one does not
silently assert the others.

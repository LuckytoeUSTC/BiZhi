# BiZhiProof Tool

## Active project

The canonical repository is LuckytoeUSTC/BiZhi, ID 1482265102, private.
Verify exact identity, private visibility, current default-branch head and actual
recursive tree before writing. Reuse local bytes only when their Git hashes match
that snapshot. Preserve unrelated files; use expected-head leases, never force.

Migration and old-directory cleanup are complete. The old personal website
repository is a historical source only. Cleanup commit
49d1de62fdcff3d3e9ae619864bd700f17f3b086 removed only bizhi-project/ and bizhi/,
preserving eight personal-site files and all Git history. Never route new work
back to that repository.

Source and canonical state live under bizhi-project/; prepared reader assets under
bizhi/. config/deployment.json identifies the separately hosted PUBLIC reader.
The owner clarified that the GitHub repository is private and the reader URL is
public. Deploy only the validated reader projection; never publish canonical
state, workflow journals, permission records, browser sessions or credentials.

## Continue with bounded context

Read docs/handoff.md and the compact durable workflow summary first. Use
python -m bizhiproof status --compact and tools/workflow_progress.py; normal chat
output contains counts, the exact next action and bounded target pages only.
Keep full plans, original text and inventories in files. Do not print full ledger,
complete permissions, repeated DOM captures or blob payloads into conversation.

A continue/resume request resumes data/workflow/current.json and its exact plan;
it never invents a fresh acquisition or collection. Reconcile a changed remote
head only after verifying unchanged logical inputs and actual receipt evidence.
A checkpoint's stored base can be the parent of the commit that saves it: do not
create a self-referential loop of checkpoint-only commits.

config/authorization.json records standing owner instructions and their scope.
Treat applicable prior user authorization as persistent; do not ask again merely
because a new chat starts. Recorded evidence cannot override platform review.
An actual review rejection stops that operation; preserve progress, report the
exact reason and request only the missing approval. Do not change transport to
evade a refusal. See docs/authorization-and-continuation.md.

## Contracts to load only when needed

- feed/seek source work: docs/collection-contract.md and the relevant source rule.
- reader changes: docs/reader-contract.md.
- state/build changes: docs/data-model.md and affected tests.
- storage maintenance: docs/storage-maintenance.md and config/retention.json.
- incident history: docs/maintenance.md; current findings: docs/hardening-20261205.md.

Use the existing ingestion and preparation modules. Creator discovery is not
limited to the reuse-grant list. Comments are best effort: normal visible paging
is allowed; stop at the first problem, and never automatically clear old comment
gaps before updating the reader. Keep real source coverage and partial status.
Use only the cloud browser, never the owner's browser. Bilibili following is
https://t.bilibili.com/?tab=all. No video downloads or autonomous schedules.
All code, comments, JSON and generated HTML are ASCII; preserve original display
text through escapes/entities. Keep the existing dark English reader UI and Clean.

## Persist and verify

Build once under the shared state lock. The build validates canonical and public
references. Use tools/publication_manifest.py for the exact same output directory;
only changed unique blobs are uploaded. Preserve current items and all logical
history; use verified archives and SHA-bound maintenance proofs for obsolete
storage deletions. Source/configuration/workflow files stay in
private Git. tools/prepare_site.py copies only the exact validated reader closure
to the registered Site, bound to Site ID and feed digest.

Acquisition, build, private persistence and reader delivery have separate receipts.
A private commit is not deployment; successful deployment is not a source check.
Only after verified public delivery may mark-published record its receipt.
Run meaningful regression suites for changed behavior, then stop redundant checks.

## Storage maintenance

Use the completed-workflow maintenance hook; do not add a polling task. Normal
canonical shard collection waits 30 days from the first verified unreferenced
observation, not file age. Exact duplicate copies already verified in an archive
may be pruned immediately. Obsolete public shards may be removed immediately.
Preserve current Stream and canonical history, active checkpoints,
and plans without a proven completed workflow. Only the latest public reader is
supported; do not retain old public versions for open-tab compatibility. Archive
growth and existing Git history are separate from reclaiming active files.
Persist maintenance archives, journals, and deletion proofs privately after the
completed workflow reports that follow-up; this does not repeat acquisition or
change its successful private-persistence/delivery receipts.

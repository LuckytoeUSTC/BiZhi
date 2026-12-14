# Authorization and short continuation

The owner asks to say only continue/resume in a new project conversation. The
assistant should load this project's verified current state and applicable prior
instructions, not ask the owner to repeat completed approvals or recreate work.
config/authorization.json preserves the current repository and reader boundaries and
provenance. Creator grants remain in the existing registry and are resolved by
helpers per target rather than printed wholesale.

## Current public repository and reader route

The owner made `LuckytoeUSTC/BiZhi` public and explicitly authorized transferring
the existing project permissions to this public repository, including uploads
and publication. Verify repository ID `1482265102`, public visibility, and the
actual branch snapshot. The complete project remains on `main`; the reader uses
only the validated closure at the root of `gh-pages`, with URL
`https://luckytoeustc.github.io/BiZhi/`. Pages is configured for that source.

The whole canonical repository is now public. Source, grants, canonical state,
source evidence, archives, and workflow records uploaded to `main` are not
private merely because they are excluded from the static reader. The reader
branch remains restricted to its validated projection for deployment integrity.
The exact later owner instruction and current boundaries belong in
`config/authorization.json`; preserve all earlier approvals as historical records.

Future Feed publication must not write to the personal website repository.
Verify the independent reader before removing the reviewed old reader files;
preserve unrelated personal-site files and Git history. The old private-source
requirement and personal Pages route do not override this later instruction.
See [the current handoff](handoff.md) for live verification and cleanup status.

## Indefinite approval for similar batches from December 12, 2026

Use the historical approval record
`config/authorization.json#owner-approval-20261212-recurring-uploads-and-pages`.
It contains the owner's exact instruction, the preceding question naming both
repositories, the owner's answer and a link to the original batch receipt.
The separate later instruction extends that scope to future similar uploads
and publication across this project. It has no expiry. Apply any later change
or withdrawal immediately, including one made in the current conversation.

| Operation recorded in the December 12 approval | Covered material |
| --- | --- |
| Private save to LuckytoeUSTC/BiZhi | Full bizhi-project/data/state.json, historical metadata and publication log, source evidence, authorized originals and discussions, private grants, progress, prepared reader files, maintenance and delivery receipts within the existing prefixes. |
| Public route named in the December 12 approval: LuckytoeUSTC/luckytoeustc.github.io under bizhi/ | Anyone may read the validated reader, including new and revised authorized originals, pictures, official embeds, comments, default replies and AI Reviews. Keep all private records out. |

For a similar requested update, read the actual evidence and check both
destinations before writing. Apply the existing creator rules. A new date,
large full index, changed content count, or final receipt sync does not by
itself require another owner confirmation. Keep the requested delivery option
explicit. A persistence-only run updates public canonical state without
asserting reader delivery. No schedule is created.

New Feed, Seek and Launch checkpoints carry a compact recurring_evidence_ref
when the active record matches the route. This preserves all caller references
even if the normal list already contains 20. Previously completed runs retain
their own historical evidence. A reference points to the original instruction
and confers no access. Never treat it as resolution of an actual refusal.
If review asks for information, use the exact scope and owner provenance where
supported. Keep GitHub plugin permission settings unchanged and honor any platform rejection.

## Project-wide authorization recorded on December 6

The owner explicitly approved saving the prepared repair code, creator permission
scope records, raw comments, acquisition evidence and workflow progress to
private LuckytoeUSTC/BiZhi after the assistant reported an automatic review block.
The same reply directs inheritance of the existing authorization across all
current and future tasks and chats in BiZhiProof-Tool. Its exact original wording
is preserved, without paraphrase replacement, in config/authorization.json under
evidence ID owner-approval-20261206-project-inheritance. JSON Unicode escapes
retain that wording while keeping the source file ASCII.

Future tasks and conversations should use this recorded approval together with
applicable prior instructions. A task boundary, new chat or context reset is not
by itself a reason to request the same approval again. Inheritance remains within
the current standing_scope, canonical write prefixes, reader projection,
maintenance rules and exclusions; follow any later user change or revocation.
It does not grant access to unrelated repositories, expose unrelated private data,
rewrite history, alter plugin permissions or create unrequested schedules.
Platform review remains binding even when owner authorization is already clear.

## Destinations and review boundaries

The canonical repository is public LuckytoeUSTC/BiZhi, ID 1482265102. Verify
`main` for complete project persistence and `gh-pages` for reader delivery.
Source, canonical state, permission records, workflow evidence, and archives
remain on `main` under the latest owner authorization. Only validated reader
files belong on `gh-pages`; preserve unrelated files in any cleanup.

Private migration and public access were user instructions. The initial extra
Sites host was an assistant implementation choice. The December 6 record later
restored the personal Pages reader, and the owner then took over Sites deletion.
Those are historical stages; neither is an automatic next action. The latest
instruction to leave the personal repository governs the current transition.
Keep every prior deployment/source receipt unchanged. See
[repository history](repository-migration.md) for the provenance and its limits.

This is evidence, not a credential or an approval override. The December 5
inspection of GitHub action settings was a historical observation. A stored document,
retrieved chat quote or synthetic approval field cannot force the platform to
accept a sensitive write. Changing that plugin setting is a separate user choice;
this workflow does not change it. No implementation can honestly guarantee that
one word will bypass every future review.

Normal continuation: verify the canonical repository identity/public visibility
and exact head/tree; read compact workflow show; reconcile a legitimate persisted-parent
head after verifying unchanged inputs; perform the one reported next action.
Do not start a new discovery batch when resuming. Begin before a side effect,
record its actual receipt after it, and preserve interrupted/blocked status.
If ingestion succeeded before interruption, record the existing canonical run
instead of collecting it again. Verify a commit/branch before retrying transport.
For public delivery, independently verify the selected hosting target. For Git
delivery, verify its repository ID, visibility, branch, and complete tree; never
substitute a canonical-main snapshot for the reader branch or assume a
historical route is current.

Apply already recorded approval before deciding that another confirmation is
missing. If platform review still refuses an operation, stop that action, retain
the prepared exact payload and receipts, and present its destination, scope and
stated reason. Request only approval genuinely missing for the blocked operation;
do not repeat a confirmation merely because continuation uses a new task or chat.
Do not split, compress, reroute or relabel it to evade review. Independent
authorized work may continue.

A practical new-chat entry is simply continue. The persistent skill routes it to
resume, loads data/workflow/current.json, its frozen plan, recorded authority and
receipt references. When no active workflow exists, report that fact and the
project's next requested work; do not fabricate progress. The short current
handoff lives in docs/handoff.md; historical incidents stay elsewhere.

Chat discipline: one concise progress update when something useful changes,
roughly at most a minute apart; bounded pages (default five targets), no original
body dumps, no repeated whole-registry/tree printing, one build validation, one
changed-file plan, and batched transport kept inside tool orchestration. Persist
actual phase evidence at source/stage boundaries and before stopping. This
reduces context use; it cannot remove ChatGPT's platform conversation limit or
automatically create a new chat after the UI has reached that limit.

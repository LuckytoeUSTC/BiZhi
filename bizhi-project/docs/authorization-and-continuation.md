# Authorization and short continuation

The owner asks to say only continue/resume in a new project conversation. The
assistant should load this project's verified current state and applicable prior
instructions, not ask the owner to repeat completed approvals or recreate work.
config/authorization.json preserves the exact private-storage and public-reader boundaries and
provenance. Creator grants remain in the existing registry and are resolved by
helpers per target rather than printed wholesale.

## Indefinite approval for similar batches from December 12, 2026

Use the private record
`config/authorization.json#owner-approval-20261212-recurring-uploads-and-pages`.
It contains the owner's exact instruction, the preceding question naming both
repositories, the owner's answer and a link to the original batch receipt.
The separate later instruction extends that scope to future similar uploads
and publication across this project. It has no expiry. Apply any later change
or withdrawal immediately, including one made in the current conversation.

| Operation on main | Covered material |
| --- | --- |
| Private save to LuckytoeUSTC/BiZhi | Full bizhi-project/data/state.json, historical metadata and publication log, source evidence, authorized originals and discussions, private grants, progress, prepared reader files, maintenance and delivery receipts within the existing prefixes. |
| Public release to LuckytoeUSTC/luckytoeustc.github.io under bizhi/ | Anyone may read the validated reader, including new and revised authorized originals, pictures, official embeds, comments, default replies and AI Reviews. Keep all private records out. |

For a similar requested update, read the actual evidence and check both
destinations before writing. Apply the existing creator rules. A new date,
large full index, changed content count, or final receipt sync does not by
itself require another owner confirmation. Keep the requested delivery option
explicit. A private-only run stays private. No schedule is created.

New Feed, Seek and Launch checkpoints carry a compact recurring_evidence_ref
when the active record matches the route. This preserves all caller references
even if the normal list already contains 20. Previously completed runs retain
their own historical evidence. A reference points to the original instruction
and confers no access. Never treat it as resolution of an actual refusal.
If review asks for information, use the exact scope and owner provenance where
supported. Keep GitHub settings unchanged and honor any platform rejection.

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
the existing standing_scope, private write prefixes, public reader projection,
maintenance rules and exclusions; follow any later user change or revocation.
It does not grant access to unrelated repositories, make private data public,
rewrite history, alter plugin permissions or create unrequested schedules.
Platform review remains binding even when owner authorization is already clear.

## Existing destinations and review boundaries

The private source repository remains LuckytoeUSTC/BiZhi, ID 1482265102. The owner
now explicitly selects the original GitHub Pages reader at
https://luckytoeustc.github.io/bizhi/, using only public repository
LuckytoeUSTC/luckytoeustc.github.io, ID 1450026826, branch main, prefix bizhi/.
Only the validated public projection may cross that boundary. Source, canonical
state, permission records, workflow evidence and archives remain private;
unrelated personal-site files are preserved.

Private migration and public access were user instructions. Selecting the extra
Sites host was an assistant implementation choice, not a separately established
user choice of provider. The current user instruction is to restore the original
Pages reader and then delete that extra site. Verify actual Pages delivery before
the scoped site deletion, and keep prior deployment/source receipts unchanged.

This is evidence, not a credential or an approval override. GitHub currently
inherits Allow low-risk actions, as inspected on December 5. A stored document,
retrieved chat quote or synthetic approval field cannot force the platform to
accept a sensitive write. Changing that plugin setting is a separate user choice;
this workflow does not change it. No implementation can honestly guarantee that
one word will bypass every future review.

Normal continuation: verify the canonical repository identity/private visibility
and exact head/tree; read compact workflow show; reconcile a legitimate persisted-parent
head after verifying unchanged inputs; perform the one reported next action.
Do not start a new discovery batch when resuming. Begin before a side effect,
record its actual receipt after it, and preserve interrupted/blocked status.
If ingestion succeeded before interruption, record the existing canonical run
instead of collecting it again. Verify a commit/branch before retrying transport.
For public delivery, independently verify the configured public repository's ID,
visibility, branch and tree; never substitute the private repository snapshot.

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

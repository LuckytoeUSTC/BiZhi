# Authorization and short continuation

The owner asks to say only continue/resume in a new project conversation. The
assistant should load this project's verified current state and applicable prior
instructions, not ask the owner to repeat completed approvals or recreate work.
config/authorization.json preserves the exact private-storage and public-reader boundaries and
provenance. Creator grants remain in the existing registry and are resolved by
helpers per target rather than printed wholesale.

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

If a real approval refusal occurs, stop that action, retain the prepared exact
payload and receipts, and present only its destination, scope and stated reason.
Request explicit approval only for the blocked operation. Do not split, compress,
reroute or relabel it to evade review. Independent authorized work may continue.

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

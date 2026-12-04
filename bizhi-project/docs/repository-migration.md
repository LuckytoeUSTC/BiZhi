# Repository routing investigation and private migration

## Current status

The owner authorized moving all BiZhi project files to a new private repository
before investigating the earlier use of the personal website repository. The owner
created `LuckytoeUSTC/BiZhi`, repository ID `1482265102`. The configured mode is
`private_git_only`. Verify the exact repository identity and current private
visibility before writing.

The complete private copy is committed and verified at
`13ed38d934e9712eb7dd851ee0b91c7b1b1bcc87`, actual tree
`426dbe4d61e5d00b076f5e560395745a0a062cef`. It preserves the exact 456-file
initial inventory and both current item-reference closures. Cleanup of the old
project directories is still pending explicit approval of a separately rejected
deletion commit, as detailed below.

No active reader or public-feed URL is configured. Private Git persistence does
not enable Pages, deploy a reader, establish reader delivery, or authorize a new
`mark-published` receipt. Existing publication receipts remain historical evidence.

## What the Git history establishes

The first BiZhi commit in the personal website repository was
`a589e54bdd391af8cf034ddabf84a3ed1ce4a631`, authored on November 30, 2026 at
22:17:31 Asia/Shanghai (14:17:31 UTC). Its message was "Add BiZhiProof reader,
reusable workflow modules and persistent update ledger". It added 29 files, all
under `bizhi-project/` or `bizhi/`, to the existing repository.

- [Initial BiZhi commit](https://github.com/LuckytoeUSTC/luckytoeustc.github.io/commit/a589e54bdd391af8cf034ddabf84a3ed1ce4a631)
- [Parent before BiZhi was added](https://github.com/LuckytoeUSTC/luckytoeustc.github.io/commit/cd274b41903d3d7b4af57590039720551f714ef5)
- [Pre-existing personal homepage README](https://github.com/LuckytoeUSTC/luckytoeustc.github.io/blob/cd274b41903d3d7b4af57590039720551f714ef5/README.md)
- [Initial project README](https://github.com/LuckytoeUSTC/luckytoeustc.github.io/blob/a589e54bdd391af8cf034ddabf84a3ed1ce4a631/bizhi-project/README.md)
- [Initial project operating instructions](https://github.com/LuckytoeUSTC/luckytoeustc.github.io/blob/a589e54bdd391af8cf034ddabf84a3ed1ce4a631/bizhi-project/AGENTS.md)

The parent already contained the personal academic homepage. Its README described
the academic home, personal page, SOP map, and root GitHub Pages deployment. The
initial project README explicitly selected the already-enabled root Pages setup
to avoid an additional hosted service, subscription, custom domain, or Actions
schedule. The initial project `AGENTS.md` then hardcoded
`LuckytoeUSTC/luckytoeustc.github.io`, branch `main`, as the project destination.

The implementation therefore reused the existing Pages host and persisted that
choice in the instructions used by subsequent runs. It did not implement the
requested separate project repository at that stage. The recorded convenience
of the existing deployment explains the implementation path; it does not replace
the owner's repository requirement.

No inspected evidence demonstrates an attempted new-repository creation or a
creation failure. Do not attribute this routing to a failed GitHub operation,
automatic repository selection, or a connector limitation without new evidence.
The original decision-making beyond the committed instructions is not recorded
in these Git objects.

## Private-copy and cleanup boundaries

Preserve the complete current source, configuration, tests, canonical state,
current item-reference closures, generated reader bundle, historical acquisition
records, creator grants, historical receipts, and prepared archival material in
the verified private destination. Retain recoverable candidate bytes until the
full remote copy has been verified. Do not replace the newer candidate with the
older personal-repository state.

The historical source snapshot was
`ecce017f23669e9a984313dfbe5ac12d5c00ef2e`, with actual tree
`f5d06a2f5b75c5a208b7584fe8ea3fa2a82fed4a`. The prepared cleanup inventory at that
snapshot contained 52 project files under `bizhi-project/` and `bizhi/`. These are
historical planning inputs, not an executed deletion or a substitute for a fresh
remote snapshot.

After verifying the complete private copy, resolve a fresh head and complete
recursive tree of the old repository. Reconcile current ownership and blob hashes,
then remove only the verified project paths within those two prefixes using an
expected-head lease. Preserve every unrelated path and concurrent change. Never
force push or rewrite the personal repository's existing Git history.

The eight unrelated files in the audited snapshot were `.gitignore`, `.nojekyll`,
`README.md`, `assets/portrait.png`, `index.html`, `personal.html`, `sop-map.html`,
and `style.css`. Their blob hashes matched the personal-site parent before BiZhi
was added. Preserve these files and any additional unrelated files found during
the fresh cleanup check.

Historical repository names in identity evidence, grants, acquisition records,
and publication receipts remain provenance. They must not be globally replaced
with the new destination. Active routing uses only `LuckytoeUSTC/BiZhi`; never
fall back to the personal website repository for a project update.

## Verified private copy and pending old-directory cleanup

The owner explicitly applied the historical migration authorization to this
conversation. All 62 upload batches then completed. Private `main` was advanced
with an expected-head lease to initial migration commit
`13ed38d934e9712eb7dd851ee0b91c7b1b1bcc87`, actual root tree
`426dbe4d61e5d00b076f5e560395745a0a062cef`, and read back for verification.
The exact remote inventory contains 456 files totaling 20,293,227 bytes. The
canonical and generated-reader item-reference closures were verified, preserving
173 items, 11 Tide items, 111 acquisition runs, creator grants, and seven
historical publication receipts.

The frozen initial inventory has SHA-256
`3e891eb75d91107c826c52a6af643d83cc5faa5922b16021585501413ed42d61`. Keep the
frozen payload and transport receipts as initial migration evidence. Later local
documentation/policy and skill updates belong in a separate small delta; they
must not silently rewrite that inventory or replace newer source-workdir edits
with older payload copies.

The old repository's `main` remains at
`ecce017f23669e9a984313dfbe5ac12d5c00ef2e`, actual tree
`f5d06a2f5b75c5a208b7584fe8ea3fa2a82fed4a`. The prepared cleanup tree
`107f6619c94fa240bb05fc24be941dc8eb22d558` was checked to remove exactly 52
project files under `bizhi-project/` and `bizhi/`, preserving all eight unrelated
personal website files by exact mode and blob SHA. Automatic approval review
rejected the cleanup commit because it required explicit current wording
allowing deletion of those two directories. No cleanup commit or old-branch
update occurred. The owner has been asked to approve this exact directory scope.
Until that approval arrives, preserve the prepared tree and stop deletion actions;
do not substitute a different transport or deletion shape. Recheck the old head
and use an expected-head lease after approval. Keep unrelated files and all
existing Git history intact.

The earlier private-upload review failures are resolved history: batch 055 passed
reassessment after retrieval of the original user-authored migration instruction;
batch 058 was rejected again because review did not accept that retrieved
historical authorization or tool-confirmed private visibility as authorization in
the trusted current transcript. The owner's later direct instruction applying the
historical authorization to this conversation resolved that upload boundary. The
separate directory-deletion approval above is the only current migration block.

- Complete private-copy commit and exact initial inventory: verified.
- Current canonical and generated-reader item-reference closures: verified.
- Old-repository cleanup commit and old-branch readback: pending exact approval.
- Prepared cleanup preservation check: 52 project files removed, eight unrelated
  files unchanged in the detached tree; not yet committed to the old branch.
- Active reader deployment: not configured or authorized by this migration.

# Repository routing investigation and private migration

## Current status

The owner authorized moving all BiZhi project files to a new private repository
before investigating the earlier use of the personal website repository. The owner
created `LuckytoeUSTC/BiZhi`, repository ID `1482265102`. Source persistence is
private; the owner subsequently clarified that the reader URL must be public.
That clarification did not establish a choice of hosting provider. The assistant
selected Sites. The current user instruction explicitly restores the original
GitHub Pages reader and removes the extra Sites site after successful restoration.
Verify the exact canonical repository identity and private visibility before writes.

The complete private copy is committed and verified at
`13ed38d934e9712eb7dd851ee0b91c7b1b1bcc87`, actual tree
`426dbe4d61e5d00b076f5e560395745a0a062cef`. It preserves the exact 456-file
initial inventory and both current item-reference closures. Cleanup of the old
project directories is also complete and verified at commit
`49d1de62fdcff3d3e9ae619864bd700f17f3b086`, as detailed below.

The active public target is `https://luckytoeustc.github.io/bizhi/`, served from
public `LuckytoeUSTC/luckytoeustc.github.io`, ID `1450026826`, branch `main`,
prefix `bizhi/`. Only the validated reader projection may be restored there.
Source, canonical state, grants, workflow records and archives stay private;
all unrelated personal-site paths remain unchanged. Pages restoration is verified
at public commit `91b79bdc784db8a840fef243791e1435ecc57470`, actual tree
`9e8325834ec44c95bd0c1e9a467cafef2c9af040`. GitHub Pages workflow 47619213628
succeeded. All 196 live reader assets match their expected hashes; all eight
personal-site files are unchanged. The owner subsequently took over deletion of
the extra Sites project manually. Automated authentication and deletion are stopped;
no completed deletion is claimed. The handoff is recorded in
`config/deployment.json` under `owner_managed_site_deletion`; `retiring_site` is null.

Previous Sites delivery is retained as historical evidence, including the initial
173-item receipt `publication-15f8b29ce04e0fa10abb` and the later 192-item receipt
listed in `docs/handoff.md`. Historical success does not establish that the owner
selected Sites, and it does not prove that Pages restoration or site deletion has
already occurred. `config/deployment.json` separates verified Pages routing and pending Sites
retirement from those old provider receipts.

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
with the new destination. Canonical project updates use only `LuckytoeUSTC/BiZhi`.
The newly authorized public delivery route uses only the validated `bizhi/`
projection in the original public Pages repository. It must never receive
`bizhi-project/`, workflow evidence, permission records or private archives.

## Verified private copy and completed old-directory cleanup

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

The old repository cleanup was committed and verified at
`49d1de62fdcff3d3e9ae619864bd700f17f3b086`, actual tree
`107f6619c94fa240bb05fc24be941dc8eb22d558`. The commit removes exactly 52
project files under `bizhi-project/` and `bizhi/`, while preserving all eight
unrelated personal website files by exact mode and blob SHA. Existing Git
history was retained. The earlier head
`ecce017f23669e9a984313dfbe5ac12d5c00ef2e` and tree
`f5d06a2f5b75c5a208b7584fe8ea3fa2a82fed4a` remain historical migration evidence.

The earlier approval failures are resolved history. Private-upload batch 055
passed reassessment after retrieval of the original user-authored instruction;
batch 058 initially failed again. The owner's direct application of historical
authorization to this conversation resolved the private-upload boundary. The
cleanup commit subsequently received explicit directory-deletion authorization
and completed. Do not present those resolved incidents as current blockers.
Stored evidence still cannot guarantee that a future platform review will accept
another action; an actual new rejection must be reported on its own terms.

- Complete private-copy commit and exact initial inventory: verified.
- Current canonical and generated-reader item-reference closures: verified.
- Old-repository cleanup commit and branch readback: verified.
- Cleanup preservation check: 52 project files removed; eight unrelated files
  unchanged; personal-site Git history retained.
- Historical public Sites deployment: succeeded at `2026-12-04T21:50:28Z`, deployment ID
  `appgdep_6b13359badd08191aeea5e9413b8506a`; native deployment proof verified.
- Prepared reader feed SHA-256:
  `15f8b29ce04e0fa10abb51a81157808814d45b6fc1cc576948b6ae73b9fb2d7a`.
- Cloud-browser rendering: verified without login, with the dark interface, an
  original body, both platforms, 173 Stream items, and 11 Tide items.
- Historical canonical delivery receipt: `publication-15f8b29ce04e0fa10abb`, 173 items.
- Live Clean was not invoked; automated regressions cover its state effects.
  Actual embedded playback was not exercised in this deployment check.

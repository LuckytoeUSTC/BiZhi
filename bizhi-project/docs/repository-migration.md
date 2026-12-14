# Repository routing and migration history

## Current instruction and evidence limits

The owner requires complete departure from the personal website repository,
including its `bizhi/` reader. The owner subsequently made `LuckytoeUSTC/BiZhi`,
ID `1482265102`, public and authorized all existing project uploads and
publication there. The complete canonical project remains on `main`; the
independent reader uses the root of `gh-pages` at
`https://luckytoeustc.github.io/BiZhi/`. Pages is configured for that source.

Follow [the current handoff](handoff.md) for live verification and old-reader
cleanup. Future Feed publication must not write to the personal repository.
Verify the independent reader before deleting the reviewed old reader files;
preserve unrelated personal-site files and Git history.

Historical authorization records, deployment receipts, source URLs, and Git
objects stay unchanged. Their earlier private-repository status remains a fact
about those operations, not a promise about the repository's current visibility.
The chronology below describes earlier evidence; it does not reinstate an old
route or old visibility requirement.

## Verified routing chronology

| Stage | Evidence and meaning |
| --- | --- |
| November 30, 2026 | The initial implementation reused the already enabled personal Pages repository for source and reader. The committed instructions describe convenience; they do not establish that the requested separate repository was created. |
| December 3 | The saved owner instruction required moving all project files to a new private repository before investigating the original routing. The owner created `LuckytoeUSTC/BiZhi`. |
| December 4 UTC / December 5 Shanghai | The complete initial private copy and deletion of 52 old project paths were verified. The assistant-selected Sites reader was also deployed. The owner had required public access, which did not itself select Sites. |
| December 6, 14:36-14:44 Shanghai | `launch-20261206-pages-restore` restored the validated reader to the personal Pages repository. Its saved authority reference identifies a conversation request to restore the original reader and delete the extra Site. |
| December 6, 16:06 Shanghai | A later owner handoff stopped automated Sites authentication and deletion. The owner would handle deletion; no verified deletion is recorded. |
| December 12 | The saved batch question explicitly named public `LuckytoeUSTC/luckytoeustc.github.io/bizhi/`; the saved answer approved that batch's private save and public publication. A separate instruction extended similar future batches without expiry, subject to later owner changes. |
| Latest hosting clarification | The owner requires complete departure from the personal repository and an independent reader from BiZhi. This supersedes the earlier routing. |
| Subsequent visibility decision | The owner made BiZhi public and expressly authorized transferring the existing project permissions, uploads, and publication to it. Pages is configured for gh-pages/root; live verification and old-reader cleanup are tracked separately. |

The December 6 restoration record contains an English summary and an authority
reference, but not the original verbatim user message or its exact instruction
timestamp. Its workflow timestamps prove when the restoration ran. Do not present
the summary as an independently recovered quotation or infer an unrecorded
reason for the owner's earlier wording.

The restoration completed at public commit
`91b79bdc784db8a840fef243791e1435ecc57470`, tree
`9e8325834ec44c95bd0c1e9a467cafef2c9af040`; Pages workflow `47619213628`
succeeded. All 196 reader files then matched the prepared payload and all eight
unrelated personal-site files remained unchanged. It used the existing 192-item
Stream and 19-item Tide, with no new source collection. Those are restoration-time
counts, not current totals.

Pinned historical evidence at the earlier audited commit:

- [Restoration completion and authority reference](https://github.com/LuckytoeUSTC/BiZhi/blob/303458ee6318391f64d47c06366864735f9d8302/bizhi-project/data/workflow/runs/launch-20261206-pages-restore.complete.json).
- [Restoration live verification](https://github.com/LuckytoeUSTC/BiZhi/blob/303458ee6318391f64d47c06366864735f9d8302/bizhi-project/data/workflow/evidence/launch-20261206-pages-restore-live.json).
- [Owner-managed Sites handoff](https://github.com/LuckytoeUSTC/BiZhi/blob/303458ee6318391f64d47c06366864735f9d8302/bizhi-project/data/workflow/evidence/sites-retirement-owner-handoff-20261206.json).
- [December 12 batch question and answer](https://github.com/LuckytoeUSTC/BiZhi/blob/303458ee6318391f64d47c06366864735f9d8302/bizhi-project/data/workflow/evidence/feed-20261212T144942Z-e2d0868d/batch-approval.json).
- [Authorization record with the later recurring instruction](https://github.com/LuckytoeUSTC/BiZhi/blob/303458ee6318391f64d47c06366864735f9d8302/bizhi-project/config/authorization.json).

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

## Historical private-copy and cleanup boundaries

The original migration preserved complete source, configuration, tests,
canonical state, item-reference closures, the generated reader, acquisition
history, creator grants, receipts, and archival material in the then-private
destination. Its recovery rule was to retain candidate bytes until the full copy
was verified, without replacing newer candidates with older personal-repository
state. The latest public-repository decision leaves that history intact.

The historical source snapshot was
`ecce017f23669e9a984313dfbe5ac12d5c00ef2e`, with actual tree
`f5d06a2f5b75c5a208b7584fe8ea3fa2a82fed4a`. The prepared cleanup inventory at that
snapshot contained 52 project files under `bizhi-project/` and `bizhi/`. These are
historical planning inputs, not an executed deletion or a substitute for a fresh
remote snapshot.

The completed cleanup verified the full private copy and a fresh complete tree
of the old repository before removing the exact project paths with an expected-
head lease. That historical candidate list is not a command to delete a later
tree. Any new cleanup must independently verify current ownership, exact blob
hashes, and preservation of unrelated files and concurrent changes. Never force
push or rewrite the personal repository's existing Git history.

The eight unrelated files in the audited snapshot were `.gitignore`, `.nojekyll`,
`README.md`, `assets/portrait.png`, `index.html`, `personal.html`, `sop-map.html`,
and `style.css`. Their blob hashes matched the personal-site parent before BiZhi
was added. Preserve these files and any additional unrelated files found during
the fresh cleanup check.

Historical repository names in identity evidence, grants, acquisition records,
and publication receipts remain provenance. They must not be globally replaced
with the new destination. Canonical project updates use only `LuckytoeUSTC/BiZhi`.
The later December 6 Pages restoration placed only the validated `bizhi/`
projection there. The latest owner instruction now requires complete departure
from that repository. The Pages reader branch remains limited to reader
output. Complete source, workflow evidence, grants, and archives now stay on
public BiZhi/main under the later explicit owner authorization.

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

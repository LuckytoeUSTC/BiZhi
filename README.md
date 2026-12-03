# BiZhiProof-Tool

Private source, reader build, and saved state for the owner's manual Bilibili and
Zhihu reading workflow.

The active repository is `LuckytoeUSTC/BiZhi`, verified private before migration.
This repository is separate from the owner's personal website. Private Git
persistence does not enable a website, GitHub Pages, or a delivery receipt.

## Layout

- `bizhi-project/`: application source, tests, configuration, and canonical state.
- `bizhi/`: prepared reader bundle and its immutable content files.
- `workflow/bizhi-follow/`: snapshot of the installed four-module workflow skill.
- `archive/historical-items/`: lossless archive of superseded local item files.
- `archive/migration/`: reviewed inventory and migration evidence.

Read `bizhi-project/AGENTS.md` and `bizhi-project/docs/maintenance.md` before work.
Use the existing `feed`, `status`, `seek`, and `launch` workflow modules. Routine
updates compare the current private Git tree and upload only changed files and
new immutable item files, followed by the small index. Do not upload a rebuilt
monolithic state file.

The migration starts with this README so that an empty repository has a branch.
The complete snapshot and its verification are recorded in subsequent commits
and `archive/migration/`. Old project paths may be removed from the personal
website only after the complete private copy is verified.

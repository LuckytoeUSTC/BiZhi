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

The complete initial private copy is verified at commit
`13ed38d934e9712eb7dd851ee0b91c7b1b1bcc87`: all 456 initial files match
the reviewed inventory. See `archive/migration/completion.json` for the verified
copy and the separate status of old-repository cleanup. This repository is the
active source of truth for future project work.

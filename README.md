# BiZhiProof-Tool

Private source, canonical state and workflow records for the owner's manual Bilibili and Zhihu reading project.

## Active reader

Public reader: https://lucky-bizhi-reader.oddknoll4.chatgpt.site/

The website is public. This GitHub repository remains private. Only the validated reader bundle is copied to the dedicated Sites project; canonical state, acquisition history, permissions and workflow checkpoints stay here.

## Layout and continuation

- `bizhi-project/`: application, tests, configuration and canonical data.
- `bizhi/`: validated reader bundle and immutable reader item payloads.
- `workflow/bizhi-follow/`: current installed skill snapshot.
- `archive/historical-items/`: lossless superseded-item archive.
- `archive/migration/`: initial migration evidence and current completion record.

Start with `bizhi-project/AGENTS.md` and `bizhi-project/docs/handoff.md`. The `resume`/`continue` workflow restores a durable checkpoint without creating another acquisition run. Feed, seek and launch use bounded summaries, explicit phase receipts and expected-head verification. Read the current `config/authorization.json` and `config/deployment.json` before external writes; saved authorization does not bypass platform review.

The old personal-site project directories were removed in commit `49d1de62fdcff3d3e9ae619864bd700f17f3b086`; all eight personal-site files and Git history were preserved. Initial private-copy evidence at `13ed38d934e9712eb7dd851ee0b91c7b1b1bcc87` remains unchanged.

See `bizhi-project/docs/hardening-20261205.md` for the fixes, tests, performance measurements and remaining scale limits.

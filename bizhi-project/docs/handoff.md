# Current handoff

Canonical private repository: LuckytoeUSTC/BiZhi, ID1482265102. Verify the live
head; never treat a remembered commit as current. Old personal-site cleanup is
complete at49d1de62fdcff3d3e9ae619864bd700f17f3b086:52project files removed,
eight personal-site files and Git history preserved.

The December5 hardening pass preserves173canonical items,11Tide IDs and source
observations. It adds bounded CLI output, durable phase/receipt checkpoints,
safer ingestion/persistence, bounded reader caches and strict public export.
Read docs/hardening-20261205.md for evidence and tested limits.

Public reader hosting is declared in config/deployment.json. Its status and URL
must be verified separately from private Git persistence. Canonical state,
permission registry and data/workflow never belong in the public Site.

For continue/resume, first inspect tools/workflow_progress.py show using the
fresh verified snapshot. Keep full plans in data/workflow/runs; print only the
bounded summary. If no active workflow exists, no unfinished feed should be
invented. The current source data comes from the existing December3 acquisition;
maintenance, publication and AI-only work do not make source checks newer.

User authorization persists within config/authorization.json's scope. Actual
platform approval refusals remain binding; see docs/authorization-and-continuation.md.

## Verified delivery

Public reader: https://lucky-bizhi-reader.oddknoll4.chatgpt.site/

Native deployment succeeded at 2026-12-04T21:50:28Z. Live cloud browser
loaded the reader without sign-in and verified Bilibili Stream 149, Zhihu Stream
24, Tide 11, body loading, platform selection, and mode switching.
The matching delivery receipt is publication-15f8b29ce04e0fa10abb.
Final validation: 171 Python tests and 44 JavaScript tests passed.
No new acquisition run was started during maintenance.

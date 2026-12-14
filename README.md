# BiZhiProof-Tool

Private source, canonical content, workflow records, and recoverable history for
the manually updated Bilibili and Zhihu reader. The canonical repository is
`LuckytoeUSTC/BiZhi`, repository ID `1482265102`.

## Start here

- [Project guide](bizhi-project/README.md): everyday commands and data boundaries.
- [Operating instructions](bizhi-project/AGENTS.md): current project rules.
- [Current handoff](bizhi-project/docs/handoff.md): latest completed work and open tasks.
- [Authorization](bizhi-project/config/authorization.json) and
  [deployment state](bizhi-project/config/deployment.json): recorded scope and verified delivery evidence.
- [Repository history](bizhi-project/docs/repository-migration.md): initial routing,
  private migration, and later hosting corrections.

## Hosting transition

The prepared independent target is the root of the `gh-pages` branch in private
`LuckytoeUSTC/BiZhi`, with expected reader URL
<https://luckytoeustc.github.io/BiZhi/>. Canonical project material stays on `main`;
`gh-pages` receives only the validated reader. Pages is not enabled yet, so this
is a prepared target, not a verified live reader. Account support and activation
still need verification.

The personal website repository is now a legacy serving location. Future Feed
publication must not write there. Keep its existing reader until the independent
replacement is verified, then remove only the reviewed 296 reader files and
preserve all eight unrelated personal-site files. Read the current handoff for
the actual transition status.

Only the validated reader output may become public. Source code, canonical state,
creator grants, raw collection evidence, workflow checkpoints, and private
archives remain private. Historical URLs and receipts retain their original
meaning and must not be rewritten to suggest a different past deployment.

## Repository layout

| Path | Purpose |
| --- | --- |
| `bizhi-project/` | Source, configuration, tests, canonical state, and operational documentation. |
| `bizhi/` | Validated generated reader bundle retained privately for publication. |
| `workflow/bizhi-follow/` | Versioned workflow reference; verify it against the installed skill before use. |
| `archive/historical-items/` | Lossless archive of superseded canonical item files, manifest, and restorer. |
| `archive/migration/` | Historical inventories and receipts for the original private migration. |

Continue from the saved workflow and verified remote snapshot. A new chat is not
a reason to initialize the project again, repeat collection, or request the same
in-scope authorization. Apply the latest owner instruction and platform review.

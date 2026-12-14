# BiZhiProof-Tool

Source, canonical content, workflow records, and recoverable history for the
manually updated Bilibili and Zhihu reader. The owner made
`LuckytoeUSTC/BiZhi` public and explicitly authorized continued project uploads
and publication there. The repository ID remains `1482265102`.

## Start here

- [Project guide](bizhi-project/README.md): everyday commands and data boundaries.
- [Operating instructions](bizhi-project/AGENTS.md): current project rules.
- [Current handoff](bizhi-project/docs/handoff.md): latest completed work and rollout status.
- [Authorization](bizhi-project/config/authorization.json) and
  [deployment state](bizhi-project/config/deployment.json): recorded scope and verified delivery evidence.
- [Repository history](bizhi-project/docs/repository-migration.md): initial routing,
  the historical private migration, and later hosting changes.

## Independent reader and branch roles

The reader URL is <https://luckytoeustc.github.io/BiZhi/>. GitHub Pages is configured
to serve the root of `gh-pages` in this repository. `main` holds the complete
project, including canonical state and evidence; `gh-pages` holds only the
validated static reader closure. Both branches belong to the public repository.
The separate branch is a deployment boundary, not a privacy boundary.

The independent reader is live and verified. All 296 old reader files have
been removed from the personal website repository, while its eight unrelated
files are unchanged. The current handoff links the deployment, cleanup and
new-URL receipt evidence. Future Feed publication uses this repository only.

Historical records retain the visibility, URLs, hashes, and scope that applied
when they were created. They must not be rewritten to imply that earlier uploads
or deployments used today's route.

## Repository layout on main

| Path | Purpose |
| --- | --- |
| `bizhi-project/` | Source, configuration, tests, canonical state, and operational documentation. |
| `bizhi/` | Validated generated reader bundle retained with the project before reader-branch delivery. |
| `workflow/bizhi-follow/` | Versioned workflow reference; verify it against the installed skill before use. |
| `archive/historical-items/` | Lossless archive of superseded canonical item files, manifest, and restorer. |
| `archive/migration/` | Immutable inventories and receipts for the historical private migration. |

Continue from the saved workflow and verified remote snapshot. A new chat is not
a reason to initialize the project again, repeat collection, or request the same
in-scope authorization. Apply the latest owner instruction and platform review.

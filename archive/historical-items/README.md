# Historical item preservation

This archive preserves 196 superseded item files byte for byte. It does not add
them to either current index. At the original migration snapshot, the logical
ledger contained 173 items; that historical count is not the current total.
This archive was created during the private migration. The owner subsequently
made the complete BiZhi repository public and authorized its continued use.
Retain the archive on canonical `main`; it is excluded from the reader branch.

The payload is a deterministic standard USTAR archive compressed with gzip. To
fit the connector request budget it is stored as ordered base64 JSON parts, each
under 256 KiB. The manifest records the exact encoded and decoded part hashes,
complete archive hash, and original path, size, and hashes of every item file.

From this directory, verify without creating restored files:

```sh
python3 restore.py --verify-only
```

To restore, choose a NEW working directory outside the active project:

```sh
python3 restore.py --output /absolute/restoration/historical-item-restore
```

The command verifies all hashes before writing. It creates a standard
historical-items.tar.gz and a files/ directory with the preserved repository
paths. It refuses an existing destination and never changes the active indexes.
The reconstructed tar.gz can also be inspected with standard tar tools. Do not
replace current shards with a historical version merely because it is present.
This archive preserves file contents, not the personal repository's Git history.

"""Capture or verify private local evidence before resuming interrupted work.

A checkpoint records hashes, not file bytes. It is not a backup, a build gate,
or proof of remote publication. Remote head/tree inputs must be checked by the
caller through the GitHub connector before invoking this offline helper.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof.storage import atomic_json, load_json
from tools import publication_manifest as manifest


def _private_file(root, target):
    target = Path(target).resolve()
    if target.is_relative_to(Path(root).resolve()):
        raise ValueError("Checkpoint metadata must stay outside the project root")
    return target


def _index(root, output):
    destination = manifest.output_directory(root, output)
    if destination.exists():
        if not (destination / "data/feed.json").is_file():
            raise ValueError("Existing build output is missing data/feed.json")
        return manifest.prepare_index(root, output=output)["files"]
    # Reuse the publication inventory and readers without requiring a build.
    entries = []
    for path, target, allowed in manifest.source_paths(root):
        content = manifest._read_file(root, path, allowed)
        entries.append({"path": target,
                        "mode": "100644", "type": "blob",
                        "sha": manifest.git_blob_sha(content), "bytes": len(content)})
    return entries


def _json_evidence(root, path, target, files):
    content = manifest._read_file(root, path, manifest.SOURCE_SUFFIXES)
    entry = next((entry for entry in files if entry["path"] == target), None)
    if entry is None or entry["sha"] != manifest.git_blob_sha(content):
        raise ValueError(f"File changed while checkpointing: {target}")
    document = json.loads(content)
    if not isinstance(document, dict):
        raise ValueError(f"Expected a JSON object: {target}")
    return document, content


def _inspect(root, output):
    files = _index(root, output)
    state, _ = _json_evidence(root, root / "data/state.json",
                             manifest.PROJECT_PREFIX + "data/state.json", files)
    items, runs, receipts = state.get("items"), state.get("runs"), state.get("publications")
    if not isinstance(items, dict) or not isinstance(runs, list) or not isinstance(receipts, list):
        raise ValueError("State must contain items, runs, and publications with their established types")
    state_summary = {"item_count": len(items), "run_count": len(runs),
                     "updated_at": state.get("updated_at"),
                     "recorded_receipt_count": len(receipts),
                     "last_recorded_receipt": receipts[-1] if receipts else None}
    build = {"artifact_present": False}
    destination = manifest.output_directory(root, output)
    if destination.exists():
        feed, raw = _json_evidence(root, destination / "data/feed.json",
                                  manifest.PUBLIC_PREFIX + "data/feed.json", files)
        if not isinstance(feed.get("items"), list):
            raise ValueError("Build feed must contain an items array")
        tide = feed.get("tide", {})
        if not isinstance(tide, dict) or not isinstance(tide.get("item_ids", []), list):
            raise ValueError("Build feed Tide must be an object with an item_ids array")
        build = {"artifact_present": True, "feed_sha256": hashlib.sha256(raw).hexdigest(),
                 "item_count": len(feed["items"]), "tide_collection_id": tide.get("collection_id"),
                 "tide_item_count": len(tide.get("item_ids", []))}
    if _index(root, output) != files:
        raise ValueError("Project changed while checkpointing; capture a stable snapshot")
    return files, state_summary, build


def capture(root, base_tree, remote_head, target, output="dist"):
    root = Path(root).resolve()
    target = _private_file(root, target)
    tree_sha, _ = manifest._base_tree(base_tree)
    head = manifest._sha(remote_head)
    files, state, build = _inspect(root, output)
    checkpoint = {
        "schema_version": 1, "kind": "local_work_checkpoint",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "origin_root": str(root), "output": output,
        "base": {"head": head, "tree_sha": tree_sha, "verification": "caller_supplied"},
        "files": files, "state": state, "build": build,
        "assurances": {"backup_created": False, "remote_verified_by_helper": False,
                       "build_validated_by_helper": False, "live_verified_by_helper": False},
    }
    atomic_json(target, checkpoint)
    return checkpoint


def verify(root, base_tree, remote_head, target, output="dist"):
    root = Path(root).resolve()
    checkpoint = load_json(_private_file(root, target))
    if (not isinstance(checkpoint, dict) or checkpoint.get("schema_version") != 1
            or checkpoint.get("kind") != "local_work_checkpoint"):
        raise ValueError("Unsupported checkpoint document")
    tree_sha, _ = manifest._base_tree(base_tree)
    head = manifest._sha(remote_head)
    base = checkpoint.get("base")
    if not isinstance(base, dict):
        raise ValueError("Checkpoint has no base identity")
    base_matches = (manifest._sha(base.get("head")) == head
                    and manifest._sha(base.get("tree_sha")) == tree_sha)
    saved = checkpoint.get("files")
    if not isinstance(saved, list) or not saved:
        raise ValueError("Checkpoint has no file inventory")
    expected = {}
    for entry in saved:
        if not isinstance(entry, dict):
            raise ValueError("Invalid checkpoint file entry")
        path = manifest._repo_path(entry.get("path"))
        if (not manifest._owned(path) or path in expected or entry.get("type") != "blob"
                or entry.get("mode") != "100644" or type(entry.get("bytes")) is not int
                or entry["bytes"] < 0):
            raise ValueError(f"Invalid or duplicate checkpoint path: {path}")
        manifest._sha(entry.get("sha"))
        expected[path] = entry
    files, state, build = _inspect(root, output)
    actual = {entry["path"]: entry for entry in files}
    missing = sorted(expected.keys() - actual.keys())
    added = sorted(actual.keys() - expected.keys())
    changed = sorted(path for path in expected.keys() & actual.keys()
                     if any(expected[path][key] != actual[path][key] for key in ("sha", "bytes", "mode", "type")))
    metadata_matches = (checkpoint.get("output") == output and checkpoint.get("state") == state
                        and checkpoint.get("build") == build)
    return {"valid": base_matches and metadata_matches and not (missing or added or changed),
            "base_matches": base_matches, "metadata_matches": metadata_matches,
            "missing": missing, "added": added, "changed": changed,
            "file_count": len(files), "backup_created": False,
            "live_verified_by_helper": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--base-tree", type=Path, required=True)
    parser.add_argument("--remote-head", required=True)
    parser.add_argument("--output", default="dist")
    parser.add_argument("--mode", choices=("capture", "verify"), required=True)
    parser.add_argument("--file", type=Path, required=True, help="Private checkpoint path outside the project")
    args = parser.parse_args()
    try:
        if args.mode == "capture" and args.file.resolve() == args.base_tree.resolve():
            raise ValueError("Checkpoint output cannot replace its base-tree input")
        base_tree = load_json(args.base_tree)
        if args.mode == "capture":
            result = capture(args.root, base_tree, args.remote_head, args.file, args.output)
            result = {"checkpoint": str(args.file.resolve()), "files": len(result["files"]),
                      "state": result["state"], "build": result["build"], "assurances": result["assurances"]}
        else:
            result = verify(args.root, base_tree, args.remote_head, args.file, args.output)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(1, f"Checkpoint rejected: {exc}\n")
    json.dump({"mode": args.mode, **result}, sys.stdout, ensure_ascii=True)
    sys.stdout.write("\n")
    if args.mode == "verify" and not result["valid"]:
        parser.exit(2)


if __name__ == "__main__":
    main()

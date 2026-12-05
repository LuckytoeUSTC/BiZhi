"""Freeze bounded GitHub tree requests from a caller-verified private snapshot."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof.layout import output_directory
from bizhiproof.state_shards import _safe_path
from tools import publication_manifest as publication


def encoded(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def prepare_transport(root, base_tree, snapshot, staging, output="dist",
                      max_request_bytes=350000, delete_paths=()):
    root, staging = _safe_path(root), _safe_path(staging)
    if staging.is_relative_to(root) or root.is_relative_to(staging) or staging.exists():
        raise ValueError("Use a new staging directory outside the project; existing checkpoints are preserved")
    if (snapshot.get("repository_full_name") != "LuckytoeUSTC/BiZhi"
            or str(snapshot.get("repository_id")) != "1482265102"
            or snapshot.get("private") is not True
            or any(not isinstance(snapshot.get(key), str)
                   or not re.fullmatch(r"[0-9a-f]{40}", snapshot[key]) for key in ("head", "tree"))
            or snapshot["tree"] != base_tree.get("sha")):
        raise ValueError("Supply exact caller-verified private repository identity, head, and actual tree")
    if not isinstance(max_request_bytes, int) or isinstance(max_request_bytes, bool) or max_request_bytes < 512:
        raise ValueError("Request byte limit must be an integer of at least 512")
    destination = output_directory(root, output)
    generation = publication._generation(root, destination)
    plan = publication.prepare_plan(root, base_tree, output=output, delete_paths=delete_paths)
    repository = snapshot["repository_full_name"]
    final = {"repository_full_name": repository, "base_tree_sha": snapshot["tree"],
             "tree_elements": plan["tree_elements"]}
    if len(encoded(final)) > max_request_bytes:
        raise ValueError("Final SHA-only tree request exceeds the configured byte limit")
    staging.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=".bizhi-transport-", dir=staging.parent))
    inventory, batches = [], []

    def save(relative, value):
        raw = encoded(value)
        path = temporary / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        row = {"path": relative, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        inventory.append(row)
        return row

    try:
        pending = []
        for blob in plan["blobs"]:
            target, offset, chunks = blob["paths"][0], 0, []
            while True:
                part = publication.read_content(root, target, blob["sha"], output=output, offset=offset)
                chunks.append(part["content"])
                offset = part["next_offset"]
                if part["eof"]:
                    break
            content = "".join(chunks)
            if publication.git_blob_sha(content.encode("ascii")) != blob["sha"] or len(content) != blob["bytes"]:
                raise ValueError("Source bytes changed while freezing transport content")
            entry = {"path": target, "mode": "100644", "type": "blob", "content": content}
            one = {"repository_full_name": repository, "tree_elements": [entry]}
            if len(encoded(one)) > max_request_bytes:
                raise ValueError(f"One blob exceeds the request byte limit: {target}")
            request = {"repository_full_name": repository, "tree_elements": pending + [entry]}
            if pending and len(encoded(request)) > max_request_bytes:
                batches.append(save(f"batches/{len(batches):03d}.json",
                                    {"repository_full_name": repository, "tree_elements": pending}))
                pending = []
            pending.append(entry)
        if pending:
            batches.append(save(f"batches/{len(batches):03d}.json",
                                {"repository_full_name": repository, "tree_elements": pending}))
        if generation != publication._generation(root, destination):
            raise ValueError("Project generation changed while preparing transport; retry a fresh snapshot")
        save("final-tree.json", final)
        save("plan.json", plan)
        proof = {key: snapshot[key] for key in ("repository_full_name", "repository_id", "private", "head", "tree")}
        summary = {"format": "bizhi-frozen-transport-v1", "snapshot": proof,
                   "snapshot_verification": "caller_verified", "network_actions": False,
                   "staging": str(staging), "batch_count": len(batches),
                   "upload_blobs": len(plan["blobs"]), "max_request_bytes": max_request_bytes,
                   "noop": plan["summary"]["noop"], "expected_head": snapshot["head"],
                   "maintenance_deleted_files": plan["summary"]["maintenance_deleted_files"],
                   "missing_restore_candidates": plan["summary"]["missing_restore_candidates"],
                   "plan_summary": plan["summary"], "inventory": inventory}
        summary["inventory_sha256"] = hashlib.sha256(encoded(inventory)).hexdigest()
        (temporary / "checkpoint.json").write_bytes(encoded(summary))
        os.rename(temporary, staging)
        return {key: value for key, value in summary.items() if key != "inventory"}
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--output", default="dist")
    parser.add_argument("--base-tree", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--staging", type=Path, required=True)
    parser.add_argument("--max-request-bytes", type=int, default=350000)
    parser.add_argument("--delete-path", action="append", default=[])
    args = parser.parse_args()
    try:
        result = prepare_transport(args.root, json.loads(args.base_tree.read_bytes()),
                                   json.loads(args.snapshot.read_bytes()), args.staging,
                                   args.output, args.max_request_bytes, args.delete_path)
    except (OSError, ValueError, UnicodeError) as error:
        parser.exit(1, f"Transport preparation rejected: {error}\n")
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()

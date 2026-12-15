"""Freeze bounded GitHub tree requests from a caller-verified public main snapshot."""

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

from bizhiproof.deployment import REPOSITORY, REPOSITORY_ID, REPOSITORY_PRIVATE, SOURCE_BRANCH
from bizhiproof.layout import output_directory
from bizhiproof.state_shards import _safe_path
from tools import publication_manifest as publication


def encoded(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


MAIN_REQUEST_CAP = 2500000
MAIN_BATCH_TARGET = 18000


def prepare_transport(root, base_tree, snapshot, staging, output="dist",
                      max_request_bytes=MAIN_REQUEST_CAP, delete_paths=()):
    root, staging = _safe_path(root), _safe_path(staging)
    if staging.is_relative_to(root) or root.is_relative_to(staging) or staging.exists():
        raise ValueError("Use a new staging directory outside the project; existing checkpoints are preserved")
    if (not isinstance(snapshot, dict) or snapshot.get("repository_full_name") != REPOSITORY
            or type(snapshot.get("repository_id")) is not int or snapshot["repository_id"] != REPOSITORY_ID
            or snapshot.get("private") is not REPOSITORY_PRIVATE or snapshot.get("branch") != SOURCE_BRANCH
            or any(not isinstance(snapshot.get(key), str)
                   or not re.fullmatch(r"[0-9a-f]{40}", snapshot[key]) for key in ("head", "tree"))
            or snapshot["tree"] != base_tree.get("sha")):
        raise ValueError("Supply exact caller-verified public main repository identity, head, and actual tree")
    if not isinstance(max_request_bytes, int) or isinstance(max_request_bytes, bool) or max_request_bytes < 512:
        raise ValueError("Request byte limit must be an integer of at least 512")
    destination = output_directory(root, output)
    generation = publication._generation(root, destination)
    plan = publication.prepare_plan(root, base_tree, output=output, delete_paths=delete_paths)

    def read_blob(blob):
        target, offset, chunks = blob["paths"][0], 0, []
        while True:
            part = publication.read_content(root, target, blob["sha"], output=output, offset=offset)
            chunks.append(part["content"])
            offset = part["next_offset"]
            if part["eof"]:
                return "".join(chunks)

    def verify_generation():
        if generation != publication._generation(root, destination):
            raise ValueError("Project generation changed while preparing transport; retry a fresh snapshot")

    return _freeze_transport(plan, snapshot, staging, max_request_bytes, read_blob, verify_generation,
                             batch_target_bytes=min(MAIN_BATCH_TARGET, max_request_bytes))


def _freeze_transport(plan, snapshot, staging, max_request_bytes, read_blob, verify_generation,
                      extra_artifacts=None, transport_format="bizhi-frozen-transport-v1",
                      batch_target_bytes=None):
    """Freeze an already validated plan; each entry point owns destination checks."""
    staging = _safe_path(staging)
    if staging.exists():
        raise ValueError("Existing transport checkpoints are preserved")
    repository = snapshot["repository_full_name"]
    target_bytes = max_request_bytes if batch_target_bytes is None else batch_target_bytes
    if type(target_bytes) is not int or not 512 <= target_bytes <= max_request_bytes:
        raise ValueError("Batch target must fit the serialized request limit")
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
            target = blob["paths"][0]
            content = read_blob(blob)
            if publication.git_blob_sha(content.encode("ascii")) != blob["sha"] or len(content) != blob["bytes"]:
                raise ValueError("Source bytes changed while freezing transport content")
            entry = {"path": target, "mode": "100644", "type": "blob", "content": content}
            one = {"repository_full_name": repository, "tree_elements": [entry]}
            if len(encoded(one)) > max_request_bytes:
                raise ValueError(f"One blob exceeds the request byte limit: {target}")
            request = {"repository_full_name": repository, "tree_elements": pending + [entry]}
            if pending and len(encoded(request)) > target_bytes:
                batches.append(save(f"batches/{len(batches):03d}.json",
                                    {"repository_full_name": repository, "tree_elements": pending}))
                pending = []
            pending.append(entry)
        if pending:
            batches.append(save(f"batches/{len(batches):03d}.json",
                                {"repository_full_name": repository, "tree_elements": pending}))
        verify_generation()
        save("final-tree.json", final)
        save("plan.json", plan)
        for relative, value in (extra_artifacts or {}).items():
            if relative not in {"expected-files.json"}:
                raise ValueError("Unexpected frozen transport artifact")
            save(relative, value)
        proof = {key: snapshot[key] for key in ("repository_full_name", "repository_id", "private", "head", "tree")}
        if "branch" in snapshot:
            proof["branch"] = snapshot["branch"]
        summary = {"format": transport_format, "snapshot": proof,
                   "snapshot_verification": "caller_verified", "network_actions": False,
                   "staging": str(staging), "batch_count": len(batches),
                   "upload_blobs": len(plan["blobs"]), "max_request_bytes": max_request_bytes,
                   "batch_target_bytes": target_bytes,
                   "noop": plan["summary"]["noop"], "expected_head": snapshot["head"],
                   "maintenance_deleted_files": plan["summary"].get("maintenance_deleted_files", 0),
                   "missing_restore_candidates": plan["summary"].get("missing_restore_candidates", 0),
                   "plan_summary": plan["summary"], "inventory": inventory}
        summary["inventory_sha256"] = hashlib.sha256(encoded(inventory)).hexdigest()
        (temporary / "checkpoint.json").write_bytes(encoded(summary))
        if staging.exists():
            raise ValueError("Existing transport checkpoints are preserved")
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
    parser.add_argument("--max-request-bytes", type=int, default=MAIN_REQUEST_CAP)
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

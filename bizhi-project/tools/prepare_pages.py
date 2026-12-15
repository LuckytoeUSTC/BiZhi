"""Freeze only reader files for public BiZhi gh-pages at its root."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof.cli import read_sources, read_state
from bizhiproof.deployment import (PAGES_BRANCH, PAGES_PREFIX as PREFIX, READER_URL,
                                  REPOSITORY, REPOSITORY_ID, REPOSITORY_PRIVATE, require_reader_configuration)
from bizhiproof.layout import output_directory
from bizhiproof.model import public_feed
from bizhiproof.state_shards import _safe_path
from bizhiproof.storage import StateLock
from tools import publication_manifest as publication
from bizhiproof.public_bundle import validated_reader
from tools.prepare_transport import _freeze_transport


def _snapshot(value, base_tree):
    if (not isinstance(value, dict) or value.get("repository_full_name") != REPOSITORY
            or type(value.get("repository_id")) is not int or value["repository_id"] != REPOSITORY_ID
            or value.get("private") is not REPOSITORY_PRIVATE or value.get("branch") != PAGES_BRANCH
            or value.get("prefix", PREFIX) != PREFIX or value.get("path_prefix", PREFIX) != PREFIX):
        raise ValueError("Supply the exact caller-verified public BiZhi repository, gh-pages branch, and root prefix")
    head = publication._sha(value.get("head"))
    tree = publication._sha(value.get("tree", value.get("tree_sha")))
    if (tree != base_tree.get("sha")
            or ("tree_sha" in value and publication._sha(value["tree_sha"]) != tree)):
        raise ValueError("Pages snapshot must bind the exact complete base tree")
    return {"repository_full_name": REPOSITORY, "repository_id": REPOSITORY_ID,
            "private": REPOSITORY_PRIVATE, "branch": PAGES_BRANCH, "head": head, "tree": tree}


def _plan(files, remote, tree_sha, feed_sha256, verified_main_shas=()):
    wanted = {entry["path"]: entry for entry in files}
    changed = []
    for entry in files:
        target = entry["path"]
        if (not target or target.startswith("/") or target.startswith("bizhi-project/")
                or target.startswith("bizhi/") or ".." in target.split("/")):
            raise ValueError("Public asset escaped the independent reader root")
        prior = remote.get(target)
        if prior and (prior["type"] != "blob" or prior["mode"] not in {"100644", "100755"}):
            raise ValueError("Pages asset conflicts with a directory, submodule, or symlink")
        parts = target.split("/")
        for length in range(1, len(parts)):
            parent = remote.get("/".join(parts[:length]))
            if parent and parent["type"] != "tree":
                raise ValueError("Pages asset parent is not a directory")
        if prior is None or any(entry[key] != prior[key] for key in ("sha", "mode", "type")):
            changed.append(entry)
    deletions = []
    for target, prior in sorted(remote.items()):
        if not target.startswith(PREFIX) or target in wanted or prior["type"] == "tree":
            continue
        if prior["type"] != "blob" or prior["mode"] not in {"100644", "100755"}:
            raise ValueError("Unexpected symlink or submodule under the owned Pages prefix")
        deletions.append({"path": target, "mode": prior["mode"], "type": "blob",
                          "expected_sha": prior["sha"], "reason": "obsolete_public_asset"})
    elements = [{key: entry[key] for key in ("path", "mode", "type", "sha")} for entry in changed]
    elements += [{"path": row["path"], "mode": row["mode"], "type": "blob", "sha": None} for row in deletions]
    elements.sort(key=lambda entry: entry["path"])
    existing = {row["sha"] for row in remote.values() if row["type"] == "blob"}
    existing.update(verified_main_shas)
    uploads = {}
    for entry in changed:
        if entry["sha"] not in existing:
            row = uploads.setdefault(entry["sha"], {"sha": entry["sha"], "bytes": entry["bytes"], "paths": []})
            row["paths"].append(entry["path"])
    preserved = [row for path, row in sorted(remote.items()) if not path.startswith(PREFIX) and row["type"] != "tree"]
    summary = {"files": len(files), "bytes": sum(row["bytes"] for row in files),
               "changed_files": len(changed), "unchanged_files": len(files) - len(changed),
               "deleted_files": len(deletions), "upload_blobs": len(uploads),
               "upload_bytes": sum(row["bytes"] for row in uploads.values()),
               "preserved_outside_prefix": len(preserved), "prefix": PREFIX,
               "branch": PAGES_BRANCH, "audience": "public",
               "canonical_data_in_reader": False, "canonical_repository_public": True,
               "reader_url": READER_URL, "feed_sha256": feed_sha256, "noop": not elements}
    expected = preserved + [{key: row[key] for key in ("path", "mode", "type", "sha")} for row in files]
    return {"mode": "public_pages_plan", "base_tree_sha": tree_sha, "summary": summary,
            "tree_elements": elements, "blobs": sorted(uploads.values(), key=lambda row: row["paths"][0]),
            "deletions": deletions}, sorted(expected, key=lambda row: row["path"])


def prepare_pages(root, base_tree, snapshot, staging, expected_feed_sha256,
                  output="dist", max_request_bytes=350000,
                  main_snapshot=None, main_tree=None):
    root, staging = _safe_path(root), _safe_path(staging)
    if staging.is_relative_to(root) or root.is_relative_to(staging) or staging.exists():
        raise ValueError("Use a new staging directory outside the project; existing checkpoints are preserved")
    if (type(max_request_bytes) is not int or not 512 <= max_request_bytes <= 500000
            or not isinstance(expected_feed_sha256, str)
            or not re.fullmatch(r"[0-9a-f]{64}", expected_feed_sha256)):
        raise ValueError("Require an exact feed SHA-256 and a serialized request limit between 512 and 500000 bytes")
    tree_sha, remote = publication._base_tree(base_tree)
    supplied = _snapshot(snapshot, base_tree)
    main_shas = set()
    if main_snapshot is not None or main_tree is not None:
        if not isinstance(main_snapshot, dict) or not isinstance(main_tree, dict):
            raise ValueError("Both caller-verified main snapshot and full tree are required")
        if (main_snapshot.get("repository_full_name") != REPOSITORY
                or type(main_snapshot.get("repository_id")) is not int
                or main_snapshot["repository_id"] != REPOSITORY_ID
                or main_snapshot.get("private") is not REPOSITORY_PRIVATE
                or main_snapshot.get("branch") != "main"):
            raise ValueError("Main blob reuse requires the same verified public repository and main branch")
        publication._sha(main_snapshot.get("head"))
        main_tree_sha, main_remote = publication._base_tree(main_tree)
        if publication._sha(main_snapshot.get("tree", main_snapshot.get("tree_sha"))) != main_tree_sha:
            raise ValueError("Main snapshot does not bind the supplied complete tree")
        main_shas = {row["sha"] for row in main_remote.values() if row["type"] == "blob"}
    source = output_directory(root, output)
    with StateLock(root):
        require_reader_configuration(root)
        generation = publication._generation(root, source)
        feed_bytes, full_feed, allowed = validated_reader(source, expected_feed_sha256)
        if full_feed != public_feed(read_state(root), read_sources(root)):
            raise ValueError("Reader differs from the current canonical public projection; source or stale metadata is prohibited")
        contents, files = {}, []
        for relative in sorted(allowed):
            raw = publication._read_file(root, source / relative, publication.PUBLIC_SUFFIXES)
            if relative.startswith("data/items/") and hashlib.sha256(raw).hexdigest() != Path(relative).stem:
                raise ValueError("Public item changed while freezing its validated closure")
            if relative == "data/feed.json" and raw != feed_bytes:
                raise ValueError("Public index changed while freezing its validated closure")
            target = PREFIX + relative
            contents[target] = raw
            files.append({"path": target, "mode": "100644", "type": "blob",
                          "sha": publication.git_blob_sha(raw), "bytes": len(raw)})
        contents[".nojekyll"] = b""
        files.append({"path": ".nojekyll", "mode": "100644", "type": "blob",
                      "sha": publication.git_blob_sha(b""), "bytes": 0})
        if main_shas:
            plan, expected = _plan(files, remote, tree_sha, expected_feed_sha256, main_shas)
        else:
            plan, expected = _plan(files, remote, tree_sha, expected_feed_sha256)

        def verify_generation():
            require_reader_configuration(root)
            if generation != publication._generation(root, source):
                raise ValueError("Reader generation changed during Pages preparation")
            for relative in sorted(allowed):
                if publication._read_file(root, source / relative, publication.PUBLIC_SUFFIXES) != contents[PREFIX + relative]:
                    raise ValueError("Reader asset changed during Pages preparation")
            if validated_reader(source, expected_feed_sha256)[2] != allowed:
                raise ValueError("Reader closure changed during Pages preparation")

        return _freeze_transport(plan, supplied, staging, max_request_bytes,
                                 lambda blob: contents[blob["paths"][0]].decode("ascii"), verify_generation,
                                 extra_artifacts={"expected-files.json": expected},
                                 transport_format="bizhi-frozen-pages-transport-v1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--output", default="dist")
    parser.add_argument("--base-tree", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--staging", type=Path, required=True)
    parser.add_argument("--expect-feed-sha256", required=True)
    parser.add_argument("--max-request-bytes", type=int, default=350000)
    parser.add_argument("--verified-main-snapshot", type=Path)
    parser.add_argument("--verified-main-tree", type=Path)
    args = parser.parse_args()
    try:
        result = prepare_pages(args.root, json.loads(args.base_tree.read_bytes()),
                               json.loads(args.snapshot.read_bytes()), args.staging,
                               args.expect_feed_sha256, args.output, args.max_request_bytes,
                               json.loads(args.verified_main_snapshot.read_bytes()) if args.verified_main_snapshot else None,
                               json.loads(args.verified_main_tree.read_bytes()) if args.verified_main_tree else None)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Pages preparation rejected: {error}\n")
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()

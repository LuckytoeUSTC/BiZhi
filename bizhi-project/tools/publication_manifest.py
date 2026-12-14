"""Index, compare, and read text-only assets for the existing Pages repository."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof.deployment import REPOSITORY, REPOSITORY_ID, SOURCE_BRANCH
from bizhiproof.layout import ROOT_FILES, SOURCE_DIRS, output_directory
from bizhiproof.public_bundle import public_item_paths
from bizhiproof.storage import StateLock, state_item_paths


SOURCE_SUFFIXES = {".py", ".js", ".css", ".html", ".json", ".md"}
PUBLIC_SUFFIXES = {".js", ".css", ".html", ".json"}
PROJECT_PREFIX = "bizhi-project/"
PUBLIC_PREFIX = "bizhi/"
SHA_PATTERN = re.compile(r"[0-9a-fA-F]{40}\Z")
TREE_MODES = {"blob": {"100644", "100755", "120000"}, "tree": {"040000"}, "commit": {"160000"}}
DEFAULT_CONTENT_LIMIT = 256 * 1024
CANONICAL_ITEM = re.compile(r"bizhi-project/data/items/[0-9a-f]{64}\.json\Z")
PUBLIC_ITEM = re.compile(r"bizhi/data/items/[0-9a-f]{64}\.json\Z")
WORKFLOW_PLAN = re.compile(r"bizhi-project/data/workflow/runs/([A-Za-z0-9][A-Za-z0-9_-]{0,79})\.plan\.json\Z")
ARCHIVE_PROOF = re.compile(r"bizhi-project/data/maintenance/proofs/[0-9a-f]{64}\.json\Z")
METADATA_PAGE = re.compile(r"bizhi-project/data/maintenance/pages/(journal-records|journal-proofs|delete-candidates)/[0-9a-f]{64}\.json\Z")


def git_blob_sha(content):
    return hashlib.sha1(b"blob " + str(len(content)).encode("ascii") + b"\0" + content).hexdigest()


def _sha(value):
    if not isinstance(value, str) or not SHA_PATTERN.fullmatch(value):
        raise ValueError("Expected a 40-character Git object SHA")
    return value.lower()


def _repo_path(value):
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError("Expected a repository-relative POSIX path")
    if any(part in ("", ".", "..") for part in value.split("/")) or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"Unsafe repository path: {value!r}")
    return value


def _owned(value):
    return value.startswith((PROJECT_PREFIX, PUBLIC_PREFIX))


def _without_symlinks(root, path):
    relative = path.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Symlinks are prohibited in publication paths: {current}")


def _read_file(root, path, allowed):
    _without_symlinks(root, path)
    if not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")
    if allowed is not None and path.suffix not in allowed:
        raise ValueError(f"Unexpected publication file: {path}")
    content = path.read_bytes()
    content.decode("ascii")
    return content


def _walk_files(root, directory, excluded=()):
    _without_symlinks(root, directory)
    if not directory.exists():
        return
    for path in sorted(directory.iterdir()):
        if (path.name == "__pycache__" or path.name.startswith(".")
                or path.name.endswith((".tmp", ".lock")) or path in excluded):
            continue
        _without_symlinks(root, path)
        if path.is_dir():
            yield from _walk_files(root, path, excluded)
        else:
            yield path


def source_paths(root):
    """Enumerate current source assets without publishing unreferenced shards."""
    root = Path(root).resolve()
    _without_symlinks(root, root / "data/state.json")
    shards = state_item_paths(root / "data/state.json")
    from bizhiproof.maintenance import maintenance_metadata_paths
    maintenance_paths = maintenance_metadata_paths(root)
    for name in ROOT_FILES:
        yield root / name, PROJECT_PREFIX + name, None
    for name in SOURCE_DIRS:
        directory = root / name
        for path in _walk_files(root, directory, (root / "data/items",)):
            relative = path.relative_to(root).as_posix()
            if METADATA_PAGE.fullmatch(PROJECT_PREFIX + relative) and relative not in maintenance_paths:
                continue
            yield path, PROJECT_PREFIX + relative, SOURCE_SUFFIXES
    for path in sorted(shards):
        yield path, PROJECT_PREFIX + path.relative_to(root).as_posix(), SOURCE_SUFFIXES


def _paths(root, receipt_only, destination):
    if receipt_only:
        yield root / "data/state.json", PROJECT_PREFIX + "data/state.json", SOURCE_SUFFIXES
        return
    yield from source_paths(root)
    if not (destination / "index.html").is_file():
        raise ValueError("Build the selected --output directory before preparing a publication")
    feed_path = destination / "data/feed.json"
    _without_symlinks(root, feed_path)
    shards = public_item_paths(feed_path) if feed_path.exists() else []
    for path in _walk_files(root, destination, (destination / "data/items",)):
        yield path, PUBLIC_PREFIX + path.relative_to(destination).as_posix(), PUBLIC_SUFFIXES
    for path in sorted(shards):
        yield path, PUBLIC_PREFIX + path.relative_to(destination).as_posix(), PUBLIC_SUFFIXES


def _generation(root, destination):
    result = {}
    for name, path in (("state", root / "data/state.json"),
                       ("feed", destination / "data/feed.json"),
                       ("retention", root / "config/retention.json"),
                       ("maintenance", root / "data/maintenance/current.json"),
                       ("delete_candidates", root / "data/maintenance/remote-delete-candidates.json"),
                       ("workflow", root / "data/workflow/current.json")):
        if path.exists():
            raw = _read_file(root, path, SOURCE_SUFFIXES)
            info = path.stat()
            result[name] = (git_blob_sha(raw), info.st_dev, info.st_ino)
        else:
            result[name] = None
    if destination.exists():
        _without_symlinks(root, destination)
        info = destination.stat()
        result["output"] = (info.st_dev, info.st_ino)
    return result


def _collect(root, receipt_only=False, output="dist", inline=False):
    root = Path(root).resolve()
    with StateLock(root):
        return _collect_locked(root, receipt_only, output, inline)


def _collect_locked(root, receipt_only=False, output="dist", inline=False):
    root = Path(root).resolve()
    destination = output_directory(root, output)
    generation = _generation(root, destination)
    entries = []
    feed_sha256 = None
    for path, target, allowed in _paths(root, receipt_only, destination):
        _repo_path(target)
        content = _read_file(root, path, allowed)
        entry = {"path": target, "mode": "100644", "type": "blob", "sha": git_blob_sha(content), "bytes": len(content)}
        if inline:
            entry["content"] = content.decode("ascii")
        if target == PUBLIC_PREFIX + "data/feed.json":
            feed_sha256 = hashlib.sha256(content).hexdigest()
        entries.append(entry)

    targets = [entry["path"] for entry in entries]
    if len(targets) != len(set(targets)):
        raise ValueError("Duplicate publication paths")
    if any(not _owned(target) for target in targets):
        raise ValueError("Publication path escaped project prefixes")
    feed_path = destination / "data/feed.json"
    if receipt_only and feed_path.exists():
        feed_sha256 = hashlib.sha256(_read_file(root, feed_path, PUBLIC_SUFFIXES)).hexdigest()
    if generation != _generation(root, destination):
        raise ValueError("Publication generation changed during collection; retry from a fresh snapshot")
    by_path = {entry["path"]: entry for entry in entries}
    for name, target in (("state", PROJECT_PREFIX + "data/state.json"),
                         ("feed", PUBLIC_PREFIX + "data/feed.json")):
        if target in by_path and (generation[name] is None
                                  or by_path[target]["sha"] != generation[name][0]):
            raise ValueError("Publication index changed while reading its item closure")
    summary = {
        "files": len(entries),
        "bytes": sum(entry["bytes"] for entry in entries),
        "receipt_only": receipt_only,
        "feed_sha256": feed_sha256,
    }
    return entries, summary


def prepare(root, receipt_only=False, output="dist"):
    """Retain the original full-inline API for existing callers."""
    files, summary = _collect(root, receipt_only, output, inline=True)
    summary["paths"] = [entry["path"] for entry in files]
    entries = [{key: entry[key] for key in ("path", "mode", "type", "content")} for entry in files]
    return {"summary": summary, "tree_elements": entries}


def prepare_index(root, receipt_only=False, output="dist"):
    entries, summary = _collect(root, receipt_only, output)
    return {"mode": "index", "summary": summary, "files": entries}


def _base_tree(document):
    if not isinstance(document, dict) or document.get("truncated") is not False or document.get("recursive") is not True:
        raise ValueError("Base tree must record a complete recursive read: truncated=false, recursive=true")
    tree_sha = _sha(document.get("sha"))
    rows = document.get("tree")
    if not isinstance(rows, list):
        raise ValueError("Base tree requires a tree array")
    entries = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid base-tree entry")
        path = _repo_path(row.get("path"))
        kind, mode = row.get("type"), row.get("mode")
        if not isinstance(kind, str) or not isinstance(mode, str) or kind not in TREE_MODES or mode not in TREE_MODES[kind]:
            raise ValueError(f"Unsupported base-tree type or mode: {path}")
        if path in entries:
            raise ValueError(f"Duplicate base-tree path: {path}")
        entries[path] = {"path": path, "mode": mode, "type": kind, "sha": _sha(row.get("sha"))}
    return tree_sha, entries


def _retained_blob(target, expected, wanted, remote, modes=("100644",)):
    entry = wanted.get(target) or remote.get(target)
    if (not entry or entry["type"] != "blob" or entry["mode"] not in modes
            or entry["sha"] != _sha(expected)):
        raise ValueError("Maintenance proof requires an unchanged retained blob: " + target)
    return entry


def _proof_document(root, candidate, wanted, remote, cache):
    target = candidate.get("archive_proof_path")
    if not isinstance(target, str) or not ARCHIVE_PROOF.fullmatch(target):
        raise ValueError("Canonical deletion requires a scoped archive proof")
    expected = _sha(candidate.get("archive_proof_sha"))
    _retained_blob(target, expected, wanted, remote)
    if target not in cache:
        raw = _read_file(root, root / target[len(PROJECT_PREFIX):], SOURCE_SUFFIXES)
        if git_blob_sha(raw) != expected:
            raise ValueError("Archive proof changed after planning")
        proof = json.loads(raw)
        if (not isinstance(proof, dict) or proof.get("format") != "bizhi-storage-archive-proof-v1"
                or proof.get("verification") != "bytes_and_members_verified"
                or not isinstance(proof.get("archive_files"), list) or not proof["archive_files"]
                or not isinstance(proof.get("files"), list)):
            raise ValueError("Invalid lossless archive proof")
        archive_paths = set()
        for row in proof["archive_files"]:
            path = _repo_path(row.get("path"))
            if (path in archive_paths or not path.startswith(("archive/", PROJECT_PREFIX + "data/maintenance/archives/"))
                    or (not path.startswith("archive/") and not path.endswith(".json"))):
                raise ValueError("Unsafe or duplicate archive proof inventory")
            archive_paths.add(path)
            modes = ("100644", "100755") if path.startswith("archive/") else ("100644",)
            _retained_blob(path, row.get("sha"), wanted, remote, modes)
        members = {}
        for row in proof["files"]:
            path = _repo_path(row.get("path"))
            if (path in members or not (CANONICAL_ITEM.fullmatch(path) or PUBLIC_ITEM.fullmatch(path)
                                       or WORKFLOW_PLAN.fullmatch(path))
                    or type(row.get("bytes")) is not int or row["bytes"] < 0
                    or not re.fullmatch(r"[0-9a-f]{64}", str(row.get("sha256", "")))):
                raise ValueError("Invalid archive proof member")
            _sha(row.get("sha"))
            if (CANONICAL_ITEM.fullmatch(path) or PUBLIC_ITEM.fullmatch(path)) and Path(path).stem != row["sha256"]:
                raise ValueError("Archive member filename disagrees with its content digest")
            members[path] = row
        local_manifests = [path for path in archive_paths
                           if path.startswith(PROJECT_PREFIX + "data/maintenance/archives/") and path.endswith("/manifest.json")]
        if local_manifests:
            if len(local_manifests) != 1:
                raise ValueError("Archive proof must identify one complete local archive")
            from bizhiproof.maintenance import _inventory, _verify_archive
            directory = (root / local_manifests[0][len(PROJECT_PREFIX):]).parent
            prefix = PROJECT_PREFIX + directory.relative_to(root).as_posix()
            if _inventory(directory, prefix) != proof["archive_files"]:
                raise ValueError("Archive proof does not retain the complete encoded archive")
            _, verified = _verify_archive(directory)
            if {row["path"]: row for row in verified} != members:
                raise ValueError("Archive proof members differ from the verified archive")
        else:
            snapshot = proof.get("snapshot", {})
            # Saved visibility is historical evidence; current writes use separate route guards.
            if (not isinstance(snapshot, dict) or snapshot.get("repository_full_name") != REPOSITORY
                    or type(snapshot.get("repository_id")) is not int or snapshot["repository_id"] != REPOSITORY_ID
                    or type(snapshot.get("private")) is not bool or snapshot.get("branch") != SOURCE_BRANCH
                    or snapshot.get("verification") != "caller_verified"):
                raise ValueError("Existing external archives require verified source snapshot evidence")
            _sha(snapshot.get("head"))
            _sha(snapshot.get("tree_sha"))
            for path in archive_paths:
                _retained_blob(path, next(row["sha"] for row in proof["archive_files"] if row["path"] == path),
                               {}, remote, ("100644", "100755"))
        cache[target] = proof, members
    proof, members = cache[target]
    member = members.get(candidate["path"])
    if (not member or member["sha"] != candidate["expected_sha"]
            or member["bytes"] != candidate.get("bytes")):
        raise ValueError("Deletion is not an exact archived member")
    return proof, member


def _completed_plan_proof(root, candidate, proof, member, wanted, remote, config):
    run_id = WORKFLOW_PLAN.fullmatch(candidate["path"]).group(1)
    receipt_path = PROJECT_PREFIX + "data/workflow/runs/" + run_id + ".complete.json"
    if candidate.get("completion_receipt_path") != receipt_path:
        raise ValueError("Archived plan requires its retained completed checkpoint")
    _retained_blob(receipt_path, candidate.get("completion_receipt_sha"), wanted, remote)
    raw = _read_file(root, root / receipt_path[len(PROJECT_PREFIX):], SOURCE_SUFFIXES)
    if git_blob_sha(raw) != candidate["completion_receipt_sha"]:
        raise ValueError("Completed checkpoint changed after archival")
    receipt = json.loads(raw)
    from bizhiproof.maintenance import read_archived_member
    plan = json.loads(read_archived_member(root, proof, candidate["path"]))
    actions, receipts = plan.get("actions", []), receipt.get("receipts", {})
    if (receipt.get("format") != "bizhi-workflow-progress-v1" or receipt.get("status") != "complete"
            or receipt.get("in_flight") or receipt.get("blocker")
            or receipt.get("run_id") != run_id or plan.get("run_id") != run_id
            or receipt.get("workflow") != plan.get("workflow")
            or receipt.get("plan_ref") != {"path": candidate["path"][len(PROJECT_PREFIX):], "sha256": member["sha256"]}
            or not isinstance(actions, list) or not isinstance(receipts, dict)
            or any(not isinstance(row, dict) or not isinstance(row.get("id"), str) for row in actions)
            or len({row["id"] for row in actions}) != len(actions)
            or {row["id"] for row in actions} != set(receipts)
            or any(row.get("stage") not in {"acquisition", "build", "private_persistence", "delivery"} for row in actions)
            or any(receipts[row["id"]].get("result", {}).get("status") not in
                   ({"complete", "partial", "blocked", "skipped"} if row["stage"] == "acquisition"
                    else {"complete", "partial", "skipped"}) for row in actions)):
        raise ValueError("Archived plan does not match complete action evidence")
    from bizhiproof.maintenance import _time
    now = datetime.now(timezone.utc)
    complete = max([_time(receipt["updated_at"])] + [_time(row["recorded_at"]) for row in receipts.values()])
    if (_time(candidate.get("completed_at")) != complete
            or now - complete < timedelta(days=config["completed_plan_days"])
            or now - _time(candidate.get("first_unreferenced_at")) < timedelta(days=config["completed_plan_days"])):
        raise ValueError("Completed workflow plan has not passed both retention grace periods")


def _maintenance_deletions(root, wanted, remote, output):
    from bizhiproof.maintenance import _completion, _config, _workflow
    config = _config(root)
    selected, blocked, cache = {}, None, {}
    if not config["enabled"]:
        return selected, "retention_disabled"
    workflow, blocker = _workflow(root)
    if blocker:
        return selected, blocker
    current_plan = workflow.get("plan_ref", {}).get("path") if workflow else None
    directory = root / "data/workflow/runs"
    _without_symlinks(root, directory)
    if directory.exists():
        for path in directory.glob("*.plan.json"):
            _without_symlinks(root, path)
            relative = path.relative_to(root).as_posix()
            if relative == current_plan:
                continue
            if (not WORKFLOW_PLAN.fullmatch(PROJECT_PREFIX + relative)
                    or not _completion(root, path, datetime.now(timezone.utc), config)):
                return selected, "unproven_workflow_plan"
    manifest_path = root / "data/maintenance/remote-delete-candidates.json"
    if manifest_path.exists():
        from bizhiproof.maintenance import read_delete_candidates
        document = read_delete_candidates(root)
        candidates = document.get("candidates")
        if (document.get("format") != "bizhi-storage-delete-candidates-v1"
                or document.get("repository_full_name") != "LuckytoeUSTC/BiZhi"
                or document.get("repository_id") != 1482265102 or not isinstance(candidates, list)):
            raise ValueError("Maintenance candidates require the configured project repository")
        current = hashlib.sha256(_read_file(root, root / "data/state.json", SOURCE_SUFFIXES)).hexdigest()
        if document.get("state_index_sha256") != current:
            blocked = "candidate_state_index_changed; rerun maintenance before deleting archived canonical files"
            candidates = ()
        seen = set()
        for candidate in candidates:
            target = _repo_path(candidate.get("path"))
            if target in seen:
                raise ValueError("Duplicate maintenance deletion candidate")
            seen.add(target)
            canonical, public, workflow = CANONICAL_ITEM.fullmatch(target), PUBLIC_ITEM.fullmatch(target), WORKFLOW_PLAN.fullmatch(target)
            if not (canonical or public or workflow):
                raise ValueError("Maintenance deletion escaped immutable item and completed-plan paths")
            expected = _sha(candidate.get("expected_sha"))
            prior = remote.get(target)
            if not prior or target in wanted:
                continue
            if prior["type"] != "blob" or prior["mode"] != "100644" or prior["sha"] != expected:
                raise ValueError("Maintenance deletion base SHA changed: " + target)
            if public:
                if candidate.get("reason") != "obsolete_public_projection":
                    raise ValueError("Unexpected public deletion reason")
            else:
                proof, member = _proof_document(root, candidate, wanted, remote, cache)
                if workflow:
                    if candidate.get("reason") != "completed_workflow_archive":
                        raise ValueError("Workflow deletion lacks completed-plan archive evidence")
                    _completed_plan_proof(root, candidate, proof, member, wanted, remote, config)
                elif candidate.get("reason") != "unreferenced_archived":
                    raise ValueError("Unexpected canonical deletion reason")
            selected[target] = dict(candidate)
    # Rebuilt readers omit old shards locally, so derive their exact remote SHAs.
    for target, prior in remote.items():
        if PUBLIC_ITEM.fullmatch(target) and target not in wanted:
            if prior["type"] != "blob" or prior["mode"] != "100644":
                raise ValueError("Obsolete public shard is not an ordinary immutable blob")
            selected[target] = {"path": target, "expected_sha": prior["sha"],
                                "reason": "obsolete_public_projection", "archive_proof_path": None,
                                "archive_proof_sha": None}
    from bizhiproof.maintenance import maintenance_metadata_paths
    metadata = maintenance_metadata_paths(root)
    if {"data/maintenance/current.json", "data/maintenance/remote-delete-candidates.json"}.issubset(metadata):
        for target, prior in remote.items():
            if METADATA_PAGE.fullmatch(target) and target not in wanted:
                if prior["type"] != "blob" or prior["mode"] != "100644":
                    raise ValueError("Obsolete maintenance page is not an ordinary immutable blob")
                selected[target] = {"path": target, "expected_sha": prior["sha"],
                                    "reason": "obsolete_maintenance_page", "archive_proof_path": None,
                                    "archive_proof_sha": None}
    return selected, blocked


def prepare_plan(root, base_tree, receipt_only=False, output="dist", delete_paths=()):
    root = Path(root).resolve()
    with StateLock(root):
        return _prepare_plan_locked(root, base_tree, receipt_only, output, delete_paths)


def _prepare_plan_locked(root, base_tree, receipt_only=False, output="dist", delete_paths=()):
    generation = _generation(root, output_directory(root, output))
    tree_sha, remote = _base_tree(base_tree)
    if receipt_only and delete_paths:
        raise ValueError("Receipt-only plans cannot delete files")
    files, summary = _collect_locked(root, receipt_only, output)
    wanted = {entry["path"]: entry for entry in files}
    maintenance, maintenance_blocked = ({}, None) if receipt_only else _maintenance_deletions(root, wanted, remote, output)
    deletions = []
    for target in sorted(set(delete_paths) | set(maintenance)):
        _repo_path(target)
        if not _owned(target):
            raise ValueError(f"Deletion escaped project prefixes: {target}")
        if target in wanted:
            raise ValueError(f"Cannot delete a current publication file: {target}")
        prior = remote.get(target)
        if not prior or prior["type"] != "blob":
            raise ValueError(f"Deletion requires an existing blob: {target}")
        deletions.append({**prior, "sha": None})

    changed = []
    new_files = 0
    for entry in files:
        prior = remote.get(entry["path"])
        if prior and prior["type"] != "blob":
            raise ValueError(f"Cannot replace a remote directory or submodule: {entry['path']}")
        parts = entry["path"].split("/")
        for length in range(1, len(parts)):
            parent = remote.get("/".join(parts[:length]))
            if parent and parent["type"] != "tree":
                raise ValueError(f"Cannot replace a remote blob or submodule parent: {entry['path']}")
        if prior is None:
            new_files += 1
        if prior is None or any(entry[key] != prior[key] for key in ("sha", "mode", "type")):
            changed.append(entry)
    elements = [{key: entry[key] for key in ("path", "mode", "type", "sha")} for entry in changed] + deletions
    elements.sort(key=lambda entry: entry["path"])

    existing_shas = {entry["sha"] for entry in remote.values() if entry["type"] == "blob"}
    uploads = {}
    for entry in sorted(changed, key=lambda item: item["path"]):
        if entry["sha"] not in existing_shas:
            blob = uploads.setdefault(entry["sha"], {"sha": entry["sha"], "bytes": entry["bytes"], "paths": []})
            blob["paths"].append(entry["path"])
    blobs = sorted(uploads.values(), key=lambda entry: entry["paths"][0])
    removed = {entry["path"] for entry in deletions}
    obsolete = [] if receipt_only else [entry for path, entry in sorted(remote.items()) if _owned(path) and entry["type"] == "blob" and path not in wanted and path not in removed]
    missing_restore = [entry for entry in obsolete if CANONICAL_ITEM.fullmatch(entry["path"])
                       and not (root / entry["path"][len(PROJECT_PREFIX):]).exists()]
    summary.update({
        "changed_files": len(changed), "new_files": new_files,
        "unchanged_files": len(files) - len(changed),
        "changed_bytes": sum(entry["bytes"] for entry in changed),
        "upload_blobs": len(blobs), "upload_bytes": sum(entry["bytes"] for entry in blobs),
        "deleted_files": len(deletions), "obsolete_candidates": len(obsolete),
        "maintenance_deleted_files": len(maintenance), "maintenance_blocked_reason": maintenance_blocked,
        "missing_restore_candidates": len(missing_restore),
        "noop": not elements,
    })
    if generation != _generation(root, output_directory(root, output)):
        raise ValueError("Publication generation changed while proving maintenance deletions")
    return {"mode": "plan", "base_tree_sha": tree_sha, "summary": summary, "tree_elements": elements,
            "blobs": blobs, "obsolete_candidates": obsolete,
            "maintenance_deletions": [maintenance[path] for path in sorted(maintenance)],
            "missing_restore_candidates": missing_restore}


def maintenance_persistence_status(root, base_tree, supplied, output="dist"):
    """Compare durable maintenance evidence with a caller-verified tree, read-only."""
    from bizhiproof.handoff import snapshot
    supplied = dict(supplied)
    supplied.setdefault("tree_sha", supplied.get("tree"))
    identity = snapshot(supplied)
    if base_tree.get("sha") != identity["tree_sha"]:
        raise ValueError("Maintenance persistence comparison requires the verified snapshot's actual tree")
    plan = prepare_plan(root, base_tree, output=output)
    changes = [row for row in plan["tree_elements"]
               if row["path"].startswith((PROJECT_PREFIX + "data/maintenance/", PROJECT_PREFIX + "data/workflow/"))
               or row["sha"] is None]
    missing = plan["missing_restore_candidates"]
    return {"format": "bizhi-maintenance-persistence-v1", "private_persistence_required": bool(changes),
            "changed_evidence_files": sum(row["sha"] is not None for row in changes),
            "pending_deletions": sum(row["sha"] is None for row in changes),
            "base_head": identity["head"], "base_tree_sha": identity["tree_sha"],
            "missing_restore_candidates": len(missing), "missing_restore_sample": missing[:8],
            "missing_restore_next_offset": 8 if len(missing) > 8 else None,
            "blocked_reason": plan["summary"]["maintenance_blocked_reason"],
            "remote_verified_by_helper": False, "acknowledgment_written": False}


def read_content(root, target, expect_sha, receipt_only=False, output="dist", offset=0, limit=None):
    root = Path(root).resolve()
    with StateLock(root):
        destination = output_directory(root, output)
        generation = _generation(root, destination)
        result = _read_content_locked(root, target, expect_sha, receipt_only, output, offset, limit)
        if generation != _generation(root, destination):
            raise ValueError("Publication generation changed during content read; replan before uploading")
        return result


def _read_content_locked(root, target, expect_sha, receipt_only=False, output="dist", offset=0, limit=None):
    root = Path(root).resolve()
    destination = output_directory(root, output)
    _repo_path(target)
    if receipt_only and target != PROJECT_PREFIX + "data/state.json":
        raise ValueError("Receipt-only content is limited to data/state.json")
    if target.startswith(PROJECT_PREFIX):
        relative = target[len(PROJECT_PREFIX):]
        parts = relative.split("/")
        if relative in ROOT_FILES:
            allowed = None
        elif (parts[0] in SOURCE_DIRS and len(parts) > 1 and "__pycache__" not in parts
              and not any(part.startswith(".") for part in parts)
              and not parts[-1].endswith((".tmp", ".lock"))):
            allowed = SOURCE_SUFFIXES
        else:
            raise ValueError(f"Path is outside the source publication allowlist: {target}")
        path = root / relative
        if parts[:2] == ["data", "items"]:
            _without_symlinks(root, root / "data/state.json")
            _without_symlinks(root, path)
            if path not in state_item_paths(root / "data/state.json"):
                raise ValueError(f"Unreferenced canonical item shard: {target}")
        if METADATA_PAGE.fullmatch(target):
            from bizhiproof.maintenance import maintenance_metadata_paths
            if relative not in maintenance_metadata_paths(root):
                raise ValueError("Unreferenced maintenance metadata page: " + target)
    elif target.startswith(PUBLIC_PREFIX):
        relative = target[len(PUBLIC_PREFIX):]
        if (any(part.startswith(".") for part in relative.split("/"))
                or relative.endswith((".tmp", ".lock"))):
            raise ValueError("Runtime artifacts are outside the public allowlist")
        path = destination / relative
        if relative.split("/")[:2] == ["data", "items"]:
            _without_symlinks(root, destination / "data/feed.json")
            _without_symlinks(root, path)
            if path not in public_item_paths(destination / "data/feed.json"):
                raise ValueError(f"Unreferenced public item shard: {target}")
        allowed = PUBLIC_SUFFIXES
    else:
        raise ValueError(f"Content path escaped project prefixes: {target}")
    content = _read_file(root, path, allowed)
    digest = git_blob_sha(content)
    if digest != _sha(expect_sha):
        raise ValueError(f"Content changed after planning: {target}")
    if not isinstance(offset, int) or isinstance(offset, bool) or not 0 <= offset <= len(content):
        raise ValueError("Offset must be within the file's ASCII byte range")
    if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0):
        raise ValueError("Limit must be a positive ASCII byte count")
    effective_limit = DEFAULT_CONTENT_LIMIT if limit is None else limit
    chunk = content[offset:offset + effective_limit]
    next_offset = offset + len(chunk)
    return {"mode": "content", "path": target, "sha": digest, "bytes": len(content), "offset": offset,
            "returned_bytes": len(chunk), "next_offset": next_offset, "eof": next_offset == len(content), "content": chunk.decode("ascii")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", default="dist", help="The same output directory used by build")
    parser.add_argument("--mode", choices=("full", "index", "plan", "content"), default="full")
    parser.add_argument("--receipt-only", action="store_true")
    parser.add_argument("--base-tree", type=Path, help="Complete recursive Git tree snapshot, including recursive=true")
    parser.add_argument("--delete-path", action="append", default=[], help="Explicit repository-relative blob to delete in plan mode")
    parser.add_argument("--path", help="Repository-relative publication path to read in content mode")
    parser.add_argument("--expect-sha", help="Expected Git blob SHA from index or plan")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, help="Maximum ASCII bytes per content response; defaults to 262144")
    args = parser.parse_args()
    try:
        if args.mode != "plan" and (args.base_tree or args.delete_path):
            raise ValueError("--base-tree and --delete-path require plan mode")
        if args.mode != "content" and (args.path is not None or args.expect_sha is not None or args.offset != 0 or args.limit is not None):
            raise ValueError("--path, --expect-sha, --offset, and --limit require content mode")
        if args.mode == "plan":
            if not args.base_tree:
                raise ValueError("Plan mode requires --base-tree")
            document = json.loads(args.base_tree.read_text(encoding="utf-8"))
            result = prepare_plan(args.root, document, args.receipt_only, args.output, args.delete_path)
        elif args.mode == "content":
            if args.path is None or args.expect_sha is None:
                raise ValueError("Content mode requires --path and --expect-sha")
            result = read_content(args.root, args.path, args.expect_sha, args.receipt_only, args.output, args.offset, args.limit)
        elif args.mode == "index":
            result = prepare_index(args.root, args.receipt_only, args.output)
        else:
            result = prepare(args.root, args.receipt_only, args.output)
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"Publication manifest rejected: {error}\n")
    json.dump(result, sys.stdout, ensure_ascii=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()

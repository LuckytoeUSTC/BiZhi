"""Reference-based storage maintenance; no acquisition or remote operations."""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tarfile
import tempfile

from .deployment import REPOSITORY, REPOSITORY_ID, REPOSITORY_PRIVATE, SOURCE_BRANCH
from .public_bundle import public_item_paths
from .safety import ValidationError
from .state_shards import _fsync_directory, _read_bytes, _safe_path, state_item_paths
from .storage import StateLock, atomic_json


JOURNAL = "data/maintenance/current.json"
DELETE_MANIFEST = "data/maintenance/remote-delete-candidates.json"
ARCHIVE_FORMAT = "bizhiproof-historical-items-tar-gzip-parts-v1"
PROOF_FORMAT = "bizhi-storage-archive-proof-v1"
ITEM = re.compile(r"(bizhi-project|bizhi)/data/items/([0-9a-f]{64})\.json\Z")
PLAN = re.compile(r"bizhi-project/data/workflow/runs/([A-Za-z0-9][A-Za-z0-9_-]{0,79})\.plan\.json\Z")
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
DEFAULTS = {
    "format": "bizhi-storage-retention-v1", "enabled": True,
    "grace_days": 30, "completed_plan_days": 30, "public_history": "latest_only",
    "max_deletions_per_run": 256, "max_archive_raw_bytes_per_run": 33554432,
    "archive_part_raw_bytes": 170000, "archive_part_file_bytes": 240000,
}
PAGE_KINDS = {"journal-records", "journal-proofs", "delete-candidates"}
PAGE_PATTERN = re.compile(r"data/maintenance/pages/(journal-records|journal-proofs|delete-candidates)/[0-9a-f]{64}\.json\Z")


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _git(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _bytes(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("ascii")


def _json(path):
    try:
        return json.loads(_read_bytes(path))
    except (ValueError, UnicodeError) as exc:
        raise ValidationError("Invalid maintenance JSON: " + str(path)) from exc


def _time(value):
    if value is None:
        return datetime.now(timezone.utc)
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValidationError("Maintenance time must be ISO-8601") from exc
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValidationError("Maintenance time requires a timezone")
    return value.astimezone(timezone.utc)


def _stamp(value):
    return value.isoformat(timespec="seconds")


def _path(root, relative):
    if (not isinstance(relative, str) or not relative or "\\" in relative
            or any(x in {"", ".", ".."} for x in relative.split("/"))):
        raise ValidationError("Unsafe maintenance-relative path")
    return _safe_path(Path(root) / relative)


def _write(root, relative, value):
    path = _path(root, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    _safe_path(path)
    if path.exists() and _json(path) == value:
        return False
    atomic_json(path, value)
    return True


def _serialized(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")


def _write_pages(root, kind, rows):
    if kind not in PAGE_KINDS:
        raise ValidationError("Unknown maintenance page kind")
    pages, batch = [], []
    def finish(values):
        value = {"format": "bizhi-storage-" + kind + "-page-v1", "rows": values}
        raw_size = len(_serialized(value))
        if raw_size >= 240000:
            raise ValidationError("Maintenance record exceeds the bounded page size")
        relative = "data/maintenance/pages/" + kind + "/" + _sha(_bytes(value)) + ".json"
        _write(root, relative, value)
        raw = _read_bytes(_path(root, relative))
        pages.append({**_entry(relative, raw), "count": len(values)})
    for row in rows:
        proposed = batch + [row]
        if batch and (len(proposed) > 128 or len(_serialized({"format": "bizhi-storage-" + kind + "-page-v1", "rows": proposed})) >= 230000):
            finish(batch)
            batch = []
        batch.append(row)
    if batch:
        finish(batch)
    return pages


def _read_pages(root, kind, references):
    if not isinstance(references, list):
        raise ValidationError("Invalid maintenance page references")
    rows, seen = [], set()
    for reference in references:
        path = reference.get("path", "")
        if not PAGE_PATTERN.fullmatch(path) or path.split("/")[3] != kind or path in seen:
            raise ValidationError("Unsafe or duplicate maintenance page reference")
        raw = _read_bytes(_path(root, path))
        if len(raw) >= 240000 or _entry(path, raw) != {key: reference.get(key) for key in ("path", "bytes", "sha", "sha256")}:
            raise ValidationError("Maintenance page hash mismatch")
        value = json.loads(raw)
        if (value.get("format") != "bizhi-storage-" + kind + "-page-v1"
                or not isinstance(value.get("rows"), list) or len(value["rows"]) > 128
                or len(value["rows"]) != reference.get("count")
                or Path(path).stem != _sha(_bytes(value))):
            raise ValidationError("Invalid maintenance page envelope")
        seen.add(path)
        rows.extend(value["rows"])
    return rows


def _save_journal(root, journal):
    value = {key: entry for key, entry in journal.items() if key not in {"records", "proofs"}}
    value["record_pages"] = _write_pages(root, "journal-records", [journal["records"][key] for key in sorted(journal["records"])])
    value["proof_pages"] = _write_pages(root, "journal-proofs", [{"path": key, "sha": journal["proofs"][key]} for key in sorted(journal["proofs"])])
    if len(_serialized(value)) >= 240000:
        raise ValidationError("Maintenance root reached its reference budget; preserve records and stop")
    return _write(root, JOURNAL, value)


def _config(root):
    path = _path(root, "config/retention.json")
    value = dict(DEFAULTS)
    if path.exists():
        supplied = _json(path)
        if not isinstance(supplied, dict) or set(supplied) - set(DEFAULTS):
            raise ValidationError("Unknown storage-retention configuration")
        value.update(supplied)
    if (value["format"] != DEFAULTS["format"] or type(value["enabled"]) is not bool
            or value["public_history"] != "latest_only"):
        raise ValidationError("Unsupported storage-retention configuration")
    limits = {"grace_days": (30, 36500), "completed_plan_days": (30, 36500),
              "max_deletions_per_run": (1, 256),
              "max_archive_raw_bytes_per_run": (1, 33554432),
              "archive_part_raw_bytes": (1024, 170000),
              "archive_part_file_bytes": (2048, 240000)}
    for key, (minimum, maximum) in limits.items():
        if type(value[key]) is not int or not minimum <= value[key] <= maximum:
            raise ValidationError("Invalid storage-retention bound: " + key)
    return value


def _workflow(root):
    path = _path(root, "data/workflow/current.json")
    if not path.exists():
        return None, None
    record = _json(path)
    if (not isinstance(record, dict) or record.get("format") != "bizhi-workflow-progress-v1"
            or record.get("status") not in {"active", "blocked", "complete"}):
        raise ValidationError("Unrecognized workflow checkpoint; maintenance stopped")
    if record["status"] != "complete" or record.get("in_flight") or record.get("blocker"):
        suffix = "_in_flight" if record.get("in_flight") else ("_blocked" if record.get("blocker") else "")
        return record, "workflow_" + record["status"] + suffix
    ref = record.get("plan_ref", {})
    expected = "data/workflow/runs/" + str(record.get("run_id")) + ".plan.json"
    if (not PLAN.fullmatch("bizhi-project/" + expected) or ref.get("path") != expected
            or _sha(_read_bytes(_path(root, expected))) != ref.get("sha256")):
        raise ValidationError("Current completed workflow plan is missing or changed")
    return record, None


def _journal(root):
    path = _path(root, JOURNAL)
    if not path.exists():
        return {"format": "bizhi-storage-maintenance-v1", "records": {}, "proofs": {}}
    value = _json(path)
    if isinstance(value, dict) and "record_pages" in value:
        records = _read_pages(root, "journal-records", value.pop("record_pages"))
        proofs = _read_pages(root, "journal-proofs", value.pop("proof_pages", []))
        if len({x.get("path") for x in records}) != len(records) or len({x.get("path") for x in proofs}) != len(proofs):
            raise ValidationError("Duplicate records across maintenance pages")
        value["records"] = {x["path"]: x for x in records}
        value["proofs"] = {x["path"]: x["sha"] for x in proofs}
    if (not isinstance(value, dict) or value.get("format") != "bizhi-storage-maintenance-v1"
            or not isinstance(value.get("records"), dict) or not isinstance(value.get("proofs"), dict)):
        raise ValidationError("Invalid maintenance journal")
    for key, row in value["records"].items():
        if (not (ITEM.fullmatch(key) or PLAN.fullmatch(key)) or not isinstance(row, dict)
                or row.get("path") != key or not HEX40.fullmatch(str(row.get("sha", "")))
                or not HEX64.fullmatch(str(row.get("sha256", "")))
                or type(row.get("bytes")) is not int or row["bytes"] < 0):
            raise ValidationError("Invalid maintenance journal record")
        if not isinstance(row.get("first_unreferenced_at"), str):
            raise ValidationError("Maintenance records require a durable first-observation time")
        _time(row["first_unreferenced_at"])
    return value


def _generation(root):
    result = {}
    for relative in ("data/state.json", "dist/data/feed.json", "data/workflow/current.json",
                     "config/retention.json"):
        path = _path(root, relative)
        result[relative] = _sha(_read_bytes(path)) if path.exists() else None
    return result


def _assert_generation(root, expected):
    if _generation(root) != {key: value for key, value in expected.items() if key != "archive_guards"}:
        raise ValidationError("Storage generation changed; maintenance stopped before deletion")
    for path, identity in expected.get("archive_guards", {}).items():
        if _identity(path) != identity:
            raise ValidationError("Archive or proof changed before deletion")


def _entry(path, raw):
    return {"path": path, "bytes": len(raw), "sha": _git(raw), "sha256": _sha(raw)}


def _identity(path):
    info = _safe_path(path).stat(follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode):
        raise ValidationError("Maintenance evidence requires a regular file")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _guarded_read(path, guards):
    before = _identity(path)
    raw = _read_bytes(path)
    after = _identity(path)
    if before != after:
        raise ValidationError("Maintenance evidence changed while being verified")
    guards[str(path)] = after
    return raw


def _proofs(root, journal, guards=None, require_paths=()):
    result = {}
    guards = guards if guards is not None else {}
    for relative, expected_sha in journal["proofs"].items():
        if not re.fullmatch(r"data/maintenance/proofs/[0-9a-f]{64}\.json", relative):
            raise ValidationError("Unsafe archive proof reference")
        raw = _guarded_read(_path(root, relative), guards)
        proof = json.loads(raw)
        if _git(raw) != expected_sha or proof.get("format") != PROOF_FORMAT:
            raise ValidationError("Archive proof changed after verification")
        if (proof.get("snapshot") is None
                and any(row.get("path") in require_paths for row in proof.get("files", []))):
            for archive_file in proof.get("archive_files", []):
                key = archive_file.get("path", "")
                if not key.startswith("bizhi-project/data/maintenance/archives/"):
                    raise ValidationError("Local archive proof has an unexpected file namespace")
                archive_raw = _guarded_read(_path(root, key[len("bizhi-project/"):]), guards)
                if _entry(key, archive_raw) != archive_file:
                    raise ValidationError("Local archive bytes changed after readback verification")
        for row in proof.get("files", []):
            key = row.get("path", "")
            if not (ITEM.fullmatch(key) or PLAN.fullmatch(key)):
                raise ValidationError("Unsafe archived member path")
            result[(key, row.get("sha"), row.get("sha256"), row.get("bytes"))] = {
                "archive_proof_path": "bizhi-project/" + relative,
                "archive_proof_sha": expected_sha,
            }
    return result


def _proof_for(row, proofs):
    return proofs.get((row["path"], row["sha"], row["sha256"], row["bytes"]))


def _completion(root, plan_path, now, config):
    relative = str(plan_path.relative_to(root))
    receipt_path = plan_path.with_name(plan_path.name.replace(".plan.json", ".complete.json"))
    if not receipt_path.exists():
        return None
    receipt_raw = _read_bytes(receipt_path)
    receipt = json.loads(receipt_raw)
    plan_raw = _read_bytes(plan_path)
    plan = json.loads(plan_raw)
    run_id = plan_path.name[:-len(".plan.json")]
    actions = plan.get("actions", [])
    receipts = receipt.get("receipts", {})
    if (receipt.get("format") != "bizhi-workflow-progress-v1" or receipt.get("status") != "complete"
            or receipt.get("in_flight") or receipt.get("blocker")
            or receipt.get("run_id") != run_id or plan.get("run_id") != run_id
            or receipt.get("workflow") != plan.get("workflow")
            or receipt.get("plan_ref") != {"path": relative, "sha256": _sha(plan_raw)}
            or not isinstance(actions, list) or not isinstance(receipts, dict)
            or any(not isinstance(x, dict) or not isinstance(x.get("id"), str) for x in actions)
            or len({x["id"] for x in actions}) != len(actions)
            or {x["id"] for x in actions} != set(receipts)
            or any(x.get("stage") not in {"acquisition", "build", "private_persistence", "delivery"} for x in actions)
            or any(receipts[x["id"]].get("result", {}).get("status") not in
                   ({"complete", "partial", "blocked", "skipped"} if x["stage"] == "acquisition"
                    else {"complete", "partial", "skipped"}) for x in actions)):
        return None
    try:
        completed_at = max([_time(receipt["updated_at"])]
                           + [_time(x["recorded_at"]) for x in receipts.values()])
    except (KeyError, TypeError, ValidationError):
        return None
    return {"completed_at": _stamp(completed_at),
            "completion_age_ready": now - completed_at >= timedelta(days=config["completed_plan_days"]),
            "completion_receipt_path": "bizhi-project/" + str(receipt_path.relative_to(root)),
            "completion_receipt_sha": _git(receipt_raw)}


def _scan(root, now, config, workflow):
    generation = _generation(root)
    state = _path(root, "data/state.json")
    refs = {"bizhi-project/" + str(path.relative_to(root)) for path in state_item_paths(state)}
    feed = _path(root, "dist/data/feed.json")
    if feed.exists():
        refs.update("bizhi/" + str(path.relative_to(root / "dist")) for path in public_item_paths(feed))
    elif _path(root, "dist/data/items").exists():
        raise ValidationError("Public shards exist without a current public index")
    current_plan = workflow.get("plan_ref", {}).get("path") if workflow else None
    if current_plan:
        refs.add("bizhi-project/" + current_plan)
    rows = {}
    protected, unproven = 0, 0
    for local, prefix in (("data/items", "bizhi-project"), ("dist/data/items", "bizhi")):
        directory = _path(root, local)
        if not directory.exists():
            continue
        for path in sorted(directory.iterdir()):
            _safe_path(path)
            if not re.fullmatch(r"[0-9a-f]{64}\.json", path.name):
                continue
            raw = _read_bytes(path)
            if _sha(raw) != path.stem:
                raise ValidationError("Immutable orphan shard does not match its filename")
            relative = prefix + "/data/items/" + path.name
            rows[relative] = {**_entry(relative, raw), "local_path": str(path.relative_to(root)),
                              "kind": "public" if prefix == "bizhi" else "canonical"}
    directory = _path(root, "data/workflow/runs")
    if directory.exists():
        for path in sorted(directory.glob("*.plan.json")):
            _safe_path(path)
            relative = "bizhi-project/" + str(path.relative_to(root))
            if relative in refs or not PLAN.fullmatch(relative):
                protected += 1
                unproven += int(relative not in refs)
                continue
            completion = _completion(root, path, now, config)
            if not completion:
                refs.add(relative)
                protected += 1
                unproven += 1
                continue
            rows[relative] = {**_entry(relative, _read_bytes(path)),
                              "local_path": str(path.relative_to(root)), "kind": "completed_plan", **completion}
    _assert_generation(root, generation)
    return rows, refs, generation, protected, unproven


def _summary(status, **values):
    result = {"format": "bizhi-storage-maintenance-summary-v1", "status": status,
              "changed": False, "private_persistence_required": False,
              "persistence_status_basis": "changes_in_this_invocation",
              "remote_verified_by_helper": False, **values}
    if len(_bytes(result)) > 2048:
        raise ValidationError("Maintenance summary exceeds its output budget")
    return result


def _inventory(directory, prefix):
    directory = _safe_path(directory)
    rows = []
    for current, dirs, files in os.walk(directory, followlinks=False):
        for name in dirs:
            _safe_path(Path(current) / name)
        for name in sorted(files):
            path = _safe_path(Path(current) / name)
            relative = str(path.relative_to(directory))
            rows.append(_entry(prefix + "/" + relative, _read_bytes(path)))
    return sorted(rows, key=lambda row: row["path"])


def _verify_archive(directory):
    """Verify every encoded part, gzip byte and tar member without extraction."""
    directory = _safe_path(directory)
    manifest = _json(directory / "manifest.json")
    if manifest.get("format") != ARCHIVE_FORMAT or not isinstance(manifest.get("files"), list):
        raise ValidationError("Unsupported history archive")
    files = manifest["files"]
    expected = {}
    for row in files:
        path = row.get("path", "")
        if (not (ITEM.fullmatch(path) or PLAN.fullmatch(path)) or path in expected
                or type(row.get("bytes")) is not int or not 0 <= row["bytes"] <= 67108864
                or not HEX40.fullmatch(str(row.get("sha", "")))
                or not HEX64.fullmatch(str(row.get("sha256", "")))):
            raise ValidationError("Invalid history archive member declaration")
        if ITEM.fullmatch(path) and ITEM.fullmatch(path).group(2) != row["sha256"]:
            raise ValidationError("Archived immutable member filename disagrees with its hash")
        expected[path] = {key: row[key] for key in ("path", "bytes", "sha", "sha256")}
    if (manifest.get("file_count") != len(expected)
            or manifest.get("file_bytes") != sum(x["bytes"] for x in expected.values())
            or manifest["file_bytes"] > 536870912):
        raise ValidationError("History archive member totals disagree")
    parts = manifest.get("parts")
    if not isinstance(parts, list) or not parts or len(parts) > 4096:
        raise ValidationError("Invalid history archive parts")
    with tempfile.TemporaryFile() as compressed, tempfile.TemporaryFile() as unpacked:
        offset = 0
        archive_hash = hashlib.sha256()
        for index, row in enumerate(parts, 1):
            relative = "parts/" + str(index).zfill(6) + ".json"
            if row.get("path") != relative or row.get("offset") != offset:
                raise ValidationError("History archive part order changed")
            raw = _read_bytes(_path(directory, relative))
            if len(raw) > 350000 or _entry(relative, raw) != {key: row.get(key) for key in ("path", "bytes", "sha", "sha256")}:
                raise ValidationError("History archive encoded part hash changed")
            part = json.loads(raw)
            if (part.get("format") != "bizhiproof-archive-part-v1" or part.get("index") != index
                    or part.get("count") != len(parts) or part.get("offset") != offset
                    or part.get("archive_sha256") != manifest.get("archive_sha256")):
                raise ValidationError("Invalid history archive part header")
            try:
                decoded = base64.b64decode(part["data"], validate=True)
            except (ValueError, KeyError, TypeError) as exc:
                raise ValidationError("Invalid history archive base64") from exc
            if (len(decoded) != row.get("decoded_bytes") or len(decoded) != part.get("decoded_bytes")
                    or _sha(decoded) != row.get("decoded_sha256") or _sha(decoded) != part.get("decoded_sha256")):
                raise ValidationError("History archive decoded part hash changed")
            compressed.write(decoded)
            archive_hash.update(decoded)
            offset += len(decoded)
        if offset != manifest.get("archive_bytes") or archive_hash.hexdigest() != manifest.get("archive_sha256"):
            raise ValidationError("History archive gzip hash changed")
        compressed.seek(0)
        tar_hash = hashlib.sha256()
        total = 0
        maximum = manifest["file_bytes"] + len(expected) * 2048 + 20480
        try:
            with gzip.GzipFile(fileobj=compressed, mode="rb") as handle:
                while chunk := handle.read(1048576):
                    total += len(chunk)
                    if total > maximum:
                        raise ValidationError("History archive exceeds its declared expansion limit")
                    unpacked.write(chunk)
                    tar_hash.update(chunk)
        except (OSError, EOFError) as exc:
            raise ValidationError("Invalid history archive gzip stream") from exc
        if total != manifest.get("tar_bytes") or tar_hash.hexdigest() != manifest.get("tar_sha256"):
            raise ValidationError("History archive tar hash changed")
        unpacked.seek(0)
        seen = set()
        try:
            with tarfile.open(fileobj=unpacked, mode="r:") as archive:
                for member in archive:
                    if (not member.isfile() or member.name not in expected or member.name in seen
                            or member.size != expected[member.name]["bytes"] or member.pax_headers):
                        raise ValidationError("Unexpected history archive tar member")
                    raw = archive.extractfile(member).read(member.size + 1)
                    if _entry(member.name, raw) != expected[member.name]:
                        raise ValidationError("History archive member content hash changed")
                    seen.add(member.name)
        except tarfile.TarError as exc:
            raise ValidationError("Invalid history archive tar stream") from exc
        if seen != set(expected):
            raise ValidationError("History archive is missing declared members")
    return manifest, [expected[key] for key in sorted(expected)]


def _save_proof(root, journal, archive_files, files, *, snapshot=None):
    proof = {"format": PROOF_FORMAT, "verification": "bytes_and_members_verified",
             "archive_files": archive_files, "files": files,
             "snapshot": snapshot, "remote_verified_by_helper": False}
    if len(_serialized(proof)) >= 240000:
        raise ValidationError("Archive proof exceeds the bounded metadata budget")
    identifier = _sha(_bytes(proof))
    relative = "data/maintenance/proofs/" + identifier + ".json"
    _write(root, relative, proof)
    raw = _read_bytes(_path(root, relative))
    journal["proofs"][relative] = _git(raw)
    return {"archive_proof_path": "bizhi-project/" + relative, "archive_proof_sha": _git(raw)}


def register_archive(root, archive_root, snapshot, base_tree, *, archive_prefix="archive/historical-items", now=None):
    """Import only a complete archive bound to the supplied verified public main tree."""
    root = _safe_path(root)
    _safe_path(root / ".bizhi-state.lock")
    with StateLock(root):
        workflow, blocker = _workflow(root)
        if blocker:
            return _summary("skipped", blocked_reason=blocker)
        _time(now)
        if (not isinstance(snapshot, dict) or snapshot.get("repository_full_name") != REPOSITORY
                or type(snapshot.get("repository_id")) is not int or snapshot["repository_id"] != REPOSITORY_ID
                or snapshot.get("private") is not REPOSITORY_PRIVATE or snapshot.get("branch") != SOURCE_BRANCH
                or not HEX40.fullmatch(str(snapshot.get("head", "")))
                or not HEX40.fullmatch(str(snapshot.get("tree_sha", "")))
                or snapshot.get("tree", snapshot["tree_sha"]) != snapshot["tree_sha"]):
            raise ValidationError("Archive import requires the exact caller-verified public main identity")
        if (not isinstance(base_tree, dict) or base_tree.get("sha") != snapshot["tree_sha"]
                or base_tree.get("recursive") is not True or base_tree.get("truncated") is not False
                or not isinstance(base_tree.get("tree"), list)):
            raise ValidationError("Archive import requires the full recursive tree for the verified snapshot")
        _path(root, archive_prefix)
        if not archive_prefix.startswith("archive/"):
            raise ValidationError("Imported history archives must use the source archive namespace")
        local = _inventory(archive_root, archive_prefix)
        remote = {}
        for row in base_tree["tree"]:
            path = row.get("path", "")
            if path.startswith(archive_prefix + "/") and row.get("type") != "tree":
                if path in remote or row.get("type") != "blob" or row.get("mode") not in {"100644", "100755"}:
                    raise ValidationError("Unsafe or duplicate remote archive entry")
                remote[path] = row
        if not local or {x["path"] for x in local} != set(remote):
            raise ValidationError("Local and remote history archive inventories differ")
        for row in local:
            if row["sha"] != remote[row["path"]].get("sha"):
                raise ValidationError("History archive Git blob differs from the verified tree")
        manifest, files = _verify_archive(archive_root)
        # Reject a concurrent replacement between remote binding and member verification.
        if _inventory(archive_root, archive_prefix) != local:
            raise ValidationError("History archive changed during verification")
        journal = _journal(root)
        before = _bytes(journal)
        proof = _save_proof(root, journal, local, files, snapshot={**snapshot, "verification": "caller_verified"})
        changed = before != _bytes(journal)
        _save_journal(root, journal)
        return _summary("archive_registered", changed=changed, private_persistence_required=changed,
                        archived_files=len(files), archived_raw_bytes=manifest["file_bytes"],
                        archive_proof_path=proof["archive_proof_path"],
                        archive_proof_sha=proof["archive_proof_sha"], journal_sha256=_sha(_read_bytes(_path(root, JOURNAL))))


def _new_archive(root, rows, config, generation):
    base = _path(root, "data/maintenance/archives")
    base.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".archive-", dir=base))
    try:
        files = []
        with tempfile.TemporaryFile() as tar_bytes, tempfile.TemporaryFile() as compressed:
            with tarfile.open(fileobj=tar_bytes, mode="w", format=tarfile.USTAR_FORMAT) as archive:
                for row in sorted(rows, key=lambda x: x["path"]):
                    _assert_generation(root, generation)
                    raw = _read_bytes(_path(root, row["local_path"]))
                    if _entry(row["path"], raw) != {key: row[key] for key in ("path", "bytes", "sha", "sha256")}:
                        raise ValidationError("Archive source changed during maintenance")
                    info = tarfile.TarInfo(row["path"])
                    info.size, info.mode = len(raw), 0o644
                    info.uid = info.gid = info.mtime = 0
                    archive.addfile(info, io.BytesIO(raw))
                    files.append(_entry(row["path"], raw))
            tar_size = tar_bytes.tell()
            tar_bytes.seek(0)
            tar_hash = hashlib.sha256()
            with gzip.GzipFile(filename="", fileobj=compressed, mode="wb", mtime=0) as handle:
                while chunk := tar_bytes.read(1048576):
                    tar_hash.update(chunk)
                    handle.write(chunk)
            archive_size = compressed.tell()
            compressed.seek(0)
            archive_hash = hashlib.sha256()
            while chunk := compressed.read(1048576):
                archive_hash.update(chunk)
            digest = archive_hash.hexdigest()
            compressed.seek(0)
            count = (archive_size + config["archive_part_raw_bytes"] - 1) // config["archive_part_raw_bytes"]
            parts, offset = [], 0
            for index in range(1, count + 1):
                chunk = compressed.read(config["archive_part_raw_bytes"])
                value = {"format": "bizhiproof-archive-part-v1", "index": index, "count": count,
                         "archive_sha256": digest, "offset": offset, "decoded_bytes": len(chunk),
                         "decoded_sha256": _sha(chunk), "data": base64.b64encode(chunk).decode("ascii")}
                relative = "parts/" + str(index).zfill(6) + ".json"
                _write(stage, relative, value)
                raw = _read_bytes(stage / relative)
                if len(raw) >= config["archive_part_file_bytes"]:
                    raise ValidationError("History archive part exceeds the configured transport budget")
                parts.append({**_entry(relative, raw), "offset": offset, "decoded_bytes": len(chunk),
                              "decoded_sha256": _sha(chunk)})
                offset += len(chunk)
            manifest = {"format": ARCHIVE_FORMAT, "archive_name": "historical-items.tar.gz",
                        "archive_bytes": archive_size, "archive_sha256": digest,
                        "tar_bytes": tar_size, "tar_sha256": tar_hash.hexdigest(),
                        "file_count": len(files), "file_bytes": sum(x["bytes"] for x in files),
                        "files": files, "parts": parts}
            _write(stage, "manifest.json", manifest)
        _verify_archive(stage)
        _fsync_directory(stage / "parts")
        _fsync_directory(stage)
        final = _safe_path(base / digest)
        if final.exists():
            if _inventory(final, "archive") != _inventory(stage, "archive"):
                raise ValidationError("Immutable archive directory differs from its content identity")
        else:
            os.replace(stage, final)
            _fsync_directory(base)
        _verify_archive(final)
        prefix = "bizhi-project/" + str(final.relative_to(root))
        return _inventory(final, prefix), files
    finally:
        # Only this invocation's freshly allocated private staging directory is owned.
        if stage.exists():
            shutil.rmtree(stage)


def _unlink_verified(root, row, generation):
    _assert_generation(root, generation)
    if row.get("kind") == "completed_plan":
        receipt_path = row["completion_receipt_path"]
        if (not receipt_path.startswith("bizhi-project/")
                or _git(_read_bytes(_path(root, receipt_path[len("bizhi-project/"):])))
                != row["completion_receipt_sha"]):
            raise ValidationError("Completed workflow evidence changed before deletion")
    path = _path(root, row["local_path"])
    if not path.exists():
        return False
    parent_fd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    descriptor = None
    try:
        descriptor = os.open(path.name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ValidationError("Maintenance only removes verified regular files")
        with os.fdopen(descriptor, "rb") as handle:
            descriptor = None
            raw = handle.read()
        if _entry(row["path"], raw) != {key: row[key] for key in ("path", "bytes", "sha", "sha256")}:
            raise ValidationError("Maintenance deletion source changed")
        after = os.stat(path.name, dir_fd=parent_fd, follow_symlinks=False)
        _assert_generation(root, generation)
        if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
                after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
            raise ValidationError("Maintenance deletion source was replaced")
        os.unlink(path.name, dir_fd=parent_fd)
        os.fsync(parent_fd)
        return True
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent_fd)


def _prepare(root, now):
    root = _safe_path(root)
    now = _time(now)
    config = _config(root)
    workflow, blocker = _workflow(root)
    if blocker or not config["enabled"]:
        return root, now, config, _summary("skipped", blocked_reason=blocker or "disabled")
    rows, refs, generation, protected, unproven = _scan(root, now, config, workflow)
    if unproven:
        return root, now, config, _summary("skipped", blocked_reason="unproven_workflow_plan", protected_plans=protected)
    journal = _journal(root)
    guards = {}
    proofs = _proofs(root, journal, guards)
    generation["archive_guards"] = guards
    before = _bytes(journal)
    for key in refs:
        journal["records"].pop(key, None)
    for key, row in rows.items():
        if key in refs:
            continue
        previous = journal["records"].get(key, {})
        if previous and any(previous[field] != row[field] for field in ("sha", "sha256", "bytes")):
            previous = {}
        journal["records"][key] = {**row, "first_unreferenced_at": previous.get("first_unreferenced_at", _stamp(now)),
                                   "deleted_local": False, **(_proof_for(row, proofs) or {})}
    eligible = []
    for key, row in sorted(journal["records"].items()):
        if key in refs:
            continue
        exists = key in rows
        proof = _proof_for(row, proofs)
        if not exists:
            if proof or row.get("kind") == "public":
                row["deleted_local"] = True
            continue
        aged = now - _time(row["first_unreferenced_at"]) >= timedelta(days=config["grace_days"])
        if row["kind"] == "completed_plan" and not row.get("completion_age_ready"):
            continue
        if row["kind"] == "public" or proof or aged:
            eligible.append(row)
    return root, now, config, {"journal": journal, "before": before, "eligible": eligible,
                              "rows": rows, "refs": refs, "generation": generation,
                              "protected_plans": protected, "proofs": proofs}


def plan_maintenance(root, now=None):
    """Read-only eligibility report; it never starts the unreferenced grace clock."""
    root, now, config, prepared = _prepare(root, now)
    if "status" in prepared:
        return prepared
    return _summary("planned", scanned=len(prepared["rows"]), referenced=len(prepared["refs"]),
                    candidates=len(prepared["eligible"]), protected_plans=prepared["protected_plans"],
                    observed_unreferenced=len(prepared["journal"]["records"]),
                    max_deletions_per_run=config["max_deletions_per_run"],
                    remote_delete_manifest=DELETE_MANIFEST)


def _delete_manifest(root, journal, generation):
    candidates = []
    proofs = _proofs(root, journal)
    for row in sorted(journal["records"].values(), key=lambda x: x["path"]):
        if not row.get("deleted_local"):
            continue
        proof = _proof_for(row, proofs)
        if row.get("kind") != "public" and not proof:
            continue
        candidate = {"path": row["path"], "expected_sha": row["sha"], "bytes": row["bytes"],
                     "archive_proof_path": None, "archive_proof_sha": None,
                     "first_unreferenced_at": row["first_unreferenced_at"],
                     "reason": "obsolete_public_projection" if row["kind"] == "public" else "unreferenced_archived"}
        if proof:
            candidate.update(proof)
        if row["kind"] == "completed_plan":
            candidate.update({key: row[key] for key in ("completed_at", "completion_receipt_path", "completion_receipt_sha")})
            candidate["reason"] = "completed_workflow_archive"
        candidates.append(candidate)
    value = {"format": "bizhi-storage-delete-candidates-v1", "repository_full_name": REPOSITORY,
             "repository_id": REPOSITORY_ID, "state_index_sha256": generation["data/state.json"],
             "public_index_sha256": generation["dist/data/feed.json"],
             "candidate_pages": _write_pages(root, "delete-candidates", candidates), "candidate_count": len(candidates)}
    if len(_serialized(value)) >= 240000:
        raise ValidationError("Maintenance deletion root reached its reference budget")
    return _write(root, DELETE_MANIFEST, value), len(candidates)


def read_delete_candidates(root):
    """Return the logical manifest after validating every immutable candidate page."""
    path = _path(root, DELETE_MANIFEST)
    if not path.exists():
        return {"format": "bizhi-storage-delete-candidates-v1", "candidates": []}
    value = _json(path)
    if value.get("format") != "bizhi-storage-delete-candidates-v1":
        raise ValidationError("Unsupported maintenance deletion manifest")
    if "candidate_pages" in value:
        value["candidates"] = _read_pages(root, "delete-candidates", value.pop("candidate_pages"))
        if len(value["candidates"]) != value.pop("candidate_count", None):
            raise ValidationError("Maintenance candidate count differs from its pages")
    if not isinstance(value.get("candidates"), list):
        raise ValidationError("Invalid maintenance candidates")
    paths = [row.get("path") for row in value["candidates"]]
    if len(set(paths)) != len(paths):
        raise ValidationError("Duplicate maintenance deletion candidates")
    return value


def maintenance_metadata_paths(root):
    """Validated live metadata closure; archives and proof payloads are separate."""
    result = set()
    for relative, fields in ((JOURNAL, {"record_pages": "journal-records", "proof_pages": "journal-proofs"}),
                             (DELETE_MANIFEST, {"candidate_pages": "delete-candidates"})):
        path = _path(root, relative)
        if not path.exists():
            continue
        value = _json(path)
        expected_format = "bizhi-storage-maintenance-v1" if relative == JOURNAL else "bizhi-storage-delete-candidates-v1"
        if value.get("format") != expected_format:
            raise ValidationError("Invalid maintenance metadata root")
        result.add(relative)
        for field, kind in fields.items():
            references = value.get(field, [])
            _read_pages(root, kind, references)
            result.update(x["path"] for x in references)
    return result


def _prune_metadata_pages(root):
    root_hashes = {relative: _sha(_read_bytes(_path(root, relative)))
                   for relative in (JOURNAL, DELETE_MANIFEST) if _path(root, relative).exists()}
    live = maintenance_metadata_paths(root)
    deleted = 0
    for kind in sorted(PAGE_KINDS):
        directory = _path(root, "data/maintenance/pages/" + kind)
        if not directory.exists():
            continue
        for path in sorted(directory.iterdir()):
            relative = str(path.relative_to(root))
            if relative in live or not PAGE_PATTERN.fullmatch(relative):
                continue
            identity = _identity(path)
            raw = _read_bytes(path)
            value = json.loads(raw)
            if (value.get("format") != "bizhi-storage-" + kind + "-page-v1"
                    or _sha(_bytes(value)) != path.stem):
                raise ValidationError("Unrecognized maintenance metadata page; refusing cleanup")
            if any(_sha(_read_bytes(_path(root, relative))) != digest for relative, digest in root_hashes.items()):
                raise ValidationError("Maintenance roots changed before metadata pruning")
            if _identity(path) != identity:
                raise ValidationError("Maintenance page changed before pruning")
            # Both durable indexes have been read back before pruning owned pages.
            path.unlink()
            deleted += 1
        _fsync_directory(directory)
    return deleted


def run_maintenance_locked(root, now=None):
    """Run while the caller holds StateLock; journal archives before any unlink."""
    root, now, config, prepared = _prepare(root, now)
    if "status" in prepared:
        return prepared
    journal = prepared["journal"]
    generation = prepared["generation"]
    selected, to_archive, raw_total = [], [], 0
    for row in prepared["eligible"]:
        if len(selected) >= config["max_deletions_per_run"]:
            break
        if row["kind"] != "public" and not _proof_for(row, prepared["proofs"]):
            if raw_total + row["bytes"] > config["max_archive_raw_bytes_per_run"]:
                continue
            to_archive.append(row)
            raw_total += row["bytes"]
        selected.append(row)
    # Recheck archive bodies only when their proof is used for this bounded batch.
    # Historical receipts remain available without rereading all archived history.
    required = {row["path"] for row in selected}
    _proofs(root, journal, generation["archive_guards"], require_paths=required)
    if to_archive:
        archive_files, files = _new_archive(root, to_archive, config, generation)
        proof = _save_proof(root, journal, archive_files, files)
        for row in to_archive:
            row.update(proof)
        _proofs(root, journal, generation["archive_guards"], require_paths=required)
    _assert_generation(root, generation)
    # This durable record makes an interrupted unlink safe to resume.
    _save_journal(root, journal)
    deleted, reclaimed = 0, 0
    for row in selected:
        if _unlink_verified(root, row, generation):
            deleted += 1
            reclaimed += row["bytes"]
        row["deleted_local"] = True
    _assert_generation(root, generation)
    _save_journal(root, journal)
    manifest_changed, candidates = _delete_manifest(root, journal, generation)
    pages_pruned = _prune_metadata_pages(root)
    changed = prepared["before"] != _bytes(journal) or manifest_changed or pages_pruned > 0
    return _summary("complete", changed=changed, private_persistence_required=changed,
                    scanned=len(prepared["rows"]), referenced=len(prepared["refs"]),
                    protected_plans=prepared["protected_plans"], archived_files=len(to_archive),
                    archived_raw_bytes=raw_total, deleted_local_files=deleted, reclaimed_bytes=reclaimed,
                    candidates=candidates, next_pending=len(prepared["eligible"]) - len(selected),
                    metadata_pages_pruned=pages_pruned,
                    waiting_for_grace=sum(not x.get("deleted_local") for x in journal["records"].values())
                    - (len(prepared["eligible"]) - len(selected)),
                    remote_delete_manifest=DELETE_MANIFEST,
                    journal_sha256=_sha(_read_bytes(_path(root, JOURNAL))))


def run_maintenance(root, now=None):
    root = _safe_path(root)
    _safe_path(root / ".bizhi-state.lock")
    with StateLock(root):
        return run_maintenance_locked(root, now=now)


def read_archived_member(root, proof, member_path):
    """Read one validated member from a local archive for publication review."""
    root = _safe_path(root)
    if proof.get("format") != PROOF_FORMAT or not any(x.get("path") == member_path for x in proof.get("files", [])):
        raise ValidationError("Member is absent from the archive proof")
    manifests = [x for x in proof.get("archive_files", []) if x.get("path", "").endswith("/manifest.json")]
    if len(manifests) != 1 or not manifests[0]["path"].startswith("bizhi-project/data/maintenance/archives/"):
        raise ValidationError("Member readback requires a local maintenance archive")
    directory = _path(root, manifests[0]["path"][len("bizhi-project/"):]).parent
    prefix = "bizhi-project/" + str(directory.relative_to(root))
    if _inventory(directory, prefix) != proof["archive_files"]:
        raise ValidationError("Local archive differs from its proof")
    manifest, files = _verify_archive(directory)
    if files != proof["files"]:
        raise ValidationError("Archive member declarations differ from their proof")
    with tempfile.TemporaryFile() as compressed:
        for row in manifest["parts"]:
            compressed.write(base64.b64decode(_json(_path(directory, row["path"]))["data"], validate=True))
        compressed.seek(0)
        with tarfile.open(fileobj=compressed, mode="r:gz") as archive:
            raw = archive.extractfile(member_path).read()
    expected = next(x for x in files if x["path"] == member_path)
    if _entry(member_path, raw) != expected:
        raise ValidationError("Archive member changed during readback")
    return raw

"""Durable manual-work progress, with no collection, transport, or approval powers."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

from .compact import digest
from .deployment import (REPOSITORY, REPOSITORY_ID, REPOSITORY_PRIVATE, SOURCE_BRANCH,
                         ROUTE_AUTHORIZATION_ID, ROUTE_AUTHORIZATION_REF, reader_route_matches,
                         require_reader_configuration, require_reader_url)
from .model import utc_now
from .safety import ValidationError, reject_secrets
from .storage import StateLock, atomic_json, load_json, state_file_closure


CURRENT = "data/workflow/current.json"
FORMAT = "bizhi-workflow-progress-v1"
RECURRING_ID = "owner-approval-20261212-recurring-uploads-and-pages"
RECURRING_REF = "config/authorization.json#" + RECURRING_ID
STAGES = ("acquisition", "build", "private_persistence", "delivery")


def safe_path(root, relative):
    if (not isinstance(relative, str) or not relative or "\\" in relative
            or any(part in ("", ".", "..") for part in relative.split("/"))
            or any(ord(char) < 32 for char in relative)):
        raise ValidationError("Unsafe workflow-relative path")
    root = Path(root).resolve()
    path = root
    for part in relative.split("/"):
        path = path / part
        if path.is_symlink():
            raise ValidationError("Symlinks are prohibited in workflow paths")
    if not path.resolve().is_relative_to(root):
        raise ValidationError("Workflow path escapes project root")
    return path


def _sha(value, length=40):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{" + str(length) + "}", value):
        raise ValidationError("Invalid workflow digest")
    return value


def snapshot(value):
    """Validate caller-supplied identity; this helper does not query GitHub."""
    if (not isinstance(value, dict) or value.get("repository_full_name") != REPOSITORY
            or type(value.get("repository_id")) is not int or value["repository_id"] != REPOSITORY_ID
            or value.get("private") is not REPOSITORY_PRIVATE or value.get("branch") != SOURCE_BRANCH):
        raise ValidationError("Expected the configured public main repository identity")
    return {"repository_full_name": REPOSITORY, "repository_id": REPOSITORY_ID,
            "private": REPOSITORY_PRIVATE, "branch": value["branch"], "head": _sha(value.get("head")),
            "tree_sha": _sha(value.get("tree_sha"))}


def _file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint(root):
    state_path = safe_path(root, "data/state.json")
    state_file_closure(state_path)
    result = {"state_index_sha256": _file_hash(state_path)}
    for name in ("sources", "creator-permissions", "authorization", "deployment", "retention"):
        path = safe_path(root, "config/" + name + ".json")
        if path.exists():
            result[name + "_sha256"] = _file_hash(path)
    return result


def _ref(value):
    if not isinstance(value, str) or not value or len(value) > 512 or any(ord(x) < 32 for x in value):
        raise ValidationError("Evidence references must be nonempty bounded text")
    return value


def _recurring_evidence(root, supplied, delivery):
    """Locate the owner's current repository and reader evidence. No permission is granted."""
    path = safe_path(root, "config/authorization.json")
    if supplied["branch"] != SOURCE_BRANCH or supplied.get("private") is not REPOSITORY_PRIVATE or not path.is_file():
        return False
    registry = load_json(path)
    inheritance = registry.get("project_authorization_inheritance", {})
    repository = registry.get("repository", {})
    expected_repository = {"full_name": REPOSITORY, "id": REPOSITORY_ID,
                           "required_visibility": "public", "authority_evidence_ref": ROUTE_AUTHORIZATION_ID}
    if (inheritance.get("recurring_publication_evidence_ref") != RECURRING_ID
            or registry.get("platform_review_override") is not False
            or not isinstance(repository, dict)
            or any(repository.get(key) != expected for key, expected in expected_repository.items())
            or repository.get("branch", SOURCE_BRANCH) != SOURCE_BRANCH):
        return False
    matches = [row for row in registry.get("evidence", [])
               if isinstance(row, dict) and row.get("id") == RECURRING_ID]
    if (len(matches) != 1 or matches[0].get("status") != "active"
            or matches[0].get("expires_at", False) is not None
            or not matches[0].get("original_instruction")):
        return False
    scope = registry.get("standing_scope", {})
    if scope.get("persist_project_incrementally") is not True:
        return False
    direction = [row for row in registry.get("evidence", [])
                 if isinstance(row, dict) and row.get("id") == ROUTE_AUTHORIZATION_ID]
    if (len(direction) != 1 or direction[0].get("status") != "active"
            or not isinstance(direction[0].get("original_instruction"), str)
            or not direction[0]["original_instruction"].strip()):
        return False
    if not delivery:
        return True
    deployment = safe_path(root, "config/deployment.json")
    if not deployment.is_file() or scope.get("publish_validated_reader_projection") is not True:
        return False
    reader = registry.get("public_reader", {})
    live = load_json(deployment)
    return (reader_route_matches(reader, "url") and reader_route_matches(live)
            and reader.get("authority_evidence_ref") == ROUTE_AUTHORIZATION_ID)


def _read(root):
    path = safe_path(root, CURRENT)
    record = load_json(path)
    reject_secrets(record)
    if record.get("format") != FORMAT or record.get("status") not in {"active", "blocked", "complete"}:
        raise ValidationError("Unsupported workflow progress")
    run_id = record.get("run_id")
    if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", run_id):
        raise ValidationError("Unsafe workflow run ID")
    expected_path = "data/workflow/runs/" + run_id + ".plan.json"
    ref = record.get("plan_ref", {})
    if ref.get("path") != expected_path:
        raise ValidationError("Workflow plan reference disagrees with its run ID")
    plan_path = safe_path(root, expected_path)
    if _file_hash(plan_path) != _sha(ref.get("sha256"), 64):
        raise ValidationError("Frozen workflow plan digest changed")
    plan = load_json(plan_path)
    if plan.get("run_id") != run_id or plan.get("workflow") != record.get("workflow"):
        raise ValidationError("Workflow plan identity changed")
    actions = plan.get("actions")
    if (not isinstance(actions, list) or len({x["id"] for x in actions}) != len(actions)
            or any(x.get("stage") not in STAGES for x in actions)):
        raise ValidationError("Invalid workflow actions")
    if set(record.get("receipts", {})) - {x["id"] for x in actions}:
        raise ValidationError("Workflow receipts contain unknown actions")
    return record, plan, _file_hash(path)


def _next(record, plan):
    return next((x for x in plan["actions"] if x["id"] not in record["receipts"]), None)


def _guard(record, supplied, current, *, allow_local_change=False, allow_head_change=False):
    base = record["base"]
    if any(base[key] != supplied[key] for key in ("repository_full_name", "repository_id", "private", "branch")):
        raise ValidationError("Workflow repository identity changed")
    if not allow_head_change and (base["head"] != supplied["head"] or base["tree_sha"] != supplied["tree_sha"]):
        raise ValidationError("Remote head changed; reconcile the verified snapshot before resuming")
    if not allow_local_change and current != record["fingerprint"]:
        raise ValidationError("Local state/config digest changed; reconcile the in-flight action before resuming")
    if allow_local_change and ({key: value for key, value in current.items() if key != "state_index_sha256"}
                               != {key: value for key, value in record["fingerprint"].items() if key != "state_index_sha256"}):
        raise ValidationError("Source configuration changed during the workflow")


def _artifact(root, value):
    if not isinstance(value, dict) or set(value) != {"path", "sha256"}:
        raise ValidationError("An artifact requires its relative path and SHA-256")
    path = safe_path(root, value["path"])
    if value["path"].startswith("data/workflow/") or not path.is_file():
        raise ValidationError("Expected an existing non-checkpoint artifact")
    if _file_hash(path) != _sha(value["sha256"], 64):
        raise ValidationError("Prepared artifact digest changed")
    return dict(value)


def _verify_artifacts(root, record):
    for receipt in record["receipts"].values():
        artifact = receipt["result"]["evidence"].get("artifact")
        if artifact:
            _artifact(root, artifact)


def _failed_ingest_evidence(root, action, workflow, run, evidence, canonical):
    """Bind a stopped acquisition to the exact ingested attempt-only document."""
    from .cli import read_sources
    from .model import stable_hash
    from .policies import source_for_item
    reference = evidence.get("ingest_ref")
    if not isinstance(reference, dict) or set(reference) != {"path", "sha256"}:
        raise ValidationError("A failed ingest receipt needs its workflow input path and SHA-256")
    if not isinstance(reference["path"], str) or not reference["path"].startswith("data/workflow/"):
        raise ValidationError("Failed ingest evidence must remain in the workflow directory")
    path = safe_path(root, reference["path"])
    if not path.is_file() or _file_hash(path) != _sha(reference["sha256"], 64):
        raise ValidationError("Failed ingest input digest changed")
    document = load_json(path)
    if not isinstance(document, dict) or stable_hash(document) != run.get("input_digest"):
        raise ValidationError("Failed ingest input does not match the canonical run digest")
    inputs = document.get("items")
    if not isinstance(inputs, list):
        raise ValidationError("Failed ingest input needs its actual item observations")
    if run.get("counts", {}).get("new", 0) or run.get("counts", {}).get("edited", 0):
        raise ValidationError("Stopped acquisition receipts cannot include newly acquired or edited content")
    if workflow == "seek":
        if len(inputs) != 1 or not isinstance(inputs[0], dict) or inputs[0].get("id") != action["target_id"]:
            raise ValidationError("Failed acquisition item does not match its planned target")
        item = canonical["items"].get(action["target_id"])
        source = source_for_item(item, read_sources(root)) if item else {}
        if not source or run["source_id"] != source["id"]:
            raise ValidationError("Failed acquisition source does not match its planned item")
    allowed = {"id", "platform", "kind", "source_id", "url", "author", "observed_at", "attempts"}
    for item in inputs:
        attempts = item.get("attempts") if isinstance(item, dict) else None
        if (not isinstance(item, dict) or set(item) - allowed
                or not isinstance(attempts, dict) or not attempts
                or any(not isinstance(attempt, dict) or attempt.get("status") != run["status"]
                       or not isinstance(attempt.get("error"), str) or not attempt["error"].strip()
                       for attempt in attempts.values())):
            raise ValidationError("Stopped acquisition receipts require failed or blocked attempts without content updates")


def _summary(root, record, plan, checkpoint_sha, supplied):
    blockers = []
    superseded = []
    try:
        _guard(record, supplied, fingerprint(root))
        _verify_artifacts(root, record)
    except (ValidationError, OSError) as exc:
        (superseded if record["status"] == "complete" else blockers).append(str(exc))
    if record.get("blocker"):
        blockers.append(record["blocker"])
    action = _next(record, plan)
    next_action = dict(action) if action else {"stage": "complete", "action": "none"}
    if action and record.get("in_flight") == action["id"]:
        next_action["action"] = "inspect_existing_result_before_retry"
        if action["stage"] == "acquisition":
            from .cli import read_state
            run = next((run for run in read_state(Path(root))["runs"] if run["id"] == action["ingest_run_id"]), None)
            if run:
                next_action["action"] = "record_existing_ingest"
                next_action["existing_run_digest"] = run.get("input_digest")
                next_action["existing_run_status"] = run["status"]
                next_action["record_status"] = "skipped" if run["status"] == "failed" else run["status"]
                if run["status"] in {"failed", "blocked"}:
                    next_action["ingest_ref_required"] = True
    counts = {stage: {"total": sum(x["stage"] == stage for x in plan["actions"]),
                      "recorded": sum(x["stage"] == stage and x["id"] in record["receipts"] for x in plan["actions"]),
                      "outcomes": {status: sum(receipt["stage"] == stage and receipt["result"]["status"] == status
                                                for receipt in record["receipts"].values())
                                   for status in ("complete", "partial", "blocked", "skipped")}}
              for stage in STAGES}
    return {"format": FORMAT, "run_id": record["run_id"], "workflow": record["workflow"],
            "status": record["status"], "resumable": not blockers, "blockers": blockers,
            "superseded_inputs": superseded,
            "needs_new_workflow": record["status"] == "complete",
            "checkpoint_path": CURRENT, "checkpoint_sha256": checkpoint_sha,
            "plan_ref": record["plan_ref"], "base_head": record["base"]["head"],
            "stages": counts, "next_action": next_action,
            "authorization_evidence_count": len(record["authorization_evidence"]),
            "recurring_evidence_ref": record.get("recurring_evidence_ref"),
            "reader_route_evidence_ref": record.get("reader_route_evidence_ref"),
            "repository_authority_evidence_ref": record.get("repository_authority_evidence_ref"),
            "permission_granted_by_checkpoint": False, "remote_verified_by_helper": False,
            "comment_backlog_required": False,
            "maintenance": record.get("maintenance"),
            "private_persistence_required": bool(record.get("maintenance", {}).get("private_persistence_required")),
            "persistence_status_basis": "completion_hint; supply the verified base tree for a current comparison"}


def _preserve_completed(root, record):
    """Keep exact completed history before replacing the current-run pointer."""
    path = safe_path(root, "data/workflow/runs/" + record["run_id"] + ".complete.json")
    if path.exists():
        if load_json(path) != record:
            raise ValidationError("Completed workflow history already exists with different evidence")
        return
    atomic_json(path, record)


def _completion_maintenance(root, record):
    """Cleanup failure cannot undo a completed acquisition/persistence/delivery."""
    try:
        from .maintenance import run_maintenance_locked
        result = run_maintenance_locked(root)
        if not isinstance(result, dict):
            raise ValidationError("Maintenance did not return a summary")
        keys = ("format", "status", "scanned", "referenced", "candidates", "archived_files",
                "deleted_local_files", "reclaimed_bytes", "remote_delete_manifest", "blocked_reason",
                "changed", "private_persistence_required", "journal_sha256")
        report = {key: result[key] for key in keys if key in result}
        if len(json.dumps(report, ensure_ascii=True)) > 4096:
            raise ValidationError("Maintenance summary exceeded its bounded output contract")
        report.setdefault("private_persistence_required", bool(result.get("changed")))
        report["trigger"] = "workflow_completion"
        report["completed_at"] = utc_now()
    except Exception as exc:
        report = {"status": "failed", "trigger": "workflow_completion", "completed_at": utc_now(),
                  "error_type": type(exc).__name__, "error": str(exc)[:300],
                  "private_persistence_required": True,
                  "resume_recommendation": "Inspect the maintenance journal and rerun maintenance; do not restart the completed workflow."}
    record["maintenance"] = report
    record["updated_at"] = utc_now()
    try:
        atomic_json(safe_path(root, CURRENT), record)
    except Exception as exc:
        # The completed phase and pending marker were saved before invoking cleanup.
        report["result_saved"] = False
        report["save_error"] = str(exc)[:200]
        report["private_persistence_required"] = True
        report["resume_recommendation"] = "The completed checkpoint has a pending marker; recover maintenance without restarting the workflow."
    return record


def show(root, remote):
    supplied = snapshot(remote)
    record, plan, checkpoint_sha = _read(root)
    return _summary(root, record, plan, checkpoint_sha, supplied)


def start(root, remote, *, run_id, mode="feed", days=10, item_ids=None, evidence_refs=None, delivery=False):
    from .cli import make_plan, read_sources, read_state
    root = Path(root).resolve()
    supplied = snapshot(remote)
    if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", run_id):
        raise ValidationError("Unsafe workflow run ID")
    if mode not in {"feed", "seek", "launch"}:
        raise ValidationError("Unsupported workflow mode")
    refs = sorted({_ref(value) for value in evidence_refs or []})
    if len(refs) > 20:
        raise ValidationError("Too many authorization evidence references")
    options = {"days": days, "item_ids": sorted(set(item_ids or [])), "delivery_requested": bool(delivery)}
    if delivery:
        require_reader_configuration(root)
    with StateLock(root):
        target = safe_path(root, CURRENT)
        if target.exists():
            current, saved_plan, current_sha = _read(root)
            if current["run_id"] == run_id:
                if current["workflow"] != mode or saved_plan.get("options") != options:
                    raise ValidationError("A workflow run ID cannot change mode or targets")
                if current["status"] != "complete":
                    _guard(current, supplied, fingerprint(root))
                return {**_summary(root, current, saved_plan, current_sha, supplied), "created": False}
            if current["status"] != "complete":
                raise ValidationError("An unfinished workflow exists; resume it instead of starting over")
            _preserve_completed(root, current)
        if safe_path(root, "data/workflow/runs/" + run_id + ".complete.json").exists():
            raise ValidationError("Historical completed run IDs cannot be reused after plan archival")
        recurring = _recurring_evidence(root, supplied, delivery)
        if recurring:
            inherited = [RECURRING_REF, ROUTE_AUTHORIZATION_REF]
            for reference in inherited:
                if reference not in refs and len(refs) < 20:
                    refs = sorted([*refs, reference])
        full = make_plan(read_state(root), read_sources(root), days=days, mode=mode, item_ids=item_ids) if mode != "launch" else {"workflow": "launch"}
        actions = []
        rows = full.get("sources", []) if mode == "feed" else full.get("targets", [])
        for row in rows:
            if mode == "seek" and not item_ids and set(row.get("components", [])) == {"comments"}:
                continue
            identity = "acquire-" + digest(row["id"])[:16]
            actions.append({"id": identity, "stage": "acquisition", "target_id": row["id"],
                            "ingest_run_id": run_id + "-" + identity, "collection_id": run_id,
                            "purpose": "discovery" if mode == "feed" else "supplement"})
        actions.extend([{"id": "build", "stage": "build"},
                        {"id": "persist", "stage": "private_persistence"}])
        if delivery:
            actions.append({"id": "deliver", "stage": "delivery"})
        # Canonical files already own IDs and receipt history; do not duplicate them.
        if "known_item_ids" in full:
            full["known_item_count"] = len(full.pop("known_item_ids"))
        for entry in full.get("pending", []):
            entry.pop("prior_deliveries", None)
        frozen = {"schema_version": 1, "run_id": run_id, "workflow": mode, "plan": full, "actions": actions,
                  "base": supplied, "fingerprint": fingerprint(root), "options": options}
        plan_relative = "data/workflow/runs/" + run_id + ".plan.json"
        plan_path = safe_path(root, plan_relative)
        if plan_path.exists():
            recovered = load_json(plan_path)
            if (recovered.get("run_id") != run_id or recovered.get("workflow") != mode
                    or recovered.get("base") != supplied or recovered.get("fingerprint") != frozen["fingerprint"]
                    or recovered.get("options") != options or recovered.get("actions") != actions):
                raise ValidationError("Existing frozen plan cannot be resumed with changed inputs")
            frozen = recovered
        else:
            atomic_json(plan_path, frozen)
        record = {"format": FORMAT, "run_id": run_id, "workflow": mode, "base": supplied,
                  "fingerprint": fingerprint(root), "plan_ref": {"path": plan_relative, "sha256": _file_hash(plan_path)},
                  "status": "active", "created_at": utc_now(), "updated_at": utc_now(),
                  "receipts": {}, "in_flight": None, "blocker": None,
                  "authorization_evidence": refs,
                  "authority_note": "Evidence only; this record cannot grant permission or override current approval review."}
        if recurring:
            record["recurring_evidence_ref"] = RECURRING_REF
            record["repository_authority_evidence_ref"] = ROUTE_AUTHORIZATION_REF
            if delivery:
                record["reader_route_evidence_ref"] = ROUTE_AUTHORIZATION_REF
        atomic_json(target, record)
        return {**_summary(root, record, frozen, _file_hash(target), supplied), "created": True}


def begin(root, remote, *, action_id, expected_checkpoint):
    root = Path(root).resolve()
    supplied = snapshot(remote)
    with StateLock(root):
        record, plan, current_sha = _read(root)
        _guard(record, supplied, fingerprint(root))
        _verify_artifacts(root, record)
        action = _next(record, plan)
        if record.get("blocker") or not action or action["id"] != action_id:
            raise ValidationError("Action is blocked, completed, or out of order")
        if record.get("in_flight") == action_id:
            return {**_summary(root, record, plan, current_sha, supplied), "begun": False}
        if current_sha != _sha(expected_checkpoint, 64):
            raise ValidationError("Workflow checkpoint changed concurrently")
        record["in_flight"] = action_id
        record["updated_at"] = utc_now()
        atomic_json(safe_path(root, CURRENT), record)
        return {**_summary(root, record, plan, _file_hash(safe_path(root, CURRENT)), supplied), "begun": True}


def record_result(root, remote, *, action_id, expected_checkpoint, evidence, status="complete", previous_head=None):
    from .cli import read_state
    root = Path(root).resolve()
    supplied = snapshot(remote)
    reject_secrets(evidence)
    if not isinstance(evidence, dict) or status not in {"complete", "partial", "blocked", "skipped"}:
        raise ValidationError("Invalid workflow result")
    if len(json.dumps(evidence, ensure_ascii=True)) > 4096:
        raise ValidationError("Workflow evidence must contain bounded references, not full content")
    if "note" in evidence and (not isinstance(evidence["note"], str) or len(evidence["note"]) > 300):
        raise ValidationError("Workflow evidence note is too long")
    with StateLock(root):
        record, plan, current_sha = _read(root)
        result = {"status": status, "evidence": evidence}
        if action_id in record["receipts"]:
            if record["receipts"][action_id]["result"] != result:
                raise ValidationError("A completed action cannot be silently replaced")
            if record["status"] == "complete":
                if record.get("maintenance", {}).get("status") == "pending":
                    try:
                        _guard(record, supplied, fingerprint(root))
                    except (ValidationError, OSError) as exc:
                        return {**_summary(root, record, plan, current_sha, supplied), "recorded": False,
                                "maintenance_resume_blocked": str(exc)[:300]}
                    record = _completion_maintenance(root, record)
                    current_sha = _file_hash(safe_path(root, CURRENT))
            else:
                _guard(record, supplied, fingerprint(root))
            return {**_summary(root, record, plan, current_sha, supplied), "recorded": False}
        action = _next(record, plan)
        if not action or action["id"] != action_id or record.get("in_flight") != action_id:
            raise ValidationError("Begin the exact next action before recording a result")
        if current_sha != _sha(expected_checkpoint, 64):
            raise ValidationError("Workflow checkpoint changed concurrently")
        stage = action["stage"]
        if status == "skipped" and stage in {"build", "private_persistence"}:
            raise ValidationError("Build and repository persistence cannot be silently skipped")
        current = fingerprint(root)
        move_head = stage == "private_persistence" and status == "complete"
        _guard(record, supplied, current, allow_local_change=stage in {"acquisition", "delivery"}, allow_head_change=move_head)
        if stage != "build":
            _verify_artifacts(root, record)
        allowed = {"note"}
        if stage == "acquisition":
            allowed.add("run_id")
            if status in {"complete", "partial"} or "run_id" in evidence:
                if evidence.get("run_id") != action["ingest_run_id"]:
                    raise ValidationError("Acquisition receipt must reference its stable ingest run ID")
                canonical = read_state(root)
                run = next((x for x in canonical["runs"] if x["id"] == evidence["run_id"]), None)
                # A failed source attempt is a processed skip, never successful acquisition.
                expected_status = "failed" if status == "skipped" else status
                if (not run or run.get("purpose") != action["purpose"] or run.get("status") != expected_status
                        or run.get("collection_id") != action["collection_id"]):
                    raise ValidationError("Acquisition result does not match the canonical ingest run")
                if record["workflow"] == "feed" and run["source_id"] != action["target_id"]:
                    raise ValidationError("Acquisition source does not match its planned source")
                if status in {"blocked", "skipped"}:
                    allowed.add("ingest_ref")
                    _failed_ingest_evidence(root, action, record["workflow"], run, evidence, canonical)
            elif current != record["fingerprint"]:
                raise ValidationError("Changed acquisition state requires an actual ingest receipt")
        elif stage == "build" and status == "complete":
            allowed.add("artifact")
            _artifact(root, evidence.get("artifact"))
        elif stage == "private_persistence" and status == "complete":
            allowed.update({"commit", "tree_sha", "inventory_sha256"})
            if previous_head != record["base"]["head"]:
                raise ValidationError("Persistence receipt requires the exact previous-head lease")
            if evidence.get("commit") != supplied["head"] or evidence.get("tree_sha") != supplied["tree_sha"]:
                raise ValidationError("Persistence evidence does not match the reverified remote snapshot")
            _sha(evidence.get("inventory_sha256"), 64)
            record["base"] = supplied
        elif stage == "delivery" and status == "complete":
            allowed.update({"receipt_id", "verification_ref", "url"})
            _ref(evidence.get("verification_ref"))
            require_reader_configuration(root)
            require_reader_url(evidence.get("url"))
            receipt = next((x for x in read_state(root).get("publications", []) if x["id"] == evidence.get("receipt_id")), None)
            built = record["receipts"]["build"]["result"]["evidence"]["artifact"]["sha256"]
            if not receipt or receipt.get("feed_sha256") != built or receipt.get("url") != evidence.get("url"):
                raise ValidationError("Delivery requires an existing verified-deployment receipt")
        elif status not in {"blocked", "skipped"}:
            raise ValidationError("Only acquisition can record partial completion")
        if set(evidence) - allowed:
            raise ValidationError("Unexpected workflow evidence fields")
        if status == "blocked" and stage != "acquisition":
            record["blocker"] = evidence.get("note") or "Action blocked; inspect external approval or transport evidence"
            record["status"] = "blocked"
        else:
            record["receipts"][action_id] = {"stage": stage, "result": result, "recorded_at": utc_now()}
            record["in_flight"] = None
            record["blocker"] = None
            record["status"] = "active" if _next(record, plan) else "complete"
            record["fingerprint"] = current
        record["updated_at"] = utc_now()
        if record["status"] == "complete":
            record["maintenance"] = {"status": "pending", "trigger": "workflow_completion",
                                     "private_persistence_required": False}
        atomic_json(safe_path(root, CURRENT), record)
        if record["status"] == "complete":
            record = _completion_maintenance(root, record)
        return {**_summary(root, record, plan, _file_hash(safe_path(root, CURRENT)), supplied), "recorded": True}


def reconcile(root, remote, *, expected_checkpoint, evidence_ref, previous_head, unblock=False, supplement_run_ids=None):
    """Record a caller-reverified remote base; never execute or authorize the action."""
    root = Path(root).resolve()
    supplied = snapshot(remote)
    evidence_ref = _ref(evidence_ref)
    with StateLock(root):
        record, plan, current_sha = _read(root)
        if current_sha != _sha(expected_checkpoint, 64) or previous_head != record["base"]["head"]:
            raise ValidationError("Reconciliation requires the current checkpoint and previous head")
        current = fingerprint(root)
        if supplement_run_ids:
            # Explicitly recover only a pre-build, same-collection supplement tail.
            if (record["status"] != "active" or record["in_flight"] is not None
                    or (_next(record, plan) or {}).get("stage") != "build"):
                raise ValidationError("Supplement recovery is allowed only between acquisition and build")
            _guard(record, supplied, current, allow_local_change=True)
            from .cli import read_state
            canonical = read_state(root)
            planned = [a["ingest_run_id"] for a in plan["actions"] if a["stage"] == "acquisition"]
            runs = canonical["runs"]
            positions = [j for j, r in enumerate(runs) if r["id"] in planned]
            if len(positions) != len(planned):
                raise ValidationError("Missing planned acquisition receipts")
            tail = runs[max(positions) + 1:]
            if (not tail or len(set(supplement_run_ids)) != len(supplement_run_ids)
                    or set(supplement_run_ids) != {r["id"] for r in tail}
                    or any(r.get("purpose") != "supplement" or r.get("collection_id") != record["run_id"]
                           for r in tail)):
                raise ValidationError("Recovery must enumerate exactly the same-collection supplement tail")
            _verify_artifacts(root, record)
            record["fingerprint"] = current
            record["supplement_reconciliation"] = {"run_ids": sorted(supplement_run_ids), "evidence_ref": evidence_ref}
        else:
            _guard(record, supplied, current, allow_head_change=True)
        record["base"] = supplied
        record["last_reconciliation_evidence"] = evidence_ref
        if unblock:
            record["blocker"] = None
            record["status"] = "active" if _next(record, plan) else "complete"
            record["authorization_evidence"] = sorted(set(record["authorization_evidence"] + [evidence_ref]))[-20:]
        record["updated_at"] = utc_now()
        atomic_json(safe_path(root, CURRENT), record)
        return _summary(root, record, plan, _file_hash(safe_path(root, CURRENT)), supplied)

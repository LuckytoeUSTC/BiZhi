"""Storage deletion plans require current references and retained exact backups."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_publication_manifest as fixtures
from bizhiproof import maintenance
from bizhiproof.storage import atomic_json
from tools import publication_manifest as publication
from tools.prepare_transport import prepare_transport


class MaintenancePublicationTests(unittest.TestCase):
    setUp = fixtures.PublicationManifestTests.setUp
    write = fixtures.PublicationManifestTests.write
    remote = fixtures.PublicationManifestTests.remote
    row = fixtures.PublicationManifestTests.row

    def snapshot(self, base):
        return {"repository_full_name": "LuckytoeUSTC/BiZhi", "repository_id": 1482265102,
                "private": False, "branch": "main", "head": "b" * 40,
                "tree_sha": base["sha"], "tree": base["sha"]}

    def orphan(self, raw=b'{"id":"bilibili:dynamic:old","text":"old body"}\n'):
        digest = hashlib.sha256(raw).hexdigest()
        relative = "data/items/" + digest + ".json"
        self.write(relative, raw)
        return "bizhi-project/" + relative, raw

    def archived_item(self):
        target, raw = self.orphan()
        base = self.remote()
        base["tree"].append(self.row(target, raw))
        first = maintenance.run_maintenance(self.root, now="2026-01-01T00:00:00Z")
        self.assertEqual(first["deleted_local_files"], 0)
        second = maintenance.run_maintenance(self.root, now="2026-02-02T00:00:00Z")
        self.assertEqual(second["deleted_local_files"], 1)
        return base, target, raw

    def test_archived_canonical_deletion_and_complete_archive_are_in_same_tree(self):
        base, target, _ = self.archived_item()
        unrelated = self.row("personal/index.html")
        retained = self.row("bizhi-project/data/workflow/unproven.json")
        base["tree"].extend((unrelated, retained))
        plan = publication.prepare_plan(self.root, base)
        changes = {row["path"]: row for row in plan["tree_elements"]}
        self.assertIsNone(changes[target]["sha"])
        proof_row = plan["maintenance_deletions"][0]
        proof = json.loads((self.root / proof_row["archive_proof_path"][len("bizhi-project/"):]).read_bytes())
        self.assertEqual(changes[proof_row["archive_proof_path"]]["sha"], proof_row["archive_proof_sha"])
        for row in proof["archive_files"]:
            self.assertEqual(changes[row["path"]]["sha"], row["sha"])
        self.assertNotIn(unrelated["path"], changes)
        self.assertNotIn(retained["path"], changes)

    def test_changed_base_or_missing_backup_fails_closed(self):
        base, target, _ = self.archived_item()
        wrong = deepcopy(base)
        next(row for row in wrong["tree"] if row["path"] == target)["sha"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "base SHA changed"):
            publication.prepare_plan(self.root, wrong)
        proof = next((self.root / "data/maintenance/proofs").glob("*.json"))
        document = json.loads(proof.read_bytes())
        part = next(row for row in document["archive_files"] if "/parts/" in row["path"])
        (self.root / part["path"][len("bizhi-project/"):]).unlink()
        with self.assertRaisesRegex(ValueError, "retained blob"):
            publication.prepare_plan(self.root, base)

    def test_changed_state_skips_old_canonical_candidate_and_current_refs_stay_protected(self):
        base, target, raw = self.archived_item()
        self.write("data/state.json", b'{"items":{},"new_metadata":true}\n')
        plan = publication.prepare_plan(self.root, base)
        self.assertNotIn(target, [row["path"] for row in plan["tree_elements"] if row["sha"] is None])
        self.assertIn("candidate_state_index_changed", plan["summary"]["maintenance_blocked_reason"])
        self.assertEqual(plan["summary"]["missing_restore_candidates"], 1)

    def test_remote_only_public_is_deleted_and_canonical_requires_exact_restore(self):
        base = self.remote()
        old_public = "bizhi/data/items/" + "1" * 64 + ".json"
        old_source = "bizhi-project/data/items/" + "2" * 64 + ".json"
        base["tree"].extend((self.row(old_public), self.row(old_source), self.row("bizhi/old.js"),
                             self.row("archive/historical-items/manifest.json")))
        plan = publication.prepare_plan(self.root, base)
        self.assertEqual([row["path"] for row in plan["tree_elements"]], [old_public])
        self.assertEqual(plan["summary"]["maintenance_deleted_files"], 1)
        self.assertEqual([row["path"] for row in plan["missing_restore_candidates"]], [old_source])
        status = publication.maintenance_persistence_status(self.root, base, self.snapshot(base))
        self.assertEqual(status["pending_deletions"], 1)
        self.assertEqual(status["missing_restore_sample"][0]["sha"], self.row(old_source)["sha"])
        self.assertFalse(status["acknowledgment_written"])
        atomic_json(self.root / "config/retention.json", {"enabled": False})
        disabled = publication.prepare_plan(self.root, base)
        self.assertFalse(any(row["sha"] is None for row in disabled["tree_elements"]))

    def test_selected_transport_and_readonly_persistence_status_settle_without_ack(self):
        base, target, _ = self.archived_item()
        saved = {str(path.relative_to(self.root)): path.read_bytes()
                 for path in (self.root / "data/maintenance").rglob("*.json")}
        before = publication.maintenance_persistence_status(self.root, base, self.snapshot(base))
        self.assertTrue(before["private_persistence_required"])
        with tempfile.TemporaryDirectory() as directory:
            staging = Path(directory) / "frozen"
            result = prepare_transport(self.root, base, self.snapshot(base), staging)
            self.assertEqual(result["maintenance_deleted_files"], 1)
            final = json.loads((staging / "final-tree.json").read_bytes())
            self.assertIn({"path": target, "mode": "100644", "type": "blob", "sha": None}, final["tree_elements"])
            updated = {row["path"]: row for row in base["tree"]}
            for row in final["tree_elements"]:
                if row["sha"] is None:
                    updated.pop(row["path"])
                else:
                    updated[row["path"]] = row
            current = {**base, "sha": "c" * 40, "tree": list(updated.values())}
        settled = publication.maintenance_persistence_status(self.root, current, self.snapshot(current))
        self.assertFalse(settled["private_persistence_required"])
        self.assertEqual(settled["pending_deletions"], 0)
        self.assertEqual(saved, {str(path.relative_to(self.root)): path.read_bytes()
                                for path in (self.root / "data/maintenance").rglob("*.json")})
        with self.assertRaisesRegex(ValueError, "actual tree"):
            publication.maintenance_persistence_status(self.root, base, self.snapshot(current))

    def test_candidate_cannot_delete_other_evidence_or_escape_paths(self):
        base, _, _ = self.archived_item()
        original = maintenance.read_delete_candidates(self.root)
        for target in ("bizhi-project/data/workflow/runs/old.complete.json", "bizhi-project/data/maintenance/proofs/" + "a" * 64 + ".json",
                       "bizhi-project/data/items/../state.json", "personal/index.html"):
            changed = deepcopy(original)
            changed["candidates"][0]["path"] = target
            with self.subTest(target=target), patch.object(maintenance, "read_delete_candidates", return_value=changed):
                with self.assertRaises(ValueError):
                    publication.prepare_plan(self.root, base)

    def test_completed_plan_requires_matching_retained_receipts_and_both_ages(self):
        relative = "data/workflow/runs/old-run.plan.json"
        plan = {"run_id": "old-run", "workflow": "launch", "actions": [{"id": "persist", "stage": "private_persistence"}]}
        atomic_json(self.root / relative, plan)
        raw = (self.root / relative).read_bytes()
        receipt = {"format": "bizhi-workflow-progress-v1", "status": "complete", "run_id": "old-run", "workflow": "launch",
                   "updated_at": "2025-10-01T00:00:00Z", "in_flight": None,
                   "plan_ref": {"path": relative, "sha256": hashlib.sha256(raw).hexdigest()},
                   "receipts": {"persist": {"recorded_at": "2025-10-01T00:00:00Z", "result": {"status": "complete"}}}}
        receipt_relative = relative.replace(".plan.json", ".complete.json")
        atomic_json(self.root / receipt_relative, receipt)
        base = self.remote()
        maintenance.run_maintenance(self.root, now="2026-01-01T00:00:00Z")
        maintenance.run_maintenance(self.root, now="2026-02-02T00:00:00Z")
        result = publication.prepare_plan(self.root, base)
        removed = [row["path"] for row in result["tree_elements"] if row["sha"] is None]
        self.assertEqual(removed, ["bizhi-project/" + relative])
        self.assertTrue((self.root / receipt_relative).exists())
        receipt["receipts"] = {}
        atomic_json(self.root / receipt_relative, receipt)
        with self.assertRaisesRegex(ValueError, "retained blob"):
            publication.prepare_plan(self.root, base)

    def test_missing_restore_summary_remains_bounded_for_large_remote_inventory(self):
        base = self.remote()
        base["tree"].extend(self.row("bizhi-project/data/items/" + format(index, "064x") + ".json")
                            for index in range(3000))
        result = publication.maintenance_persistence_status(self.root, base, self.snapshot(base))
        self.assertEqual(result["missing_restore_candidates"], 3000)
        self.assertEqual(len(result["missing_restore_sample"]), 8)
        self.assertEqual(result["missing_restore_next_offset"], 8)
        self.assertLess(len(json.dumps(result)), 3000)

    def test_only_unreferenced_derived_metadata_pages_are_pruned(self):
        base, _, _ = self.archived_item()
        old_relative = "data/maintenance/pages/journal-records/" + "f" * 64 + ".json"
        old_target = "bizhi-project/" + old_relative
        orphan_page = b'{"unreferenced_crash_page":true}\n'
        self.write(old_relative, orphan_page)
        proof_target = "bizhi-project/data/maintenance/proofs/" + "e" * 64 + ".json"
        archive_target = "bizhi-project/data/maintenance/archives/old/manifest.json"
        current_pages = maintenance.maintenance_metadata_paths(self.root)
        base["tree"].extend((self.row(old_target, orphan_page), self.row(proof_target), self.row(archive_target)))
        plan = publication.prepare_plan(self.root, base)
        removed = {row["path"] for row in plan["tree_elements"] if row["sha"] is None}
        self.assertIn(old_target, removed)
        self.assertNotIn(proof_target, removed)
        self.assertNotIn(archive_target, removed)
        self.assertTrue(removed.isdisjoint("bizhi-project/" + path for path in current_pages))
        with self.assertRaisesRegex(ValueError, "Unreferenced maintenance"):
            publication.read_content(self.root, old_target, publication.git_blob_sha(orphan_page))

    def test_policy_change_during_proof_collection_invalidates_frozen_plan(self):
        base, _, _ = self.archived_item()
        original = maintenance.read_delete_candidates
        def changed(root):
            result = original(root)
            atomic_json(self.root / "config/retention.json", {"enabled": False})
            return result
        with patch.object(maintenance, "read_delete_candidates", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "generation changed"):
                publication.prepare_plan(self.root, base)

    def test_imported_archive_retains_regular_readme_and_restore_files_by_exact_sha(self):
        base, target, _ = self.archived_item()
        document = maintenance.read_delete_candidates(self.root)
        candidate = document["candidates"][0]
        proof_path = self.root / candidate["archive_proof_path"][len("bizhi-project/"):]
        proof = json.loads(proof_path.read_bytes())
        manifest = next(row["path"] for row in proof["archive_files"] if row["path"].endswith("/manifest.json"))
        old_prefix = manifest[:-len("manifest.json")]
        imported = []
        for row in proof["archive_files"]:
            copied = {**row, "path": "archive/historical-items/" + row["path"][len(old_prefix):]}
            imported.append(copied)
            base["tree"].append({"path": copied["path"], "type": "blob", "mode": "100644", "sha": copied["sha"]})
        for name, content, mode in (("README.md", b"Verified restoration instructions\n", "100644"),
                                    ("restore.py", b"# Restoration helper; never executed by the planner.\n", "100755")):
            path = "archive/historical-items/" + name
            imported.append({"path": path, "bytes": len(content), "sha": publication.git_blob_sha(content),
                             "sha256": hashlib.sha256(content).hexdigest()})
            base["tree"].append(self.row(path, content, mode=mode))
        proof["archive_files"] = imported
        proof["snapshot"] = {**self.snapshot(base), "verification": "caller_verified"}
        atomic_json(proof_path, proof)
        candidate["archive_proof_sha"] = publication.git_blob_sha(proof_path.read_bytes())
        with patch.object(maintenance, "read_delete_candidates", return_value=document):
            plan = publication.prepare_plan(self.root, base)
            self.assertIn(target, [row["path"] for row in plan["tree_elements"] if row["sha"] is None])
            changed = deepcopy(base)
            next(row for row in changed["tree"] if row["path"].endswith("/restore.py"))["mode"] = "120000"
            with self.assertRaisesRegex(ValueError, "retained blob"):
                publication.prepare_plan(self.root, changed)

    def test_active_inflight_and_orphan_workflows_defer_every_automatic_deletion(self):
        base, _, _ = self.archived_item()
        base["tree"].extend((self.row("bizhi/data/items/" + "a" * 64 + ".json"),
                             self.row("bizhi-project/data/maintenance/pages/journal-records/" + "b" * 64 + ".json")))
        self.assertEqual(publication.prepare_plan(self.root, base)["summary"]["maintenance_deleted_files"], 3)
        current = self.root / "data/workflow/current.json"
        for status, in_flight in (("active", None), ("blocked", None), ("complete", "persist")):
            atomic_json(current, {"format": "bizhi-workflow-progress-v1", "status": status, "in_flight": in_flight})
            with self.subTest(status=status, in_flight=in_flight):
                plan = publication.prepare_plan(self.root, base)
                self.assertEqual(plan["summary"]["maintenance_deleted_files"], 0)
                self.assertFalse(any(row["sha"] is None for row in plan["tree_elements"]))
                self.assertIn("workflow_", plan["summary"]["maintenance_blocked_reason"])
        current.unlink()
        atomic_json(self.root / "data/workflow/runs/unproven.plan.json", {"run_id": "unproven"})
        plan = publication.prepare_plan(self.root, base)
        self.assertEqual(plan["summary"]["maintenance_blocked_reason"], "unproven_workflow_plan")
        self.assertFalse(any(row["sha"] is None for row in plan["tree_elements"]))

    def test_completed_plan_with_explicit_blocked_source_can_be_archived(self):
        relative = "data/workflow/runs/partial-source.plan.json"
        actions = [{"id": "acquire", "stage": "acquisition"}, {"id": "persist", "stage": "private_persistence"}]
        plan = {"run_id": "partial-source", "workflow": "feed", "actions": actions}
        atomic_json(self.root / relative, plan)
        raw = (self.root / relative).read_bytes()
        receipt = {"format": "bizhi-workflow-progress-v1", "status": "complete", "run_id": "partial-source", "workflow": "feed",
                   "updated_at": "2025-10-01T00:00:00Z", "in_flight": None,
                   "plan_ref": {"path": relative, "sha256": hashlib.sha256(raw).hexdigest()},
                   "receipts": {"acquire": {"recorded_at": "2025-10-01T00:00:00Z", "result": {"status": "blocked"}},
                                "persist": {"recorded_at": "2025-10-01T00:00:00Z", "result": {"status": "complete"}}}}
        atomic_json(self.root / relative.replace(".plan.json", ".complete.json"), receipt)
        base = self.remote()
        maintenance.run_maintenance(self.root, now="2026-01-01T00:00:00Z")
        maintenance.run_maintenance(self.root, now="2026-02-02T00:00:00Z")
        plan = publication.prepare_plan(self.root, base)
        self.assertEqual([row["path"] for row in plan["tree_elements"] if row["sha"] is None], ["bizhi-project/" + relative])


if __name__ == "__main__":
    unittest.main()

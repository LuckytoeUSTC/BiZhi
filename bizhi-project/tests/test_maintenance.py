"""Reference retention, crash recovery and lossless archive proof regressions."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from bizhiproof import maintenance as m
from bizhiproof.public_bundle import write_public_bundle
from bizhiproof.safety import ValidationError
from bizhiproof.storage import StateLock, atomic_json, load_json, state_item_paths


START = datetime(2026, 12, 5, tzinfo=timezone.utc)


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "project"
        self.root.mkdir()
        self.state = {"schema_version": 1, "items": {"example:1": {"id": "example:1", "body": {"text": "old original"}}},
                      "runs": [{"id": "keep-run", "notes": "full history"}], "publications": [{"id": "keep-receipt"}]}
        atomic_json(self.root / "data/state.json", self.state)
        self.old = state_item_paths(self.root / "data/state.json")[0]
        self.old_raw = self.old.read_bytes()
        self.state["items"]["example:1"]["body"]["text"] = "current original"
        atomic_json(self.root / "data/state.json", self.state)
        self.current = state_item_paths(self.root / "data/state.json")[0]
        self.canonical_raw = (self.root / "data/state.json").read_bytes()

    def run_gc(self, days=0):
        return m.run_maintenance(self.root, now=START + timedelta(days=days))

    def journal(self):
        return m._journal(self.root)

    def rows(self):
        return m.read_delete_candidates(self.root)["candidates"]

    def old_key(self):
        return "bizhi-project/data/items/" + self.old.name

    def prove_old(self):
        self.run_gc()
        result = self.run_gc(30)
        row = self.rows()[0]
        proof_path = self.root / row["archive_proof_path"][len("bizhi-project/"):]
        proof = json.loads(proof_path.read_bytes())
        archive_directory = self.root / next(x["path"] for x in proof["archive_files"] if x["path"].endswith("/manifest.json"))[len("bizhi-project/"):]
        return result, row, proof, archive_directory.parent

    def test_grace_clock_ignores_file_age_and_preserves_all_logical_history(self):
        os.utime(self.old, (0, 0))
        planned = m.plan_maintenance(self.root, now=START)
        self.assertEqual(planned["candidates"], 0)
        self.assertFalse((self.root / m.JOURNAL).exists())
        first = self.run_gc()
        self.assertEqual(first["deleted_local_files"], 0)
        self.assertEqual(self.run_gc(29)["deleted_local_files"], 0)
        result = self.run_gc(30)
        self.assertEqual(result["deleted_local_files"], 1)
        self.assertEqual(result["reclaimed_bytes"], len(self.old_raw))
        self.assertEqual(result["persistence_status_basis"], "changes_in_this_invocation")
        self.assertFalse(result["remote_verified_by_helper"])
        self.assertFalse(self.old.exists())
        self.assertTrue(self.current.exists())
        self.assertEqual((self.root / "data/state.json").read_bytes(), self.canonical_raw)
        self.assertEqual(load_json(self.root / "data/state.json"), self.state)
        self.assertLess(len(json.dumps(result)), 2048)
        row = self.rows()[0]
        proof = json.loads((self.root / row["archive_proof_path"][len("bizhi-project/"):]).read_bytes())
        self.assertEqual(m.read_archived_member(self.root, proof, self.old_key()), self.old_raw)
        self.assertFalse(self.run_gc(31)["changed"])

    def test_reference_regain_resets_the_durable_clock(self):
        self.run_gc()
        old_state = deepcopy(self.state)
        old_state["items"]["example:1"]["body"]["text"] = "old original"
        atomic_json(self.root / "data/state.json", old_state)
        self.run_gc(10)
        self.assertNotIn(self.old_key(), self.journal()["records"])
        atomic_json(self.root / "data/state.json", self.state)
        self.run_gc(31)
        self.assertEqual(self.journal()["records"][self.old_key()]["first_unreferenced_at"], m._stamp(START + timedelta(days=31)))
        self.assertEqual(self.run_gc(40)["deleted_local_files"], 0)
        self.assertTrue(self.old.exists())
        self.assertEqual(self.run_gc(61)["deleted_local_files"], 1)

    def test_active_blocked_and_inflight_skip_without_creating_journal(self):
        for status, inflight in (("active", None), ("blocked", None), ("complete", "persist")):
            atomic_json(self.root / "data/workflow/current.json", {
                "format": "bizhi-workflow-progress-v1", "status": status, "in_flight": inflight})
            result = self.run_gc(200)
            self.assertEqual(result["status"], "skipped")
            self.assertFalse((self.root / m.JOURNAL).exists())
            self.assertTrue(self.old.exists())

    def test_missing_current_reference_and_symlink_abort_before_deletion(self):
        self.current.unlink()
        with self.assertRaises(ValidationError):
            self.run_gc(200)
        self.assertTrue(self.old.exists())
        self.assertFalse((self.root / m.JOURNAL).exists())
        atomic_json(self.root / "data/state.json", self.state)
        self.old.unlink()
        self.old.symlink_to(self.current)
        with self.assertRaisesRegex(ValidationError, "symlink"):
            self.run_gc(200)
        self.assertTrue(self.current.exists())

    def test_unknown_temporary_files_and_lock_inode_are_preserved(self):
        unrelated = self.root / "data/items/.someone-else.tmp"
        unrelated.write_bytes(b"keep")
        self.run_gc()
        lock = self.root / ".bizhi-state.lock"
        inode = lock.stat().st_ino
        self.run_gc(30)
        self.assertEqual(unrelated.read_bytes(), b"keep")
        self.assertEqual(lock.stat().st_ino, inode)
        with StateLock(self.root), self.assertRaisesRegex(ValidationError, "Another mutation"):
            self.run_gc(31)

    def test_public_obsolete_projection_is_immediately_reclaimed(self):
        write_public_bundle(self.root / "dist", {"items": [{"id": "x", "body": {"text": "old"}}]})
        old_public = next((self.root / "dist/data/items").glob("*.json"))
        write_public_bundle(self.root / "dist", {"items": [{"id": "x", "body": {"text": "new"}}]})
        result = self.run_gc()
        self.assertEqual(result["deleted_local_files"], 1)
        self.assertFalse(old_public.exists())
        self.assertTrue(self.old.exists())
        row = self.rows()[0]
        self.assertEqual(row["reason"], "obsolete_public_projection")
        self.assertIsNone(row["archive_proof_path"])

    def test_archive_readback_failure_preserves_raw_original(self):
        self.run_gc()
        with patch.object(m, "_verify_archive", side_effect=ValidationError("simulated archive corruption")):
            with self.assertRaisesRegex(ValidationError, "corruption"):
                self.run_gc(30)
        self.assertEqual(self.old.read_bytes(), self.old_raw)
        self.assertFalse(self.journal()["proofs"])
        self.assertFalse(self.rows())

    def test_reused_local_archive_must_still_exist_and_match_its_proof(self):
        _, _, _, directory = self.prove_old()
        self.old.write_bytes(self.old_raw)
        part = next((directory / "parts").glob("*.json"))
        original = part.read_bytes()
        part.write_bytes(original + b" ")
        with self.assertRaisesRegex(ValidationError, "archive bytes changed"):
            self.run_gc(31)
        self.assertEqual(self.old.read_bytes(), self.old_raw)
        part.write_bytes(original)
        part.unlink()
        with self.assertRaises((ValidationError, OSError)):
            self.run_gc(31)
        self.assertEqual(self.old.read_bytes(), self.old_raw)

    def test_archive_replacement_during_delete_is_detected(self):
        self.run_gc()
        original = m._unlink_verified
        def changed(root, row, generation):
            part = next((root / "data/maintenance/archives").glob("*/parts/*.json"))
            part.write_bytes(part.read_bytes() + b" ")
            return original(root, row, generation)
        with patch.object(m, "_unlink_verified", changed), self.assertRaisesRegex(ValidationError, "Archive or proof changed"):
            self.run_gc(30)
        self.assertEqual(self.old.read_bytes(), self.old_raw)

    def test_crash_after_unlink_recovers_receipt_without_losing_proof(self):
        self.run_gc()
        original = m._unlink_verified
        def interrupted(*args):
            original(*args)
            raise OSError("simulated process interruption")
        with patch.object(m, "_unlink_verified", interrupted), self.assertRaises(OSError):
            self.run_gc(30)
        self.assertFalse(self.old.exists())
        self.assertTrue(self.journal()["proofs"])
        self.assertFalse(self.journal()["records"][self.old_key()]["deleted_local"])
        result = self.run_gc(31)
        self.assertEqual(result["deleted_local_files"], 0)
        self.assertEqual(result["candidates"], 1)
        self.assertEqual(self.rows()[0]["expected_sha"], m._git(self.old_raw))
        self.assertFalse(self.run_gc(32)["changed"])

    def test_generation_race_stops_before_deletion(self):
        self.run_gc()
        original = m._unlink_verified
        def changed(root, row, generation):
            path = root / "data/state.json"
            path.write_bytes(path.read_bytes() + b" ")
            return original(root, row, generation)
        with patch.object(m, "_unlink_verified", changed), self.assertRaisesRegex(ValidationError, "generation changed"):
            self.run_gc(30)
        self.assertEqual(self.old.read_bytes(), self.old_raw)

    def test_deletion_and_new_archive_work_budgets_leave_pending(self):
        second = b'{"id":"another-old-item","body":"old"}\n'
        path = self.root / "data/items" / (hashlib.sha256(second).hexdigest() + ".json")
        path.write_bytes(second)
        atomic_json(self.root / "config/retention.json", {**m.DEFAULTS, "max_deletions_per_run": 1})
        self.run_gc()
        result = self.run_gc(30)
        self.assertEqual(result["deleted_local_files"], 1)
        self.assertEqual(result["next_pending"], 1)
        self.assertEqual(self.run_gc(31)["deleted_local_files"], 1)

    def test_large_lossless_archive_parts_stay_below_transport_cap(self):
        raw = json.dumps({"id": "large-old", "data": os.urandom(350000).hex()}, ensure_ascii=True).encode("ascii")
        path = self.root / "data/items" / (hashlib.sha256(raw).hexdigest() + ".json")
        path.write_bytes(raw)
        self.run_gc()
        result = self.run_gc(30)
        self.assertEqual(result["archived_files"], 2)
        parts = list((self.root / "data/maintenance/archives").glob("*/parts/*.json"))
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(x.stat().st_size < 240000 and x.read_bytes().isascii() for x in parts))
        row = next(x for x in self.rows() if x["path"].endswith(path.name))
        proof = json.loads((self.root / row["archive_proof_path"][len("bizhi-project/"):]).read_bytes())
        self.assertEqual(m.read_archived_member(self.root, proof, row["path"]), raw)

    def _external_archive(self):
        _, _, _, directory = self.prove_old()
        destination = self.root.parent / "verified-archive"
        shutil.copytree(directory, destination)
        (destination / "README.md").write_text("Archive verification fixture.\n", encoding="ascii")
        inventory = m._inventory(destination, "archive/historical-items")
        snapshot = {"repository_full_name": m.REPOSITORY, "repository_id": m.REPOSITORY_ID,
                    "private": False, "branch": "main", "head": "a" * 40, "tree_sha": "b" * 40}
        tree = {"sha": "b" * 40, "recursive": True, "truncated": False,
                "tree": [{"path": x["path"], "sha": x["sha"], "mode": "100644", "type": "blob"} for x in inventory]}
        other = self.root.parent / "imported-project"
        other.mkdir()
        atomic_json(other / "data/state.json", self.state)
        (other / "data/items" / self.old.name).write_bytes(self.old_raw)
        return other, destination, snapshot, tree

    def test_exact_remote_archive_import_allows_immediate_redundant_copy_removal(self):
        other, directory, snapshot, tree = self._external_archive()
        result = m.register_archive(other, directory, snapshot, tree, now=START)
        self.assertEqual(result["archived_files"], 1)
        self.assertFalse(m.register_archive(other, directory, snapshot, tree, now=START)["changed"])
        result = m.run_maintenance(other, now=START)
        self.assertEqual(result["deleted_local_files"], 1)
        self.assertFalse((other / "data/items" / self.old.name).exists())
        self.assertEqual(load_json(other / "data/state.json"), self.state)

    def test_saved_archive_visibility_remains_historical_evidence(self):
        from tools import publication_manifest as publication
        other, directory, snapshot, tree = self._external_archive()
        registered = m.register_archive(other, directory, snapshot, tree, now=START)
        original_path = other / registered["archive_proof_path"][len("bizhi-project/"):]
        original_bytes = original_path.read_bytes()
        original = json.loads(original_bytes)
        member = original["files"][0]
        for visibility in (True, False, "false", None):
            proof = deepcopy(original)
            proof["snapshot"]["private"] = visibility
            relative = "data/maintenance/proofs/" + m._sha(m._bytes(proof)) + ".json"
            atomic_json(other / relative, proof)
            raw = (other / relative).read_bytes()
            target = "bizhi-project/" + relative
            candidate = {"path": member["path"], "expected_sha": member["sha"], "bytes": member["bytes"],
                         "archive_proof_path": target, "archive_proof_sha": publication.git_blob_sha(raw)}
            remote = {row["path"]: row for row in tree["tree"]}
            remote[target] = {"path": target, "mode": "100644", "type": "blob", "sha": candidate["archive_proof_sha"]}
            if type(visibility) is bool:
                verified, retained_member = publication._proof_document(other, candidate, {}, remote, {})
                self.assertIs(verified["snapshot"]["private"], visibility)
                self.assertEqual(retained_member, member)
            else:
                with self.assertRaisesRegex(ValueError, "source snapshot evidence"):
                    publication._proof_document(other, candidate, {}, remote, {})
        self.assertEqual(original_path.read_bytes(), original_bytes)

    def test_archive_import_rejects_tree_identity_inventory_or_member_corruption(self):
        other, directory, snapshot, tree = self._external_archive()
        for changed in ({**snapshot, "private": True}, {**snapshot, "repository_id": 1},
                        {**snapshot, "branch": "gh-pages"}, {**snapshot, "branch": None}):
            with self.assertRaises(ValidationError):
                m.register_archive(other, directory, changed, tree)
        for changed in ({**tree, "truncated": True}, {**tree, "recursive": False}, {**tree, "tree": tree["tree"][:-1]}):
            with self.assertRaises(ValidationError):
                m.register_archive(other, directory, snapshot, changed)
        (directory / "README.md").write_text("Changed file not in tree.\n", encoding="ascii")
        with self.assertRaisesRegex(ValidationError, "Git blob"):
            m.register_archive(other, directory, snapshot, tree)
        manifest_path = directory / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest["files"][0]["sha"] = "0" * 40
        atomic_json(manifest_path, manifest)
        tree["tree"] = [{"path": x["path"], "sha": x["sha"], "mode": "100644", "type": "blob"}
                        for x in m._inventory(directory, "archive/historical-items")]
        with self.assertRaisesRegex(ValidationError, "member content"):
            m.register_archive(other, directory, snapshot, tree)
        self.assertFalse((other / m.JOURNAL).exists())
        self.assertTrue((other / "data/items" / self.old.name).exists())

    def _plan(self, name, *, completed=False, current=False):
        relative = "data/workflow/runs/" + name + ".plan.json"
        value = {"run_id": name, "workflow": "feed", "actions": [{"id": "build", "stage": "build"}]}
        atomic_json(self.root / relative, value)
        if completed or current:
            record = {"format": "bizhi-workflow-progress-v1", "run_id": name, "workflow": "feed",
                      "status": "complete", "in_flight": None, "blocker": None,
                      "updated_at": m._stamp(START - timedelta(days=60)),
                      "plan_ref": {"path": relative, "sha256": m._sha((self.root / relative).read_bytes())},
                      "receipts": {"build": {"recorded_at": m._stamp(START - timedelta(days=60)),
                                             "result": {"status": "complete"}}}}
            if completed:
                atomic_json(self.root / relative.replace(".plan.json", ".complete.json"), record)
            if current:
                atomic_json(self.root / "data/workflow/current.json", record)
        return self.root / relative

    def test_only_old_proven_completed_noncurrent_plans_are_archived(self):
        complete = self._plan("finished", completed=True)
        orphan = self._plan("unproven")
        current = self._plan("current", completed=True, current=True)
        blocked = self.run_gc()
        self.assertEqual(blocked["blocked_reason"], "unproven_workflow_plan")
        self.assertFalse((self.root / m.JOURNAL).exists())
        self._plan("unproven", completed=True)
        self.run_gc()
        self.assertTrue(complete.exists())
        result = self.run_gc(30)
        self.assertEqual(result["deleted_local_files"], 3)
        self.assertFalse(complete.exists())
        self.assertTrue(complete.with_name("finished.complete.json").exists())
        self.assertFalse(orphan.exists())
        self.assertTrue(current.exists())
        candidate = next(x for x in self.rows() if x["path"].endswith("/finished.plan.json"))
        proof = json.loads((self.root / candidate["archive_proof_path"][len("bizhi-project/"):]).read_bytes())
        plan = json.loads(m.read_archived_member(self.root, proof, candidate["path"]))
        self.assertEqual(plan["run_id"], "finished")
        self.assertEqual(candidate["completion_receipt_sha"], m._git(complete.with_name("finished.complete.json").read_bytes()))

    def test_changed_completion_proof_cannot_prune_a_plan(self):
        path = self._plan("finished", completed=True)
        self.run_gc()
        receipt_path = path.with_name("finished.complete.json")
        receipt = json.loads(receipt_path.read_bytes())
        receipt["receipts"] = {}
        atomic_json(receipt_path, receipt)
        result = self.run_gc(30)
        self.assertEqual(result["blocked_reason"], "unproven_workflow_plan")
        self.assertTrue(path.exists())

    def test_completed_workflow_can_retain_an_honest_blocked_acquisition_receipt(self):
        path = self._plan("finished", completed=True)
        plan = json.loads(path.read_bytes())
        plan["actions"].insert(0, {"id": "source-attempt", "stage": "acquisition"})
        atomic_json(path, plan)
        receipt_path = path.with_name("finished.complete.json")
        receipt = json.loads(receipt_path.read_bytes())
        receipt["plan_ref"]["sha256"] = m._sha(path.read_bytes())
        receipt["receipts"]["source-attempt"] = {"stage": "acquisition", "recorded_at": m._stamp(START - timedelta(days=60)),
                                                 "result": {"status": "blocked"}}
        atomic_json(receipt_path, receipt)
        self.assertEqual(self.run_gc()["status"], "complete")
        self.run_gc(30)
        self.assertFalse(path.exists())
        self.assertTrue(receipt_path.exists())

    def test_thousands_of_receipts_use_bounded_pages_and_prune_obsolete_pages(self):
        journal = {"format": "bizhi-storage-maintenance-v1", "proofs": {}, "records": {}}
        for index in range(3000):
            digest = hashlib.sha256(str(index).encode("ascii")).hexdigest()
            key = "bizhi/data/items/" + digest + ".json"
            journal["records"][key] = {"path": key, "sha": "a" * 40, "sha256": digest, "bytes": 5,
                                       "local_path": "dist/data/items/" + digest + ".json", "kind": "public",
                                       "first_unreferenced_at": m._stamp(START), "deleted_local": True}
        m._save_journal(self.root, journal)
        self.run_gc()
        self.assertEqual(len(self.rows()), 3000)
        original_pages = set((self.root / "data/maintenance/pages").glob("*/*.json"))
        updated = self.journal()
        for row in list(updated["records"].values())[:300]:
            row["first_unreferenced_at"] = m._stamp(START - timedelta(days=1))
        m._save_journal(self.root, updated)
        result = self.run_gc()
        self.assertGreater(result["metadata_pages_pruned"], 0)
        self.assertEqual(len(self.rows()), 3000)
        current_pages = set((self.root / "data/maintenance/pages").glob("*/*.json"))
        self.assertTrue(original_pages - current_pages)
        live = {self.root / path for path in m.maintenance_metadata_paths(self.root) if "/pages/" in path}
        self.assertEqual(current_pages, live)
        self.assertTrue(all(path.stat().st_size < 240000 for path in (self.root / "data/maintenance").rglob("*.json")))

    def test_crash_before_page_root_replacement_preserves_the_old_closure(self):
        self.run_gc()
        old_root = (self.root / m.JOURNAL).read_bytes()
        old_closure = m.maintenance_metadata_paths(self.root)
        journal = self.journal()
        journal["records"][self.old_key()]["first_unreferenced_at"] = m._stamp(START - timedelta(days=1))
        write = m._write
        def interrupted(root, relative, value):
            if relative == m.JOURNAL:
                raise OSError("interrupted before metadata root")
            return write(root, relative, value)
        with patch.object(m, "_write", interrupted), self.assertRaises(OSError):
            m._save_journal(self.root, journal)
        self.assertEqual((self.root / m.JOURNAL).read_bytes(), old_root)
        self.assertEqual(m.maintenance_metadata_paths(self.root), old_closure)
        self.assertGreater(m._prune_metadata_pages(self.root), 0)
        self.assertEqual(m.maintenance_metadata_paths(self.root), old_closure)
        self.assertEqual(self.old.read_bytes(), self.old_raw)

    def test_page_corruption_fails_closed(self):
        self.run_gc()
        page = next((self.root / "data/maintenance/pages/journal-records").glob("*.json"))
        page.write_bytes(page.read_bytes() + b" ")
        with self.assertRaisesRegex(ValidationError, "page hash mismatch"):
            self.run_gc(40)
        self.assertEqual(self.old.read_bytes(), self.old_raw)


if __name__ == "__main__":
    unittest.main()

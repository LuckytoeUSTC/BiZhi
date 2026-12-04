"""Interrupted work must not resume from changed files or stale remote bases."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools import checkpoint
from tools import publication_manifest as manifest


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.root = self.workspace / "project"
        self.root.mkdir()
        self.target = self.workspace / "private/checkpoint.json"
        for directory in manifest.SOURCE_DIRS:
            (self.root / directory).mkdir()
        for name in manifest.ROOT_FILES:
            self.write(name, name + "\n")
        self.state = {"schema_version": 1, "items": {"new": {}}, "runs": [],
                      "updated_at": "2026-12-03T09:00:00+00:00",
                      "publications": [{"id": "earlier", "item_count": 0, "feed_sha256": "0" * 64}]}
        self.write("data/state.json", json.dumps(self.state))
        self.write("config/sources.json", '{"sources": []}')
        self.write("dist/index.html", "ready artifact")
        self.write("dist/data/feed.json", '{"items": [{}], "tide": {"item_ids": ["new"]}}')
        self.base = {"sha": "a" * 40, "recursive": True, "truncated": False,
                     "tree": manifest.prepare_index(self.root)["files"]}
        self.head = "b" * 40

    def write(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="ascii")

    def capture(self, **options):
        return checkpoint.capture(self.root, self.base, self.head, self.target, **options)

    def verify(self, **options):
        return checkpoint.verify(self.root, self.base, self.head, self.target, **options)

    def test_snapshot_and_receipt_do_not_claim_backup_build_gate_or_live_delivery(self):
        original = (self.root / "data/state.json").read_bytes()
        record = self.capture()
        self.assertEqual(record["state"]["item_count"], 1)
        self.assertEqual(record["state"]["last_recorded_receipt"]["item_count"], 0)
        self.assertTrue(record["build"]["artifact_present"])
        self.assertFalse(any(record["assurances"].values()))
        self.assertNotIn("content", record["files"][0])
        self.assertEqual((self.root / "data/state.json").read_bytes(), original)
        self.assertTrue(self.verify()["valid"])

    def test_changed_state_and_new_source_fail_resume_without_overwriting_checkpoint(self):
        self.capture()
        saved = self.target.read_bytes()
        self.state["items"]["later"] = {}
        self.write("data/state.json", json.dumps(self.state))
        self.write("tools/later.py", "pass\n")
        result = self.verify()
        self.assertFalse(result["valid"])
        self.assertIn("bizhi-project/data/state.json", result["changed"])
        self.assertIn("bizhi-project/tools/later.py", result["added"])
        self.assertEqual(self.target.read_bytes(), saved)

    def test_corrupt_state_or_missing_build_fails_resume(self):
        self.capture()
        self.write("data/state.json", '{"items":')
        with self.assertRaises(ValueError):
            self.verify()
        self.write("data/state.json", json.dumps(self.state))
        self.write("dist/data/feed.json", '{"items": [], "tide": "invalid"}')
        with self.assertRaisesRegex(ValueError, "Tide must be an object"):
            self.verify()
        (self.root / "dist/data/feed.json").unlink()
        with self.assertRaisesRegex(ValueError, "missing data/feed.json"):
            self.verify()

    def test_missing_source_is_reported_and_changed_remote_base_requires_reconciliation(self):
        self.write("tools/existing.py", "pass\n")
        self.capture()
        (self.root / "tools/existing.py").unlink()
        self.assertEqual(self.verify()["missing"], ["bizhi-project/tools/existing.py"])
        self.write("tools/existing.py", "pass\n")
        result = checkpoint.verify(self.root, self.base, "c" * 40, self.target)
        self.assertFalse(result["valid"])
        self.assertFalse(result["base_matches"])
        other_tree = {**self.base, "sha": "d" * 40}
        self.assertFalse(checkpoint.verify(self.root, other_tree, self.head, self.target)["valid"])

    def test_source_only_checkpoint_does_not_require_or_claim_a_build(self):
        shutil.rmtree(self.root / "dist")
        record = self.capture()
        self.assertFalse(record["build"]["artifact_present"])
        self.assertTrue(self.verify()["valid"])
        self.write("dist/index.html", "new artifact")
        self.write("dist/data/feed.json", '{"items": []}')
        self.assertFalse(self.verify()["valid"])

    def test_sharded_state_and_public_index_bind_current_item_files(self):
        item = {"id": "new", "title": "current"}
        raw = json.dumps(item, sort_keys=True)
        digest = hashlib.sha256(raw.encode("ascii")).hexdigest()
        ref = {"path": "items/" + digest + ".json", "sha256": digest}
        self.write("data/" + ref["path"], raw)
        self.write("dist/data/" + ref["path"], raw)
        stale = "items/" + "0" * 64 + ".json"
        self.write("data/" + stale, "old evidence")
        self.write("dist/data/" + stale, "old artifact")
        state = {**self.state, "items": {"new": ref},
                 "_storage": {"format": "bizhiproof-item-shards-v1", "deliveries": {"new": []}}}
        self.write("data/state.json", json.dumps(state))
        self.write("dist/data/feed.json", json.dumps({
            "storage_format": "bizhi-public-bundle-v1", "items": [{"id": "new", "title": "current", "content_ref": ref}],
            "tide": {"item_ids": ["new"]}}))
        record = self.capture()
        self.assertEqual(record["state"]["item_count"], 1)
        self.assertEqual(record["build"]["item_count"], 1)
        paths = {entry["path"] for entry in record["files"]}
        self.assertIn("bizhi-project/data/" + ref["path"], paths)
        self.assertIn("bizhi/data/" + ref["path"], paths)
        self.assertNotIn("bizhi-project/data/" + stale, paths)
        self.assertNotIn("bizhi/data/" + stale, paths)
        self.assertTrue(self.verify()["valid"])
        shutil.rmtree(self.root / "dist")
        source_only = self.capture()
        self.assertFalse(source_only["build"]["artifact_present"])
        self.assertIn("bizhi-project/data/" + ref["path"], {entry["path"] for entry in source_only["files"]})
        self.write("data/" + ref["path"], raw + " ")
        with self.assertRaises(ValueError):
            self.verify()

    def test_private_metadata_and_complete_tree_are_required(self):
        for target in (self.root / "data/checkpoint.json", self.root / "dist/checkpoint.json"):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "outside the project"):
                checkpoint.capture(self.root, self.base, self.head, target)
            self.assertFalse(target.exists())
        incomplete = deepcopy(self.base)
        incomplete["truncated"] = True
        with self.assertRaisesRegex(ValueError, "complete recursive"):
            checkpoint.capture(self.root, incomplete, self.head, self.target)
        self.assertFalse(self.target.exists())

    def test_cli_capture_verify_and_stale_resume_exit_codes(self):
        base_path = self.workspace / "remote-tree.json"
        base_path.write_text(json.dumps(self.base), encoding="ascii")
        command = [sys.executable, "-B", checkpoint.__file__, "--root", str(self.root),
                   "--base-tree", str(base_path), "--remote-head", self.head,
                   "--file", str(self.target)]
        captured = subprocess.run([*command, "--mode", "capture"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(captured.stdout)["mode"], "capture")
        verified = subprocess.run([*command, "--mode", "verify"], capture_output=True, text=True, check=True)
        self.assertTrue(json.loads(verified.stdout)["valid"])
        self.write("config/sources.json", '{"sources": [{"id": "new"}]}')
        stale = subprocess.run([*command, "--mode", "verify"], capture_output=True, text=True, check=False)
        self.assertEqual(stale.returncode, 2)
        self.assertIn("bizhi-project/config/sources.json", json.loads(stale.stdout)["changed"])
        collision = [sys.executable, "-B", checkpoint.__file__, "--root", str(self.root),
                     "--base-tree", str(base_path), "--remote-head", self.head,
                     "--file", str(base_path), "--mode", "capture"]
        rejected = subprocess.run(collision, capture_output=True, text=True, check=False)
        self.assertEqual(rejected.returncode, 1)
        self.assertIn("cannot replace", rejected.stderr)
        self.assertEqual(json.loads(base_path.read_text(encoding="ascii")), self.base)


if __name__ == "__main__":
    unittest.main()

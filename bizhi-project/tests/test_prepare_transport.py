"""Frozen transport requests bind exact source bytes and a public main base tree."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_publication_manifest as fixtures
from tools import publication_manifest as publication
from tools.prepare_transport import prepare_transport


class PrepareTransportTests(unittest.TestCase):
    setUp = fixtures.PublicationManifestTests.setUp
    write = fixtures.PublicationManifestTests.write
    remote = fixtures.PublicationManifestTests.remote

    def snapshot(self):
        return {"repository_full_name": "LuckytoeUSTC/BiZhi", "repository_id": 1482265102,
                "private": False, "branch": "main", "head": "b" * 40, "tree": "a" * 40}

    def test_unique_blobs_fit_serialized_budget_and_final_tree_preserves_base(self):
        base = self.remote()
        raw = (b'const escaped = "\\\\value";\n' * 80)
        self.write("web/app.js", raw)
        self.write("dist/app.js", raw)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "checkpoint"
            result = prepare_transport(self.root, base, self.snapshot(), target, max_request_bytes=5000)
            self.assertEqual(result["upload_blobs"], 1)
            request_path = next((target / "batches").glob("*.json"))
            self.assertLessEqual(request_path.stat().st_size, 5000)
            request = json.loads(request_path.read_bytes())
            self.assertEqual(len(request["tree_elements"]), 1)
            self.assertEqual(request["tree_elements"][0]["content"].encode("ascii"), raw)
            final = json.loads((target / "final-tree.json").read_bytes())
            self.assertEqual(final["base_tree_sha"], base["sha"])
            self.assertEqual(len(final["tree_elements"]), 2)
            self.assertFalse(any("content" in entry for entry in final["tree_elements"]))
            self.assertEqual(result["snapshot_verification"], "caller_verified")
            self.assertIs(result["snapshot"]["private"], False)
            self.assertEqual(result["snapshot"]["branch"], "main")

    def test_small_batch_target_isolates_large_blob_and_preserves_content(self):
        base = self.remote()
        self.write("web/app.js", b"a" * 12000)
        self.write("web/index.html", b"b" * 12000)
        self.write("README.md", b"c" * 40000)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "checkpoint"
            result = prepare_transport(self.root, base, self.snapshot(), target)
            self.assertEqual(result["batch_target_bytes"], 18000)
            self.assertEqual(result["batch_count"], 3)
            batches = [json.loads(p.read_bytes())["tree_elements"]
                       for p in sorted((target / "batches").glob("*.json"))]
            self.assertTrue(all(len(batch) == 1 for batch in batches))
            self.assertEqual(sorted(len(batch[0]["content"]) for batch in batches),
                             [12000, 12000, 40000])

    def test_existing_checkpoint_and_untrusted_destination_are_never_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "checkpoint"
            target.mkdir()
            (target / "proof.json").write_text("preserve", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "existing checkpoints"):
                prepare_transport(self.root, self.remote(), self.snapshot(), target)
            self.assertEqual((target / "proof.json").read_text(), "preserve")
            for field, value in (("private", True), ("repository_id", 0), ("tree", "c" * 40),
                                 ("branch", "gh-pages"), ("branch", None),
                                 ("repository_full_name", "LuckytoeUSTC/luckytoeustc.github.io")):
                wrong = {**self.snapshot(), field: value}
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "caller-verified"):
                    prepare_transport(self.root, self.remote(), wrong, Path(directory) / "new")

    def test_content_change_fails_without_publishing_partial_checkpoint(self):
        base = self.remote()
        self.write("web/app.js", b"changed\n")
        original = publication.read_content

        def changed(*args, **kwargs):
            self.write("web/app.js", b"changed again\n")
            return original(*args, **kwargs)

        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "new"
            with patch.object(publication, "read_content", side_effect=changed):
                with self.assertRaisesRegex(ValueError, "changed after planning"):
                    prepare_transport(self.root, base, self.snapshot(), target)
            self.assertFalse(target.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])

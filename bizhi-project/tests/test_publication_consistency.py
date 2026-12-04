"""Publication inventories must not mix state or build generations."""

import unittest
from unittest.mock import patch

from bizhiproof.safety import ValidationError
from bizhiproof.storage import StateLock
import test_publication_manifest as fixtures
from tools import publication_manifest as manifest


class PublicationConsistencyTests(unittest.TestCase):
    setUp = fixtures.PublicationManifestTests.setUp
    write = fixtures.PublicationManifestTests.write

    def test_manifest_and_content_refuse_an_active_writer(self):
        target = "bizhi-project/README.md"
        expected = manifest.git_blob_sha((self.root / "README.md").read_bytes())
        with StateLock(self.root):
            with self.assertRaisesRegex(ValidationError, "Another mutation"):
                manifest.prepare_index(self.root)
            with self.assertRaisesRegex(ValidationError, "Another mutation"):
                manifest.read_content(self.root, target, expected)

    def test_unlocked_index_change_during_collection_fails_closed(self):
        original = manifest._paths

        def racing_paths(*args):
            for entry in original(*args):
                yield entry
                if entry[1] == "bizhi-project/data/state.json":
                    self.write("data/state.json", b'{"items": {}, "generation": 2}\n')

        with patch.object(manifest, "_paths", side_effect=racing_paths):
            with self.assertRaisesRegex(ValueError, "generation changed"):
                manifest.prepare_index(self.root)

    def test_build_directory_swap_during_content_read_fails_closed(self):
        original = manifest._read_content_locked
        target = "bizhi/app.js"
        expected = manifest.git_blob_sha((self.root / "dist/app.js").read_bytes())

        def racing_read(*args):
            result = original(*args)
            (self.root / "dist").rename(self.root / "previous")
            self.write("dist/index.html", b"replacement\n")
            self.write("dist/data/feed.json", b'{"items": []}\n')
            return result

        with patch.object(manifest, "_read_content_locked", side_effect=racing_read):
            with self.assertRaisesRegex(ValueError, "generation changed"):
                manifest.read_content(self.root, target, expected)

    def test_runtime_artifacts_are_excluded_but_durable_workflow_remains(self):
        self.write("data/.state.json.interrupted.json", b"{}")
        self.write("data/workflow/pending.tmp", b"{}")
        self.write("data/workflow/current.json", b"{}")
        self.write("data/workflow/runs/collection.plan.json", b"{}")
        paths = {row["path"] for row in manifest.prepare_index(self.root)["files"]}
        self.assertIn("bizhi-project/data/workflow/current.json", paths)
        self.assertIn("bizhi-project/data/workflow/runs/collection.plan.json", paths)
        self.assertFalse(any("interrupted" in path or path.endswith(".tmp") for path in paths))
        with self.assertRaisesRegex(ValueError, "allowlist"):
            manifest.read_content(self.root, "bizhi-project/data/.state.json.interrupted.json",
                                  manifest.git_blob_sha(b"{}"))

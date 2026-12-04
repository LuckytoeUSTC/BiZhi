"""Only the verified public projection may enter the Site output."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from bizhiproof.model import new_state, public_feed
from bizhiproof.public_bundle import write_public_bundle
from bizhiproof.safety import ValidationError
from tools.prepare_site import prepare_site


class PrepareSiteTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        self.root, self.site = base / "project", base / "site"
        self.root.mkdir()
        (self.site / ".openai").mkdir(parents=True)
        self.manifest = self.site / ".openai/hosting.json"
        self.manifest.write_text('{"project_id":"test-site"}', encoding="ascii")
        (self.site / ".git").mkdir()
        (self.site / ".git/config").write_text("preserve", encoding="ascii")
        result = write_public_bundle(self.root / "dist", public_feed(new_state(), []))
        self.digest = result["feed_sha256"]
        for name in ("index.html", "app.js", "styles.css"):
            (self.root / "dist" / name).write_text("reader", encoding="ascii")

    def test_exact_projection_replaces_dist_and_preserves_site_metadata(self):
        (self.site / "dist").mkdir()
        (self.site / "dist/obsolete.json").write_text("old", encoding="ascii")
        before = self.manifest.read_bytes()
        result = prepare_site(self.root, self.site, self.digest, "test-site")
        self.assertEqual(result["files"], 4)
        self.assertFalse(result["deployed"])
        self.assertFalse((self.site / "dist/obsolete.json").exists())
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertEqual((self.site / ".git/config").read_text(), "preserve")
        self.assertEqual(hashlib.sha256((self.site / "dist/data/feed.json").read_bytes()).hexdigest(), self.digest)

    def test_contamination_is_rejected_before_destination_changes(self):
        (self.root / "dist/config").mkdir()
        (self.root / "dist/config/creator-permissions.json").write_text("{}", encoding="ascii")
        with self.assertRaisesRegex(ValidationError, "public allowlist"):
            prepare_site(self.root, self.site, self.digest, "test-site")
        self.assertFalse((self.site / "dist").exists())

    def test_wrong_feed_wrong_site_and_overlapping_paths_fail_closed(self):
        for digest, site_id in (("0" * 64, "test-site"), (self.digest, "wrong-site")):
            with self.subTest(site=site_id), self.assertRaises(ValidationError):
                prepare_site(self.root, self.site, digest, site_id)
        with self.assertRaisesRegex(ValidationError, "separate"):
            prepare_site(self.root, self.root, self.digest, "test-site")
        self.assertFalse((self.site / "dist").exists())

    def test_symlinked_public_asset_is_rejected(self):
        asset = self.root / "dist/app.js"
        asset.unlink()
        asset.symlink_to(self.site / ".git/config")
        with self.assertRaisesRegex(ValidationError, "symlink"):
            prepare_site(self.root, self.site, self.digest, "test-site")
        self.assertFalse((self.site / "dist").exists())

    def test_valid_hash_cannot_authorize_private_runtime_metadata(self):
        path = self.root / "dist/data/feed.json"
        index = json.loads(path.read_bytes())
        index["sources"] = [{"id": "private-source", "comment_policy": {"internal": "notes"}}]
        raw = json.dumps(index, ensure_ascii=True).encode("ascii")
        path.write_bytes(raw)
        with self.assertRaisesRegex(ValidationError, "internal acquisition metadata"):
            prepare_site(self.root, self.site, hashlib.sha256(raw).hexdigest(), "test-site")
        self.assertFalse((self.site / "dist").exists())


if __name__ == "__main__":
    unittest.main()

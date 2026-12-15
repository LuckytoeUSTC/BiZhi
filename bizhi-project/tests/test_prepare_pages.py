"""Independent Pages uses only the public repository reader branch root."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bizhiproof.cli import build_site, initialize
from bizhiproof.deployment import READER_ROUTE, READER_URL
from bizhiproof.storage import atomic_json
from tools import prepare_pages as pages
from tools import publication_manifest as publication


class PreparePagesTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.parent = Path(temporary.name)
        self.root = self.parent / "project"
        self.root.mkdir()
        initialize(self.root)
        atomic_json(self.root / "config/deployment.json", dict(READER_ROUTE, reader_url=READER_URL))
        (self.root / "web").mkdir()
        for name in ("index.html", "app.js", "styles.css"):
            (self.root / "web" / name).write_text("reader\n", encoding="ascii")
        self.digest = build_site(self.root)["feed_sha256"]
        self.tree = {"sha": "a" * 40, "recursive": True, "truncated": False,
                     "tree": [self.row("index.html", b"previous reader\n"),
                              self.row("old.js", b"obsolete reader asset\n"),
                              self.row(".nojekyll", b"")]}
        self.snapshot = {"repository_full_name": pages.REPOSITORY, "repository_id": pages.REPOSITORY_ID,
                         "private": False, "branch": "gh-pages", "prefix": "", "head": "b" * 40,
                         "tree": self.tree["sha"], "tree_sha": self.tree["sha"]}
        self.stage = self.parent / "frozen"

    def row(self, path, raw=b"old\n", mode="100644", kind="blob"):
        return {"path": path, "mode": mode, "type": kind, "sha": publication.git_blob_sha(raw)}

    def prepare(self, **options):
        return pages.prepare_pages(self.root, self.tree, self.snapshot, self.stage, self.digest, **options)

    def test_exact_public_projection_owns_only_reader_branch_and_is_noop_after_apply(self):
        state = (self.root / "data/state.json").read_bytes()
        result = self.prepare()
        self.assertEqual(result["format"], "bizhi-frozen-pages-transport-v1")
        self.assertEqual(result["snapshot"]["private"], False)
        self.assertEqual(result["snapshot"]["branch"], "gh-pages")
        self.assertEqual(result["expected_head"], self.snapshot["head"])
        self.assertEqual(result["plan_summary"]["files"], 5)
        self.assertEqual(result["plan_summary"]["prefix"], "")
        self.assertTrue(result["plan_summary"]["canonical_repository_public"])
        self.assertFalse(result["plan_summary"]["canonical_data_in_reader"])
        final = json.loads((self.stage / "final-tree.json").read_bytes())
        self.assertEqual(final["base_tree_sha"], self.tree["sha"])
        self.assertTrue(all(not row["path"].startswith("bizhi/") for row in final["tree_elements"]))
        expected = json.loads((self.stage / "expected-files.json").read_bytes())
        self.assertEqual({row["path"] for row in expected},
                         {".nojekyll", "index.html", "app.js", "styles.css", "data/feed.json"})
        self.assertEqual(next(row["sha"] for row in expected if row["path"] == ".nojekyll"),
                         publication.git_blob_sha(b""))
        self.tree["tree"] = expected
        self.stage = self.parent / "again"
        repeated = self.prepare()
        self.assertTrue(repeated["noop"])
        self.assertEqual(repeated["batch_count"], 0)
        self.assertEqual((self.root / "data/state.json").read_bytes(), state)

    def test_wrong_repository_visibility_branch_prefix_or_tree_never_creates_stage(self):
        original = dict(self.snapshot)
        for key, value in (("repository_full_name", "LuckytoeUSTC/luckytoeustc.github.io"), ("repository_id", 1450026826),
                           ("private", True), ("branch", "main"), ("prefix", "bizhi/"),
                           ("path_prefix", "bizhi/"),
                           ("tree", "c" * 40), ("head", "not-a-sha")):
            with self.subTest(key=key):
                self.snapshot = {**original, key: value}
                with self.assertRaises(ValueError):
                    self.prepare()
                self.assertFalse(self.stage.exists())
        self.snapshot = original
        self.tree["truncated"] = True
        with self.assertRaises(ValueError):
            self.prepare()

    def test_legacy_deployment_configuration_is_rejected_before_staging(self):
        route = dict(READER_ROUTE, reader_url=READER_URL)
        route.update(repository_full_name="LuckytoeUSTC/luckytoeustc.github.io", repository_id=1450026826,
                     branch="main", path_prefix="bizhi/", required_visibility="public",
                     reader_url="https://luckytoeustc.github.io/bizhi/")
        atomic_json(self.root / "config/deployment.json", route)
        with self.assertRaisesRegex(ValueError, "independent BiZhi"):
            self.prepare()
        self.assertFalse(self.stage.exists())

    def test_private_files_cannot_enter_public_assets_even_with_valid_feed_hash(self):
        private = self.root / "dist/config/authorization.json"
        private.parent.mkdir()
        private.write_text('{"private_instruction":"preserve"}', encoding="ascii")
        with self.assertRaisesRegex(ValueError, "public allowlist"):
            self.prepare()
        self.assertFalse(self.stage.exists())
        private.unlink()
        feed = self.root / "dist/data/feed.json"
        document = json.loads(feed.read_bytes())
        document["internal_workflow"] = {"receipts": ["private"]}
        feed.write_text(json.dumps(document), encoding="ascii")
        self.digest = hashlib.sha256(feed.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "internal acquisition metadata"):
            self.prepare()
        self.assertFalse(self.stage.exists())

    def test_valid_public_schema_with_noncurrent_payload_is_rejected(self):
        feed = self.root / "dist/data/feed.json"
        document = json.loads(feed.read_bytes())
        document["sources"] = []
        feed.write_text(json.dumps(document), encoding="ascii")
        self.digest = hashlib.sha256(feed.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "current canonical public projection"):
            self.prepare()

    def test_stale_reader_branch_assets_delete_by_exact_base_sha(self):
        stale = [self.row("old-reader.js"), self.row("data/items/" + "e" * 64 + ".json"),
                 self.row("bizhi/data/obsolete.json"), self.row("bizhi-project/data/state.json")]
        self.tree["tree"].extend(stale)
        result = self.prepare()
        self.assertEqual(result["plan_summary"]["deleted_files"], 5)
        plan = json.loads((self.stage / "plan.json").read_bytes())
        expected_deleted = [self.row("old.js", b"obsolete reader asset\n"), *stale]
        self.assertEqual({row["path"]: row["expected_sha"] for row in plan["deletions"]},
                         {row["path"]: row["sha"] for row in expected_deleted})
        expected = json.loads((self.stage / "expected-files.json").read_bytes())
        self.assertFalse(any(row["path"].startswith(("bizhi/", "bizhi-project/")) for row in expected))

    def test_existing_blob_reused_and_requests_support_large_files_with_escaped_budget(self):
        raw = b"const a = 1;\n" * 21000
        (self.root / "dist/app.js").write_bytes(raw)
        self.assertGreater(len(raw), 256 * 1024)
        self.tree["tree"].append(self.row("existing/style.txt", b"reader\n"))
        result = self.prepare()
        self.assertLessEqual(result["batch_count"], 2)
        contents = []
        for path in (self.stage / "batches").glob("*.json"):
            self.assertLessEqual(path.stat().st_size, 350000)
            request = json.loads(path.read_bytes())
            self.assertEqual(request["repository_full_name"], pages.REPOSITORY)
            contents.extend(request["tree_elements"])
        self.assertEqual(next(row["content"].encode("ascii") for row in contents if row["path"] == "app.js"), raw)
        self.assertNotIn("styles.css", [row["path"] for row in contents])

    def test_budget_failure_symlink_and_parent_conflicts_leave_no_partial_checkpoint(self):
        with self.assertRaisesRegex(ValueError, "byte limit"):
            self.prepare(max_request_bytes=512)
        self.assertFalse(self.stage.exists())
        asset = self.root / "dist/app.js"
        asset.unlink()
        asset.symlink_to(self.root / "data/state.json")
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.prepare()
        asset.unlink()
        asset.write_text("reader\n", encoding="ascii")
        self.tree["tree"].append(self.row("data"))
        with self.assertRaisesRegex(ValueError, "parent"):
            self.prepare()
        self.assertFalse(self.stage.exists())

    def test_explicit_request_limit_accepts_exact_500000_bytes_and_rejects_overflow(self):
        request = {"repository_full_name": pages.REPOSITORY, "tree_elements": [
            {"path": "app.js", "mode": "100644", "type": "blob", "content": ""}]}
        overhead = len((json.dumps(request, ensure_ascii=True, sort_keys=True,
                                   separators=(",", ":")) + "\n").encode("ascii"))
        content = "\\" * ((500000 - overhead) // 2) + "x" * ((500000 - overhead) % 2)
        asset = self.root / "dist/app.js"
        asset.write_text(content, encoding="ascii")
        self.assertLess(asset.stat().st_size, 350000)
        with self.assertRaisesRegex(ValueError, "request byte limit"):
            self.prepare()
        self.assertFalse(self.stage.exists())
        result = self.prepare(max_request_bytes=500000)
        self.assertEqual(result["max_request_bytes"], 500000)
        self.assertEqual(result["expected_head"], self.snapshot["head"])
        matching = []
        for path in (self.stage / "batches").glob("*.json"):
            self.assertLessEqual(path.stat().st_size, 500000)
            batch = json.loads(path.read_bytes())
            for entry in batch["tree_elements"]:
                if entry["path"] == "app.js":
                    matching.append((path.stat().st_size, entry["content"]))
        self.assertEqual(matching, [(500000, content)])
        self.stage = self.parent / "rejected"
        for limit in (499999, 500001, True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                self.prepare(max_request_bytes=limit)
            self.assertFalse(self.stage.exists())
        asset.write_text(content + "x", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "request byte limit"):
            self.prepare(max_request_bytes=500000)
        self.assertFalse(self.stage.exists())

    def test_same_repository_verified_main_blobs_skip_upload(self):
        raw = b"a" * 600000
        (self.root / "dist/app.js").write_bytes(raw)
        snapshot = {**self.snapshot, "branch": "main", "tree": "d" * 40, "tree_sha": "d" * 40}
        tree = {"sha": "d" * 40, "recursive": True, "truncated": False,
                "tree": [self.row("bizhi/app.js", raw)]}
        with self.assertRaisesRegex(ValueError, "request byte limit"):
            self.prepare()
        result = self.prepare(main_snapshot=snapshot, main_tree=tree)
        plan = json.loads((self.stage / "final-tree.json").read_bytes())
        self.assertTrue(any(row["path"] == "app.js" and row["sha"] == publication.git_blob_sha(raw)
                            for row in plan["tree_elements"]))
        self.assertFalse(any(row["path"] == "app.js" for p in (self.stage / "batches").glob("*.json")
                             for row in json.loads(p.read_bytes())["tree_elements"]))
        self.stage = self.parent / "wrong"
        with self.assertRaisesRegex(ValueError, "same verified public repository"):
            self.prepare(main_snapshot={**snapshot, "branch": "gh-pages"}, main_tree=tree)

    def test_asset_change_during_freeze_fails_and_does_not_overwrite_previous_stage(self):
        original = pages._plan
        def changed(*args):
            result = original(*args)
            (self.root / "dist/app.js").write_text("concurrent change", encoding="ascii")
            return result
        with patch.object(pages, "_plan", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "asset changed"):
                self.prepare()
        self.assertFalse(self.stage.exists())
        self.stage.mkdir()
        (self.stage / "keep.json").write_text("preserve", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "existing checkpoints"):
            self.prepare()
        self.assertEqual((self.stage / "keep.json").read_text(), "preserve")


if __name__ == "__main__":
    unittest.main()

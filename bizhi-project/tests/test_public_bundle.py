"""Public indexes retain feed semantics while publishing changed items only."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bizhiproof import public_bundle
from bizhiproof.public_bundle import public_item_paths, read_public_bundle, write_public_bundle
from bizhiproof.model import merge_item, new_state, public_feed
from bizhiproof.safety import ValidationError


def full_feed():
    return {
        "schema_version": 1,
        "tide": {"collection_id": "batch-1", "item_ids": ["item-a"]},
        "authors": [{"id": "author", "name": "Author"}],
        "runs": [{"id": "run-1"}],
        "items": [
            {"id": item_id, "title": item_id, "author": {"id": "author"},
             "last_checked_at": "2026-12-02T08:00:00Z", "change_kind": "new",
             "status": {"body": "ready", "comments": "partial"},
             "video": None, "body": {"text": "\u4e2d\u6587" * 150},
             "images": [{"url": "https://example.test/image.png"}],
             "comments": {"threads": [{"id": "comment", "text": "Retained comment"}]},
             "ai_review": {"status": "ready", "summary": "Reviewed"}}
            for item_id in ("item-a", "item-b")
        ],
    }


class PublicBundleTests(unittest.TestCase):
    def test_roundtrip_preserves_full_feed_and_lightweight_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            feed = full_feed()
            original = deepcopy(feed)
            result = write_public_bundle(output, feed)
            path = Path(result["feed"])
            raw = path.read_bytes()
            index = json.loads(raw)
            self.assertEqual(read_public_bundle(path), original)
            self.assertEqual(feed, original)
            self.assertEqual(result["feed_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(index["tide"], feed["tide"])
            self.assertEqual(index["authors"], feed["authors"])
            for item in index["items"]:
                self.assertTrue({"body", "comments", "images", "ai_review"}.isdisjoint(item))
                self.assertIn("status", item)
                self.assertIn("video", item)
            paths = public_item_paths(path)
            self.assertEqual(len(paths), 2)
            for shard in paths:
                self.assertTrue(shard.read_bytes().isascii())
                self.assertTrue({"last_checked_at", "change_kind"}.isdisjoint(json.loads(shard.read_bytes())))
            self.assertLess(len(raw), sum(shard.stat().st_size for shard in paths))

    def test_legacy_full_feed_reads_without_item_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "feed.json"
            path.write_text(json.dumps(full_feed()), encoding="ascii")
            self.assertEqual(read_public_bundle(path), full_feed())
            self.assertEqual(public_item_paths(path), [])

    def test_shard_directory_flush_failure_keeps_previous_feed_index(self):
        with tempfile.TemporaryDirectory() as temporary:
            first = write_public_bundle(temporary, full_feed())
            path = Path(first["feed"])
            before = path.read_bytes()
            updated = full_feed()
            updated["items"][0]["body"]["text"] = "New body"
            with patch.object(public_bundle, "_fsync_directory", side_effect=OSError("shards not durable")):
                with self.assertRaisesRegex(OSError, "shards not durable"):
                    write_public_bundle(temporary, updated)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(read_public_bundle(path), full_feed())

    def test_public_index_flush_is_last_before_success_and_empty_feed_roundtrips(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            feed = full_feed()
            feed["items"] = []
            events = []
            flush = public_bundle._fsync_directory

            def record_flush(path):
                events.append((Path(path), (output / "data/feed.json").exists()))
                flush(path)

            with patch.object(public_bundle, "_fsync_directory", side_effect=record_flush):
                result = write_public_bundle(output, feed)
            self.assertEqual(events, [(output / "data/items", False),
                                      (output / "data", False), (output / "data", True)])
            self.assertEqual(read_public_bundle(result["feed"]), feed)

    def test_nonfinite_content_cannot_replace_the_previous_public_index(self):
        with tempfile.TemporaryDirectory() as temporary:
            initial = write_public_bundle(temporary, full_feed())
            path = Path(initial["feed"])
            before = path.read_bytes()
            invalid = full_feed()
            invalid["items"][0]["body"]["invalid"] = float("nan")
            with self.assertRaises(ValueError):
                write_public_bundle(temporary, invalid)
            self.assertEqual(path.read_bytes(), before)

    def test_changed_item_adds_only_one_shard_and_replaces_index(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            feed = full_feed()
            first = write_public_bundle(output, feed)
            initial = {path.name: (path.read_bytes(), path.stat().st_mtime_ns) for path in public_item_paths(first["feed"])}
            feed["items"][0]["comments"]["threads"][0]["text"] = "New comment text"
            second = write_public_bundle(output, feed)
            self.assertNotEqual(first["feed_sha256"], second["feed_sha256"])
            self.assertEqual(first["index"]["items"][1], second["index"]["items"][1])
            self.assertEqual(len(list((output / "data/items").glob("*.json"))), 3)
            for name, (raw, modified) in initial.items():
                path = output / "data/items" / name
                self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), (raw, modified))
            self.assertEqual(read_public_bundle(second["feed"]), feed)
            feed_time = Path(second["feed"]).stat().st_mtime_ns
            self.assertEqual(write_public_bundle(output, feed)["feed_sha256"], second["feed_sha256"])
            self.assertEqual(Path(second["feed"]).stat().st_mtime_ns, feed_time)

    def test_unchanged_source_check_reuses_every_public_item_shard(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw = {"platform": "zhihu", "kind": "answer", "source_id": "22",
                   "url": "https://www.zhihu.com/question/11/answer/22",
                   "author": {"id": "author", "name": "Author"}, "title": "A question"}
            first_item, _ = merge_item(None, raw, "2026-12-02T08:00:00Z")
            state = new_state()
            state["items"][first_item["id"]] = first_item
            first_feed = public_feed(state, [])
            first = write_public_bundle(temporary, first_feed)
            paths = public_item_paths(first["feed"])
            second_item, change = merge_item(first_item, raw, "2026-12-02T09:00:00Z")
            self.assertEqual(change, "unchanged")
            state["items"][first_item["id"]] = second_item
            second_feed = public_feed(state, [])
            second = write_public_bundle(temporary, second_feed)
            self.assertNotEqual(first["feed_sha256"], second["feed_sha256"])
            self.assertEqual(first["index"]["items"][0]["content_ref"], second["index"]["items"][0]["content_ref"])
            self.assertEqual(public_item_paths(second["feed"]), paths)
            self.assertEqual(list((Path(temporary) / "data/items").glob("*.json")), paths)
            self.assertEqual(read_public_bundle(second["feed"]), second_feed)

    def test_tampered_paths_digests_and_metadata_are_rejected(self):
        changes = [
            lambda value: value["items"][0]["content_ref"].update(path="../outside.json"),
            lambda value: value["items"][0]["content_ref"].update(sha256="0" * 64),
            lambda value: value["items"][0].update(id="forged-id"),
            lambda value: value["items"][0].update(title="Forged title"),
            lambda value: value.update(storage_format="unknown"),
        ]
        for change in changes:
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                result = write_public_bundle(temporary, full_feed())
                change(result["index"])
                Path(result["feed"]).write_text(json.dumps(result["index"]), encoding="ascii")
                with self.assertRaises(ValidationError):
                    read_public_bundle(result["feed"])
                with self.assertRaises(ValidationError):
                    public_item_paths(result["feed"])

    def test_tampered_or_symlinked_shard_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = write_public_bundle(temporary, full_feed())
            shard = public_item_paths(result["feed"])[0]
            original = shard.read_bytes()
            shard.write_bytes(original + b" ")
            with self.assertRaisesRegex(ValidationError, "checksum"):
                read_public_bundle(result["feed"])
            with self.assertRaisesRegex(ValidationError, "Immutable"):
                write_public_bundle(temporary, full_feed())
            shard.unlink()
            external = Path(temporary) / "outside.json"
            external.write_bytes(original)
            shard.symlink_to(external)
            with self.assertRaises(ValidationError):
                read_public_bundle(result["feed"])


class PublicReaderValidationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.output = self.root / "dist"
        self.feed = public_feed(new_state(), [])
        result = write_public_bundle(self.output, self.feed)
        self.digest = result["feed_sha256"]
        for name in ("index.html", "app.js", "styles.css"):
            (self.output / name).write_text("reader", encoding="ascii")

    def test_exact_projection_returns_only_the_public_inventory(self):
        raw, feed, allowed = public_bundle.validated_reader(self.output, self.digest)
        self.assertEqual(feed, self.feed)
        self.assertEqual(allowed, {"index.html", "app.js", "styles.css", "data/feed.json"})
        self.assertEqual(hashlib.sha256(raw).hexdigest(), self.digest)

    def test_private_file_contamination_is_rejected(self):
        private = self.output / "config/creator-permissions.json"
        private.parent.mkdir()
        private.write_text("{}", encoding="ascii")
        with self.assertRaisesRegex(ValidationError, "public allowlist"):
            public_bundle.validated_reader(self.output, self.digest)

    def test_wrong_feed_hash_is_rejected(self):
        with self.assertRaisesRegex(ValidationError, "expected build"):
            public_bundle.validated_reader(self.output, "0" * 64)

    def test_symlinked_public_asset_is_rejected(self):
        outside = self.root / "private.json"
        outside.write_text("{}", encoding="ascii")
        asset = self.output / "app.js"
        asset.unlink()
        asset.symlink_to(outside)
        with self.assertRaisesRegex(ValidationError, "symlink"):
            public_bundle.validated_reader(self.output, self.digest)

    def test_valid_hash_cannot_authorize_private_runtime_metadata(self):
        path = self.output / "data/feed.json"
        index = json.loads(path.read_bytes())
        index["sources"] = [{"id": "private-source", "comment_policy": {"internal": "notes"}}]
        raw = json.dumps(index, ensure_ascii=True).encode("ascii")
        path.write_bytes(raw)
        with self.assertRaisesRegex(ValidationError, "internal acquisition metadata"):
            public_bundle.validated_reader(self.output, hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    unittest.main()

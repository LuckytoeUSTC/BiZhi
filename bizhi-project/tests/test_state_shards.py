"""Canonical item shards must preserve state and make writes incremental."""

from copy import deepcopy
import base64
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bizhiproof import state_shards
from bizhiproof.model import ingest_document, new_state
from bizhiproof.safety import ValidationError
from bizhiproof.storage import atomic_json, load_json, state_file_closure, state_item_paths


def sample_state(count=3):
    items = {}
    for index in range(count):
        identity = f"bilibili:dynamic:{100000 + index}"
        items[identity] = {
            "id": identity, "version": index + 1,
            "author": {"id": "2061331764", "name": "\u94b0\u5b50\u4e00"},
            "body": {"html": "<p>Original \u6587\u672c</p>"},
            "comments": {"threads": [{"id": f"comment-{index}", "text": "\u8bc4\u8bba",
                                      "replies": [], "is_default_preview": True}],
                         "coverage": "partial", "acquisition": {"root_scan_complete": False}},
            "attempts": {"comments": [{"at": "2026-12-03T10:00:00+00:00", "status": "partial"}]},
            "deliveries": [{"id": "old", "at": "2026-12-02T10:00:00+00:00", "version": index}],
        }
    return {"schema_version": 1, "items": items,
            "runs": [{"id": "discovery", "discovered_item_ids": list(items)[:2]}],
            "publications": [{"id": "old", "feed_sha256": "a" * 64}],
            "updated_at": "2026-12-03T10:00:00+00:00"}


class StateShardTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root / "data/state.json"

    def raw_index(self):
        return json.loads(self.path.read_bytes())

    def replace_index(self, index):
        self.path.write_text(json.dumps(index, ensure_ascii=True), encoding="ascii")

    def replace_stored_item(self, identity, envelope, index):
        raw = state_shards._json_bytes(envelope)
        digest = hashlib.sha256(raw).hexdigest()
        relative = f"items/{digest}.json"
        (self.path.parent / relative).write_bytes(raw)
        replacement = deepcopy(index)
        replacement["items"][identity] = {"path": relative, "sha256": digest}
        self.replace_index(replacement)

    def test_173_item_roundtrip_preserves_every_logical_field_and_compact_ascii(self):
        state = sample_state(173)
        original = deepcopy(state)
        atomic_json(self.path, state)
        self.assertEqual(state, original)
        self.assertEqual(load_json(self.path), original)
        index = self.raw_index()
        self.assertEqual(index["_storage"]["format"], state_shards.STORAGE_FORMAT)
        self.assertEqual(len(index["items"]), 173)
        paths = state_item_paths(self.path)
        self.assertEqual(len(paths), 173)
        self.assertEqual(set(state_file_closure(self.path)), {self.path, *paths})
        for path in paths:
            raw = path.read_bytes()
            self.assertTrue(raw.isascii())
            self.assertEqual(raw.count(b"\n"), 1)
            self.assertEqual(path.stem, hashlib.sha256(raw).hexdigest())
            self.assertNotIn("deliveries", json.loads(raw))

    def test_large_items_use_deterministic_compression_and_keep_small_raw_shards(self):
        state = sample_state(2)
        identity = next(iter(state["items"]))
        state["items"][identity]["body"]["html"] = "Original \u6587\u672c. " * 40000
        atomic_json(self.path, state)
        index = self.raw_index()
        path = self.path.parent / index["items"][identity]["path"]
        envelope = json.loads(path.read_bytes())
        self.assertEqual(envelope["_item_storage"], state_shards.ITEM_STORAGE_FORMAT)
        compressed = base64.b64decode(envelope["data"], validate=True)
        self.assertEqual(compressed[4:8], b"\x00" * 4)
        raw = gzip.decompress(compressed)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), envelope["sha256"])
        self.assertGreater(len(raw), state_shards.ITEM_COMPRESSION_THRESHOLD)
        self.assertEqual(state_shards._encode_item(json.loads(raw)), path.read_bytes())
        smaller = next(key for key in state["items"] if key != identity)
        small_raw = (self.path.parent / index["items"][smaller]["path"]).read_bytes()
        self.assertNotIn("_item_storage", json.loads(small_raw))
        self.assertEqual(load_json(self.path), state)
        self.assertEqual(len(state_item_paths(self.path)), 2)

    def test_compressed_item_updates_and_receipts_remain_incremental(self):
        state = sample_state(2)
        identity = next(iter(state["items"]))
        state["items"][identity]["body"]["html"] = "Long original body. " * 30000
        atomic_json(self.path, state)
        before = self.raw_index()
        snapshots = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in state_item_paths(self.path)}
        receipt = deepcopy(state)
        receipt["publications"].append({"id": "new", "feed_sha256": "c" * 64})
        for item in receipt["items"].values():
            item["deliveries"].append({"id": "new"})
        atomic_json(self.path, receipt)
        self.assertEqual(self.raw_index()["items"], before["items"])
        self.assertEqual(set((self.path.parent / "items").glob("*.json")), set(snapshots))
        changed = deepcopy(receipt)
        changed["items"][identity]["body"]["html"] += "A specific new sentence."
        atomic_json(self.path, changed)
        after = self.raw_index()
        self.assertEqual([key for key in before["items"] if before["items"][key] != after["items"][key]], [identity])
        self.assertEqual(len(list((self.path.parent / "items").glob("*.json"))), len(snapshots) + 1)
        for path, snapshot in snapshots.items():
            self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), snapshot)
        self.assertEqual(load_json(self.path), changed)

    def test_compressed_envelopes_reject_bad_hash_encoding_stream_and_identity(self):
        state = sample_state(1)
        identity = next(iter(state["items"]))
        state["items"][identity]["body"]["html"] = "Repeated original. " * 20000
        atomic_json(self.path, state)
        index = self.raw_index()
        envelope = json.loads((self.path.parent / index["items"][identity]["path"]).read_bytes())
        compressed = base64.b64decode(envelope["data"])
        cases = []
        for key, value in (("_item_storage", "unknown"), ("sha256", "0" * 64), ("data", "invalid!"), ("id", "wrong-item")):
            cases.append({**envelope, key: value})
        cases.append({**envelope, "data": base64.b64encode(compressed[:-1]).decode("ascii")})
        cases.append({**envelope, "data": base64.b64encode(compressed + compressed).decode("ascii")})
        for number, case in enumerate(cases):
            with self.subTest(case=number):
                self.replace_stored_item(identity, case, index)
                for reader in (load_json, state_item_paths):
                    with self.assertRaises(ValidationError):
                        reader(self.path)

    def test_compressed_item_decompression_is_bounded(self):
        state = sample_state(1)
        identity = next(iter(state["items"]))
        state["items"][identity]["body"]["html"] = "Compressible content. " * 20000
        atomic_json(self.path, state)
        with patch.object(state_shards, "MAX_ITEM_BYTES", 1024):
            with self.assertRaisesRegex(ValidationError, "decompression limit"):
                load_json(self.path)

    def test_legacy_reads_and_noncanonical_json_writes_remain_compatible(self):
        state = sample_state()
        del state["items"][next(iter(state["items"]))]["deliveries"]
        self.path.parent.mkdir()
        legacy = json.dumps(state, ensure_ascii=True, indent=2).encode("ascii")
        self.path.write_bytes(legacy)
        self.assertEqual(load_json(self.path), state)
        self.assertEqual(state_item_paths(self.path), [])
        self.assertEqual(state_file_closure(self.path), [self.path])
        self.assertEqual(self.path.read_bytes(), legacy)
        other = self.root / "snapshot.json"
        atomic_json(other, state)
        self.assertEqual(json.loads(other.read_bytes()), state)
        self.assertFalse((self.path.parent / "items").exists())
        atomic_json(self.path, state)
        self.assertEqual(load_json(self.path), state)

    def test_one_item_change_adds_only_one_blob_and_does_not_rewrite_old_shards(self):
        state = sample_state()
        atomic_json(self.path, state)
        before_index = self.raw_index()
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in state_item_paths(self.path)}
        changed = deepcopy(state)
        identity = next(iter(changed["items"]))
        changed["items"][identity]["body"]["html"] = "<p>Changed original</p>"
        atomic_json(self.path, changed)
        after_index = self.raw_index()
        changed_ids = [key for key in before_index["items"] if before_index["items"][key] != after_index["items"][key]]
        self.assertEqual(changed_ids, [identity])
        self.assertEqual(len(list((self.path.parent / "items").glob("*.json"))), len(before) + 1)
        for path, snapshot in before.items():
            self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), snapshot)
        self.assertEqual(load_json(self.path), changed)
        self.assertEqual(len(state_item_paths(self.path)), len(state["items"]))

    def test_receipt_only_changes_leave_every_item_shard_unchanged(self):
        state = sample_state()
        atomic_json(self.path, state)
        before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in state_item_paths(self.path)}
        old_index = self.raw_index()
        receipt = deepcopy(state)
        receipt["publications"].append({"id": "new", "feed_sha256": "b" * 64})
        for item in receipt["items"].values():
            item["deliveries"].append({"id": "new", "version": item["version"], "type": "public_site"})
        atomic_json(self.path, receipt)
        self.assertEqual(self.raw_index()["items"], old_index["items"])
        self.assertEqual(set((self.path.parent / "items").glob("*.json")), set(before))
        for path, snapshot in before.items():
            self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), snapshot)
        self.assertEqual(load_json(self.path), receipt)

    def test_unchanged_source_ingest_updates_observation_index_without_new_item_blob(self):
        raw = {"platform": "bilibili", "kind": "video", "source_id": "BV1Dy1SzsE4w",
               "url": "https://www.bilibili.com/video/BV1Dy1SzsE4w/", "title": "Source title",
               "author": {"id": "2061331764", "name": "Uploader"},
               "video": {"bvid": "BV1Dy1SzsE4w", "p": 1},
               "reuse": {"basis": "metadata_only", "source": ""}}
        first = {"schema_version": 1, "items": [raw],
                 "run": {"id": "first", "status": "partial", "finished_at": "2026-12-03T10:00:00+00:00"}}
        state, _ = ingest_document(new_state(), first, now="2026-12-03T10:00:00+00:00")
        atomic_json(self.path, state)
        before = self.raw_index()
        paths = state_item_paths(self.path)
        snapshots = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in paths}
        second = {**first, "run": {"id": "second", "status": "partial", "finished_at": "2026-12-03T11:00:00+00:00"}}
        checked, counts = ingest_document(load_json(self.path), second, now="2026-12-03T11:00:00+00:00")
        self.assertEqual(counts, {"new": 0, "edited": 0, "supplement": 0, "unchanged": 1})
        atomic_json(self.path, checked)
        after = self.raw_index()
        self.assertEqual(before["items"], after["items"])
        self.assertNotEqual(before["_storage"]["item_metadata"], after["_storage"]["item_metadata"])
        self.assertEqual(set((self.path.parent / "items").glob("*.json")), set(paths))
        for path, snapshot in snapshots.items():
            self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), snapshot)
        self.assertEqual(load_json(self.path), checked)
        self.assertEqual(next(iter(checked["items"].values()))["change_kind"], "unchanged")

    def test_delivery_only_v1_index_remains_readable_and_upgrades_without_semantic_change(self):
        state = sample_state(1)
        identity, item = next(iter(state["items"].items()))
        item.update({"last_checked_at": "2026-12-03T10:00:00+00:00", "change_kind": "supplement"})
        payload = state_shards._json_bytes({key: value for key, value in item.items() if key != "deliveries"})
        digest = hashlib.sha256(payload).hexdigest()
        relative = f"items/{digest}.json"
        (self.path.parent / "items").mkdir(parents=True)
        (self.path.parent / relative).write_bytes(payload)
        old_index = {**state, "items": {identity: {"path": relative, "sha256": digest}},
                     "_storage": {"format": state_shards.STORAGE_FORMAT, "deliveries": {identity: item["deliveries"]}}}
        self.replace_index(old_index)
        restored = load_json(self.path)
        self.assertEqual(restored, state)
        atomic_json(self.path, restored)
        self.assertEqual(load_json(self.path), state)
        index = self.raw_index()
        self.assertEqual(index["_storage"]["item_metadata"][identity],
                         {"last_checked_at": item["last_checked_at"], "change_kind": item["change_kind"]})
        current = json.loads(state_item_paths(self.path)[0].read_bytes())
        self.assertNotIn("last_checked_at", current)
        self.assertNotIn("change_kind", current)

    def test_failed_index_commit_keeps_prior_state_and_excludes_orphan_blob(self):
        state = sample_state()
        atomic_json(self.path, state)
        old_index = self.path.read_bytes()
        old_closure = state_file_closure(self.path)
        changed = deepcopy(state)
        changed["items"][next(iter(changed["items"]))]["version"] += 1
        with patch.object(state_shards.os, "replace", side_effect=OSError("index commit failed")):
            with self.assertRaisesRegex(OSError, "index commit failed"):
                atomic_json(self.path, changed)
        self.assertEqual(self.path.read_bytes(), old_index)
        self.assertEqual(load_json(self.path), state)
        self.assertEqual(state_file_closure(self.path), old_closure)
        self.assertEqual(len(list((self.path.parent / "items").glob("*.json"))), len(state["items"]) + 1)
        self.assertEqual(list(self.path.parent.glob(".state.json.*")), [])
        atomic_json(self.path, changed)
        self.assertEqual(load_json(self.path), changed)

    def test_index_rename_is_followed_by_directory_flush_before_success(self):
        state = sample_state()
        atomic_json(self.path, state)
        state["runs"].append({"id": "another-run"})
        events = []
        replace = state_shards.os.replace
        flush = state_shards._fsync_directory

        def record_replace(source, target):
            replace(source, target)
            events.append(("replace", Path(target)))

        def record_flush(directory):
            flush(directory)
            events.append(("directory", Path(directory)))

        with patch.object(state_shards.os, "replace", side_effect=record_replace), \
                patch.object(state_shards, "_fsync_directory", side_effect=record_flush):
            atomic_json(self.path, state)
        self.assertEqual(events[-2:], [("replace", self.path), ("directory", self.path.parent)])
        self.assertEqual(load_json(self.path), state)

    def test_post_rename_flush_failure_is_reported_with_readable_committed_state(self):
        state = sample_state()
        atomic_json(self.path, state)
        state["runs"].append({"id": "retained-after-error"})
        before = self.path.read_bytes()
        flush = state_shards._fsync_directory

        def fail_after_commit(directory):
            if self.path.read_bytes() != before:
                raise OSError("durability not confirmed")
            flush(directory)

        with patch.object(state_shards, "_fsync_directory", side_effect=fail_after_commit):
            with self.assertRaisesRegex(OSError, "durability not confirmed"):
                atomic_json(self.path, state)
        self.assertEqual(load_json(self.path), state)

    def test_shard_flush_link_and_serialization_failures_preserve_prior_index(self):
        state = sample_state()
        atomic_json(self.path, state)
        before = self.path.read_bytes()
        changed = deepcopy(state)
        changed["items"][next(iter(changed["items"]))]["version"] += 1
        for operation in ("fsync", "link"):
            with self.subTest(operation=operation):
                with patch.object(state_shards.os, operation, side_effect=OSError("shard write failed")):
                    with self.assertRaisesRegex(OSError, "shard write failed"):
                        atomic_json(self.path, changed)
                self.assertEqual(self.path.read_bytes(), before)
                self.assertEqual(load_json(self.path), state)
                self.assertEqual(list((self.path.parent / "items").glob(".item-*")), [])
        changed["items"][next(iter(changed["items"]))]["bad"] = object()
        with self.assertRaises(TypeError):
            atomic_json(self.path, changed)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(load_json(self.path), state)

    def test_tampered_and_missing_shards_fail_closed(self):
        state = sample_state()
        atomic_json(self.path, state)
        path = state_item_paths(self.path)[0]
        saved = path.read_bytes()
        path.write_bytes(saved + b" ")
        for reader in (load_json, state_item_paths, state_file_closure):
            with self.subTest(reader=reader.__name__), self.assertRaisesRegex(ValidationError, "hash mismatch"):
                reader(self.path)
        with self.assertRaisesRegex(ValidationError, "immutable state shard has changed"):
            atomic_json(self.path, state)
        path.unlink()
        with self.assertRaisesRegex(ValidationError, "Could not read state storage"):
            load_json(self.path)

    def test_index_rejects_unsafe_paths_invalid_hashes_and_unknown_format(self):
        atomic_json(self.path, sample_state())
        baseline = self.raw_index()
        identity = next(iter(baseline["items"]))
        for bad_path in ("../outside.json", "/tmp/outside.json", "items/../outside.json", "items\\outside.json"):
            index = deepcopy(baseline)
            index["items"][identity]["path"] = bad_path
            self.replace_index(index)
            with self.subTest(path=bad_path), self.assertRaisesRegex(ValidationError, "path must match"):
                load_json(self.path)
        index = deepcopy(baseline)
        index["items"][identity]["sha256"] = "X" * 64
        self.replace_index(index)
        with self.assertRaisesRegex(ValidationError, "lowercase SHA-256"):
            load_json(self.path)
        index = deepcopy(baseline)
        index["_storage"]["format"] = "unknown"
        self.replace_index(index)
        with self.assertRaisesRegex(ValidationError, "Unsupported"):
            load_json(self.path)

    def test_hash_valid_blob_cannot_substitute_another_item_or_override_deliveries(self):
        state = sample_state()
        atomic_json(self.path, state)
        baseline = self.raw_index()
        identities = list(baseline["items"])
        index = deepcopy(baseline)
        index["items"][identities[0]] = deepcopy(index["items"][identities[1]])
        self.replace_index(index)
        with self.assertRaisesRegex(ValidationError, "identity disagrees"):
            load_json(self.path)
        index = deepcopy(baseline)
        payload = state_shards._json_bytes(state["items"][identities[0]])
        digest = hashlib.sha256(payload).hexdigest()
        relative = f"items/{digest}.json"
        (self.path.parent / relative).write_bytes(payload)
        index["items"][identities[0]] = {"path": relative, "sha256": digest}
        self.replace_index(index)
        with self.assertRaisesRegex(ValidationError, "only in the state index"):
            load_json(self.path)

    def test_symlinked_shard_directory_item_and_index_are_rejected(self):
        state = sample_state()
        atomic_json(self.path, state)
        shard = state_item_paths(self.path)[0]
        outside = self.root / "outside.json"
        outside.write_bytes(shard.read_bytes())
        shard.unlink()
        shard.symlink_to(outside)
        with self.assertRaisesRegex(ValidationError, "symlink"):
            load_json(self.path)
        with self.assertRaisesRegex(ValidationError, "symlink"):
            atomic_json(self.path, state)
        shard.unlink()
        shard.write_bytes(outside.read_bytes())
        items = self.path.parent / "items"
        moved = self.root / "outside-items"
        items.rename(moved)
        items.symlink_to(moved, target_is_directory=True)
        with self.assertRaisesRegex(ValidationError, "symlink"):
            state_item_paths(self.path)
        with self.assertRaisesRegex(ValidationError, "symlink"):
            atomic_json(self.path, state)
        items.unlink()
        moved.rename(items)
        index_copy = self.root / "outside-index.json"
        self.path.rename(index_copy)
        self.path.symlink_to(index_copy)
        with self.assertRaisesRegex(ValidationError, "symlink"):
            load_json(self.path)


if __name__ == "__main__":
    unittest.main()

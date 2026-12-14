"""Behavioral coverage for durable incremental merges and public output."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from bizhiproof.cli import DEFAULT_SOURCES, build_site, initialize, make_plan, mark_published, migrate_legacy
from bizhiproof.model import content_hash, ingest_document, new_state, public_feed, validate_feed, validate_state
from bizhiproof.safety import ValidationError
from bizhiproof.deployment import READER_ROUTE, READER_URL
from bizhiproof.storage import StateLock, atomic_json, load_json
from bizhiproof.public_bundle import read_public_bundle


T1 = "2026-11-30T12:00:00+08:00"
T2 = "2026-11-30T13:00:00+08:00"
T3 = "2026-11-30T14:00:00+08:00"


def answer():
    return {
        "platform": "zhihu", "kind": "answer", "source_id": "22",
        "url": "https://www.zhihu.com/question/11/answer/22",
        "author": {"id": "GalAster", "name": "Example Author", "url": "https://www.zhihu.com/people/GalAster"},
        "title": "A source question title", "published_at": "2026-11-29T10:00:00+08:00",
    }


def video():
    return {
        "platform": "bilibili", "kind": "video", "source_id": "BV1Tg1SzUEvK",
        "url": "https://www.bilibili.com/zh-Hans/video/BV1Tg1SzUEvK/?spm_id_from=test",
        "author": {"id": "123", "name": "Example UP", "url": "https://space.bilibili.com/123"},
        "title": "An original video", "published_at": "2026-11-29T10:00:00+08:00",
    }


def allowed(record, text="Full authorized original content."):
    record = deepcopy(record)
    record["reuse"] = {"basis": "user_provided", "source": "A user-provided fixture with permission to publish"}
    record["body"] = {"format": "html", "text": text, "html": "<p>" + text + "</p>"}
    record["status"] = {"body": "ready"}
    return record


def batch(item, time=T1, identifier=None):
    return {"schema_version": 1, "run": {"id": identifier or "test-" + time, "source_id": "zhihu:GalAster:answers", "finished_at": time, "status": "partial"}, "items": [item]}


def put(state, record, time=T1):
    return ingest_document(state, batch(record, time), now=time)


class IncrementalTests(unittest.TestCase):
    def test_duplicate_observation_does_not_create_or_revise_content(self):
        state, _ = put(new_state(), answer())
        replay, counts = put(state, answer())
        self.assertEqual(len(replay["items"]), 1)
        self.assertEqual(len(replay["runs"]), 1)
        self.assertEqual(replay["items"]["zhihu:answer:22"]["version"], 1)
        self.assertEqual(counts["unchanged"], 1)

    def test_metadata_and_partial_body_do_not_replace_complete_body(self):
        state, _ = put(new_state(), allowed(answer()))
        patch = answer()
        patch["status"] = {"body": "missing"}
        state, _ = put(state, patch, T2)
        patch = allowed(answer(), "A truncated preview.")
        patch["status"]["body"] = "partial"
        state, _ = put(state, patch, T3)
        item = state["items"]["zhihu:answer:22"]
        self.assertEqual(item["body"]["text"], "Full authorized original content.")
        self.assertEqual(item["status"]["body"], "ready")
        self.assertEqual(item["version"], 1)

    def test_edit_is_not_a_new_publication(self):
        state, _ = put(new_state(), allowed(answer()))
        changed = allowed(answer(), "The revised authorized original.")
        changed["edited_at"] = T2
        state, counts = put(state, changed, T2)
        item = state["items"]["zhihu:answer:22"]
        self.assertEqual(counts["edited"], 1)
        self.assertEqual(counts["new"], 0)
        self.assertEqual(item["version"], 2)
        self.assertEqual(item["published_at"], "2026-11-29T10:00:00+08:00")

    def test_new_edit_marks_retained_older_body_for_refresh(self):
        state, _ = put(new_state(), allowed(answer()))
        patch = answer()
        patch["edited_at"] = T2
        state, _ = put(state, patch, T2)
        item = state["items"]["zhihu:answer:22"]
        self.assertEqual(item["body"]["text"], "Full authorized original content.")
        self.assertIn("body", item["stale_components"])
        self.assertEqual(item["status"]["body"], "partial")

    def test_failed_component_stays_retryable_and_does_not_destroy_ready_data(self):
        record = answer()
        record["attempts"] = {"body": {"status": "failed", "error": "Temporary access failure"}}
        state, _ = put(new_state(), record)
        self.assertIn("body", make_plan(state, DEFAULT_SOURCES, now=T1)["pending"][0]["components"])
        state, _ = put(state, allowed(answer()), T2)
        retry = answer()
        retry["attempts"] = {"body": {"status": "failed", "error": "Later temporary error"}}
        state, _ = put(state, retry, T3)
        item = state["items"]["zhihu:answer:22"]
        self.assertEqual(item["status"]["body"], "ready")
        self.assertEqual(len(item["attempts"]["body"]), 2)

    def test_counts_are_not_content_edits(self):
        record = answer()
        record["counts"] = {"likes": 10}
        state, _ = put(new_state(), record)
        previous = state["items"]["zhihu:answer:22"]["content_hash"]
        record["counts"]["likes"] = 999
        state, counts = put(state, record, T2)
        self.assertEqual(previous, state["items"]["zhihu:answer:22"]["content_hash"])
        self.assertEqual(counts["unchanged"], 1)

    def test_video_dynamic_alias_deduplicates_but_repost_stays_separate(self):
        record = video()
        record["source_id"] = "999"
        record["url"] = "https://t.bilibili.com/999"
        record["video"] = {"bvid": "BV1Tg1SzUEvK"}
        state, _ = put(new_state(), record)
        state, counts = put(state, video(), T2)
        self.assertEqual(len(state["items"]), 1)
        self.assertIn("bilibili:dynamic:999", next(iter(state["items"].values()))["aliases"])
        record["kind"] = "repost"
        record["source_id"] = "1000"
        record["url"] = "https://t.bilibili.com/1000"
        state, _ = put(state, record, T3)
        self.assertEqual(len(state["items"]), 2)

    def test_metadata_only_original_text_images_or_comments_are_rejected(self):
        for key, value in [
            ("body", {"text": "An unlicensed full work."}),
            ("images", [{"url": "https://example.org/original.jpg"}]),
            ("comments", {"threads": [{"id": "1"}], "coverage": "partial"}),
        ]:
            with self.subTest(key=key):
                record = answer()
                record[key] = value
                with self.assertRaises(ValidationError):
                    put(new_state(), record)

    def test_authorization_is_required_on_every_protected_import(self):
        state, _ = put(new_state(), allowed(answer()))
        patch = answer()
        patch["body"] = {"text": "Different unlicensed content"}
        with self.assertRaises(ValidationError):
            put(state, patch, T2)

    def test_public_export_rechecks_license_even_if_state_was_hand_edited(self):
        state, _ = put(new_state(), allowed(answer()))
        state["items"]["zhihu:answer:22"]["reuse"] = {"basis": "metadata_only", "source": ""}
        with self.assertRaises(ValidationError):
            public_feed(state, DEFAULT_SOURCES)

    def test_xss_bad_urls_and_false_readiness_are_blocked(self):
        for markup in ('<script>alert(1)</script>', '<p onclick="alert(1)">Text</p>', '<a href="javascript:alert(1)">Text</a>', '<img src="https://127.0.0.1/private">'):
            with self.subTest(markup=markup):
                record = allowed(answer())
                record["body"]["html"] = markup
                with self.assertRaises(ValidationError):
                    put(new_state(), record)
        record = answer()
        record["status"] = {"body": "ready"}
        with self.assertRaises(ValidationError):
            put(new_state(), record)
        record = answer()
        record["cookies"] = "never-write-this"
        with self.assertRaises(ValidationError):
            put(new_state(), record)

    def test_comment_threads_keep_context_and_merge_replies_as_supplements(self):
        record = allowed(video())
        root = {"id": "c1", "author": {"id": "viewer", "name": "Viewer", "is_up": False}, "text": "A useful question", "created_at": T1, "replies": [{"id": "c2", "author": {"id": "123", "name": "Example UP", "is_up": True}, "text": "An explanation", "created_at": T1, "replies": []}]}
        record["comments"] = {"threads": [root], "coverage": "partial"}
        state, _ = put(new_state(), record)
        root["replies"].append({"id": "c3", "author": {"id": "viewer", "name": "Viewer", "is_up": False}, "text": "A relevant follow-up", "created_at": T2, "replies": []})
        record["comments"]["coverage"] = "complete"
        state, counts = put(state, record, T2)
        item = state["items"]["bilibili:video:BV1Tg1SzUEvK"]
        self.assertEqual(len(item["comments"]["threads"]), 1)
        self.assertEqual(len(item["comments"]["threads"][0]["replies"]), 2)
        self.assertEqual(item["status"]["comments"], "ready")
        self.assertEqual(counts["supplement"], 1)
        record["comments"]["coverage"] = "partial"
        state, _ = put(state, record, T3)
        item = state["items"]["bilibili:video:BV1Tg1SzUEvK"]
        self.assertEqual(item["status"]["comments"], "partial")
        self.assertEqual(len(item["comments"]["threads"][0]["replies"]), 2)

    def test_stale_observation_cannot_restore_an_old_title(self):
        state, _ = put(new_state(), answer(), T1)
        record = answer()
        record["title"] = "A corrected title"
        state, _ = put(state, record, T3)
        state, _ = put(state, answer(), T2)
        self.assertEqual(state["items"]["zhihu:answer:22"]["title"], "A corrected title")

    def test_stale_body_and_images_cannot_replace_newer_partial_capture(self):
        current = allowed(answer(), "Newer partial capture with retained material.")
        current["images"] = [{"url": "https://example.org/current.png"}]
        current["status"].update(body="partial", images="partial")
        state, _ = put(new_state(), current, T3)
        before = deepcopy(state["items"]["zhihu:answer:22"])
        for incoming_status in ("partial", "ready"):
            with self.subTest(status=incoming_status):
                older = allowed(answer(), "An older truncated preview.")
                older["images"] = [{"url": "https://example.org/old.png"}]
                older["status"].update(body=incoming_status, images=incoming_status)
                replay, _ = put(state, older, T2)
                item = replay["items"]["zhihu:answer:22"]
                self.assertEqual(item["body"], before["body"])
                self.assertEqual(item["images"], before["images"])
                self.assertEqual(item["status"]["body"], "partial")
                self.assertEqual(item["status"]["images"], "partial")
                self.assertEqual(item["version"], before["version"])

    def test_stale_status_only_patch_cannot_promote_partial_original(self):
        current = allowed(answer(), "Retained partial body.")
        current["status"]["body"] = "partial"
        state, _ = put(new_state(), current, T3)
        older = {**answer(), "status": {"body": "ready"}}
        replay, _ = put(state, older, T2)
        self.assertEqual(replay["items"]["zhihu:answer:22"]["status"]["body"], "partial")

    def test_alias_index_tracks_rekey_and_new_aliases_within_one_batch(self):
        first = {"platform": "bilibili", "kind": "text_post", "source_id": "1000",
                 "url": "https://t.bilibili.com/1000", "title": "First observation",
                 "author": {"id": "123", "name": "Author"},
                 "aliases": ["bilibili:dynamic:999"]}
        second = {**first, "source_id": "1001", "url": "https://t.bilibili.com/1001",
                  "title": "Alias observation"}
        third = {**first, "aliases": [], "title": "Revisit old identity"}
        document = {"run": {"id": "aliases", "finished_at": T2},
                    "items": [first, second, third]}
        state, counts = ingest_document(new_state(), document, now=T2)
        self.assertEqual(set(state["items"]), {"bilibili:dynamic:1000"})
        self.assertEqual(counts["new"], 1)
        self.assertEqual(state["items"]["bilibili:dynamic:1000"]["title"], third["title"])
        self.assertIn("bilibili:dynamic:1001", state["items"]["bilibili:dynamic:1000"]["aliases"])

    def test_ambiguous_saved_aliases_remain_rejected_without_mutation(self):
        first = {"platform": "bilibili", "kind": "text_post", "source_id": "1000",
                 "url": "https://t.bilibili.com/1000", "title": "First",
                 "author": {"id": "123", "name": "Author"}}
        second = {**first, "source_id": "1001", "url": "https://t.bilibili.com/1001"}
        state, _ = ingest_document(new_state(), {"run": {"finished_at": T1},
                                                "items": [first, second]}, now=T1)
        for item in state["items"].values():
            item["aliases"].append("bilibili:dynamic:999")
        before = deepcopy(state)
        ambiguous = {**first, "source_id": "999", "url": "https://t.bilibili.com/999"}
        with self.assertRaisesRegex(ValidationError, "Ambiguous duplicate"):
            ingest_document(state, {"run": {"finished_at": T2}, "items": [ambiguous]}, now=T2)
        self.assertEqual(state, before)

    def test_complete_coverage_is_explicit_not_inferred_from_item_count(self):
        document = batch(answer())
        document["run"]["status"] = "complete"
        with self.assertRaises(ValidationError):
            ingest_document(new_state(), document)
        state, _ = put(new_state(), answer())
        self.assertEqual(state["runs"][0]["status"], "partial")

    def test_legacy_summary_is_not_imported_as_original_body(self):
        record = answer()
        legacy = {"checked_at": T1, "items": [{"platform": "zhihu", "type": "answer", "source_id": "22", "url": record["url"], "author": "Example Author", "title": record["title"], "published_at": record["published_at"], "summary": "A historical summary"}]}
        state, _ = migrate_legacy(new_state(), legacy)
        item = state["items"]["zhihu:answer:22"]
        self.assertEqual(item["body"]["text"], "")
        self.assertEqual(item["status"]["body"], "missing")
        self.assertFalse(item["deliveries"][0]["full_body_delivered"])
        self.assertNotIn("A historical summary", json.dumps(state))

    def test_build_is_public_only_and_delivery_requires_explicit_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            initialize(root)
            atomic_json(root / "config/deployment.json", dict(READER_ROUTE, reader_url=READER_URL))
            state, _ = put(load_json(root / "data/state.json"), video())
            atomic_json(root / "data/state.json", state)
            (root / "web").mkdir()
            (root / "web/index.html").write_text("<!doctype html><title>Fixture</title>")
            build_site(root)
            exported = read_public_bundle(root / "dist/data/feed.json")
            validate_feed(exported)
            self.assertNotIn("deliveries", exported["items"][0])
            self.assertEqual(load_json(root / "data/state.json")["publications"], [])
            receipt = mark_published(root, root / "dist/data/feed.json", READER_URL)
            self.assertTrue(receipt["recorded"])
            self.assertFalse(mark_published(root, root / "dist/data/feed.json", READER_URL)["recorded"])
            with StateLock(root):
                with self.assertRaises(ValidationError):
                    with StateLock(root):
                        pass


if __name__ == "__main__":
    unittest.main()


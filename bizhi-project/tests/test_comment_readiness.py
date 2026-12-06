"""Failure evidence from a single bounded initial comment load."""

from copy import deepcopy
import json
import unittest

from bizhiproof.model import ingest_document, public_feed
from bizhiproof.safety import ValidationError
from tools.prepare_comments import convert
from test_reviews import DEFAULT_SOURCES, REGISTRY, T1, T2, T3, apply_comments, comment, observation, original, seed


def failed_observation(state, status="failed"):
    item = next(iter(state["items"].values()))
    return {"item_id": item["id"], "url": item["url"], "observed_at": T3,
            "capture_kind": "failure", "attempt_status": status,
            "error": "Timeout 10000ms exceeded", "error_code": "initial_readiness_timeout",
            "diagnostics": {"preview_phase": "initial", "readiness": {"state": "missing_component"}}}


class CommentReadinessTests(unittest.TestCase):
    def test_failure_preserves_missing_partial_and_complete_comment_copies(self):
        for previous in ("missing", "partial", "complete"):
            with self.subTest(previous=previous):
                state = seed(original())
                if previous != "missing":
                    state, _ = apply_comments(state, observation(state, [comment("saved")], total_count=1,
                                                                root_scan_complete=previous == "complete"))
                identity = next(iter(state["items"]))
                saved = deepcopy(state["items"][identity])
                source_checks = public_feed(state, DEFAULT_SOURCES)["runs"]
                batches, report = convert([failed_observation(state)], state, REGISTRY, DEFAULT_SOURCES)
                name, batch = batches[0]
                self.assertTrue(name.endswith("-failed"))
                self.assertEqual(batch["run"]["status"], "failed")
                patch = batch["items"][0]
                self.assertFalse({"comments", "status", "reuse"}.intersection(patch))
                updated, _ = ingest_document(state, batch, now=T3, sources=DEFAULT_SOURCES)
                item = updated["items"][identity]
                for key in ("comments", "status", "content_hash", "version"):
                    self.assertEqual(item[key], saved[key], key)
                attempt = item["attempts"]["comments"][-1]
                self.assertEqual((attempt["at"], attempt["status"]), (T3, "failed"))
                evidence = json.loads(attempt["error"])
                self.assertEqual(evidence["item_id"], identity)
                self.assertEqual(evidence["diagnostics"]["readiness"]["state"], "missing_component")
                self.assertEqual(item["last_checked_at"], T3)
                self.assertEqual(public_feed(updated, DEFAULT_SOURCES)["runs"], source_checks)
                self.assertTrue(report["items"][0]["attempt_only"])

    def test_later_failure_has_separate_bounds_from_successful_snapshot(self):
        state = seed(original())
        first = observation(state, [comment("saved")], total_count=1)
        second = original()
        second.update({"source_id": "BV1Bg1DzqET4", "url": "https://www.bilibili.com/video/BV1Bg1DzqET4/"})
        state, _ = ingest_document(state, {"schema_version": 1, "run": {
            "id": "another-item", "source_id": "bilibili:following", "started_at": T1, "finished_at": T1},
            "items": [second]}, now=T1, sources=DEFAULT_SOURCES)
        failed = failed_observation(state, "blocked")
        failed.update({"item_id": "bilibili:video:BV1Bg1DzqET4", "url": second["url"],
                       "error": "Verification required", "error_code": "comment_access_blocked"})
        batches, _ = convert([first, failed], state, REGISTRY, DEFAULT_SOURCES, collection_id="one-pass-comments")
        self.assertEqual(len({name for name, _ in batches}), 2)
        runs = {batch["run"]["status"]: batch["run"] for _, batch in batches}
        self.assertEqual(runs["partial"]["started_at"], T2)
        self.assertEqual(runs["partial"]["finished_at"], T2)
        self.assertEqual(runs["blocked"]["started_at"], T3)
        self.assertEqual(runs["blocked"]["finished_at"], T3)
        for _, batch in batches:
            state, _ = ingest_document(state, batch, now=T3, sources=DEFAULT_SOURCES)
        self.assertEqual(max(run["finished_at"] for run in public_feed(state, DEFAULT_SOURCES)["runs"]), T2)

    def test_verified_zero_is_a_snapshot_but_loading_is_attempt_only(self):
        state = seed(original())
        for count, terminal, expected_status in ((0, True, "partial"), (None, True, "failed"), (0, False, "failed"), (False, True, "failed")):
            with self.subTest(count=count, terminal=terminal):
                observed = observation(state, [], total_count=count, root_scan_complete=terminal)
                batches, report = convert([observed], state, REGISTRY, DEFAULT_SOURCES)
                batch = batches[0][1]
                self.assertEqual(batch["run"]["status"], expected_status)
                self.assertEqual("comments" in batch["items"][0], expected_status == "partial")
                if expected_status == "partial":
                    self.assertEqual(report["items"][0]["coverage"], "complete")

    def test_failure_requires_real_time_and_cannot_discard_threads_or_bypass_identity(self):
        state = seed(original())
        base = failed_observation(state)
        bad_inputs = [
            {key: value for key, value in base.items() if key != "observed_at"},
            {**base, "threads": [comment("acquired")]},
            {**base, "attempt_status": "ready"},
            {**base, "observed_author_id": "another-creator"},
            {**base, "url": "https://www.bilibili.com/video/BV1Bg1DzqET4/"},
            {**base, "capture_kind": "readiness"},
            {**base, "error": None},
            {**base, "error": ""},
        ]
        for observed in bad_inputs:
            with self.subTest(observed=observed), self.assertRaises(ValidationError):
                convert([observed], state, REGISTRY, DEFAULT_SOURCES)


if __name__ == "__main__":
    unittest.main()

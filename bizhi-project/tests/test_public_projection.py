"""Reader metadata stays bounded without discarding canonical run evidence."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import unittest

from bizhiproof.model import new_state, public_feed, validate_feed


def run(identity, collection, started, finished=None, status="partial", **extra):
    return {"id": identity, "source_id": "bilibili:following",
            "purpose": "discovery", "collection_id": collection,
            "activity": "source_collection", "started_at": started,
            "finished_at": finished or started, "status": status,
            "coverage": {"notes": "PRIVATE_ACQUISITION_NOTE", "reached_boundary": False},
            "discovered_item_ids": [], "input_digest": "private-digest", **extra}


class PublicProjectionTests(unittest.TestCase):
    def test_run_history_and_source_policy_do_not_leak_into_reader(self):
        state = new_state()
        state["runs"] = [run("source-run", "batch", "2026-12-03T08:00:00Z")]
        sources = [{"id": "bilibili:following", "platform": "bilibili", "enabled": True,
                    "url": "https://t.bilibili.com/?tab=all",
                    "comment_policy": {"internal": "PRIVATE_POLICY_NOTE"},
                    "author": {"id": "1", "name": "Author", "private_note": "PRIVATE_AUTHOR_NOTE"}}]
        before_state, before_sources = deepcopy(state), deepcopy(sources)
        feed = public_feed(state, sources)
        encoded = json.dumps(feed)
        for marker in ("PRIVATE_ACQUISITION_NOTE", "PRIVATE_POLICY_NOTE", "PRIVATE_AUTHOR_NOTE",
                       "input_digest", "private-digest", "discovered_item_ids", "comment_policy"):
            self.assertNotIn(marker, encoded)
        self.assertEqual(feed["sources"], [{"id": "bilibili:following", "platform": "bilibili",
                                            "enabled": True, "author": {"id": "1", "name": "Author"}}])
        self.assertEqual(state, before_state)
        self.assertEqual(sources, before_sources)
        validate_feed(feed)

    def test_late_old_retry_does_not_change_discovery_order_or_freshness(self):
        state = new_state()
        state["runs"] = [
            run("old-start", "old", "2026-12-01T08:00:00Z", status="failed"),
            run("new-success", "new", "2026-12-02T08:00:00Z"),
            run("old-retry", "old", "2026-12-03T08:00:00Z"),
            run("later-failed", "failed", "2026-12-04T08:00:00Z", status="failed"),
            run("analysis", "analysis", "2026-12-05T08:00:00Z",
                purpose="supplement", activity="ai_review"),
        ]
        feed = public_feed(state, [])
        self.assertEqual(len(feed["runs"]), 2)
        by_id = {entry["id"]: entry for entry in feed["runs"]}
        self.assertEqual(set(by_id), {"new-success", "old-retry"})
        self.assertEqual(by_id["old-retry"]["started_at"], "2026-12-01T08:00:00Z")
        self.assertEqual(max(entry["finished_at"] for entry in feed["runs"]), "2026-12-03T08:00:00Z")
        self.assertEqual(feed["tide"]["collection_id"], "failed")
        self.assertEqual(feed["tide"]["status"], "failed")

    def test_runtime_run_count_is_constant_as_history_grows(self):
        state = new_state()
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        state["runs"] = [run(f"run-{number}", f"batch-{number}",
                             (start + timedelta(hours=number)).isoformat())
                         for number in range(2000)]
        state["runs"].append(run("supplement", "supplement", "2026-12-03T08:00:00Z",
                                 purpose="supplement"))
        before = deepcopy(state)
        feed = public_feed(state, [])
        self.assertEqual(len(feed["runs"]), 2)
        self.assertLess(len(json.dumps(feed["runs"])), 1024)
        self.assertEqual(state, before)
        self.assertEqual(len(state["runs"]), 2001)
        self.assertEqual(feed["tide"]["collection_id"], "batch-1999")

    def test_no_successful_source_checks_exports_no_run_evidence(self):
        state = new_state()
        state["runs"] = [run("blocked", "batch", "2026-12-03T08:00:00Z", status="blocked")]
        feed = public_feed(state, [])
        self.assertEqual(feed["runs"], [])
        self.assertEqual(feed["tide"]["status"], "blocked")


if __name__ == "__main__":
    unittest.main()

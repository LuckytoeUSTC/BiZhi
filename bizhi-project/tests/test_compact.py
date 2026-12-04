"""Large plans stay bounded and cursors reject changed snapshots."""

from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest

from bizhiproof.cli import initialize, main
from bizhiproof.compact import compact_plan, decode_cursor
from bizhiproof.safety import ValidationError


class CompactTests(unittest.TestCase):
    def test_large_plan_omits_bodies_history_and_known_ids_and_pages_exactly(self):
        rows = [{"id": "item-" + str(i), "url": "https://example.org/" + str(i),
                 "components": ["body", "comments"], "prior_deliveries": ["FULL-HISTORY" * 50],
                 "body": "FULL-ORIGINAL" * 100} for i in range(10000)]
        plan = {"workflow": "seek", "generated_at": "2026-12-04T21:30:00+00:00", "sources": [],
                "targets": rows, "pending": rows, "discussion_refresh": [],
                "known_item_ids": [row["id"] for row in rows]}
        first = compact_plan(plan, limit=3)
        encoded = json.dumps(first)
        self.assertLess(len(encoded), 3000)
        self.assertNotIn("FULL-HISTORY", encoded)
        self.assertNotIn("FULL-ORIGINAL", encoded)
        self.assertEqual(first["counts"]["targets"], 10000)
        second = compact_plan(plan, limit=3, cursor=first["next_cursor"])
        self.assertEqual([row["id"] for row in second["entries"]], ["item-3", "item-4", "item-5"])
        changed = deepcopy(plan)
        changed["targets"][9000]["body"] = "A changed omitted field"
        with self.assertRaisesRegex(ValidationError, "Stale plan cursor"):
            compact_plan(changed, cursor=first["next_cursor"])

    def test_cli_cursor_preserves_window_and_small_source_pages(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            initialize(root)
            def invoke(extra):
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(["--root", str(root), "plan", "--compact", "--limit", "2", *extra]), 0)
                return json.loads(output.getvalue())
            first = invoke([])
            second = invoke(["--cursor", first["next_cursor"]])
            self.assertEqual(first["generated_at"], second["generated_at"])
            self.assertEqual(first["plan_sha256"], second["plan_sha256"])
            self.assertEqual(len(second["entries"]), 2)
            self.assertIsNone(second["next_cursor"])
            self.assertFalse(set(row["id"] for row in first["entries"]) & set(row["id"] for row in second["entries"]))

    def test_invalid_and_oversized_cursors_and_page_limits_are_rejected(self):
        for token in ("!bad", "a" * 2048, "e30"):
            with self.subTest(token=token[:10]), self.assertRaises(ValidationError):
                decode_cursor(token)
        for limit in (0, 26, -1):
            with self.assertRaises(ValidationError):
                compact_plan({"workflow": "feed"}, limit=limit)


if __name__ == "__main__":
    unittest.main()

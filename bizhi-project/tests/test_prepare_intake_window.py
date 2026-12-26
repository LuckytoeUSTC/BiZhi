import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "prepare_intake", Path(__file__).resolve().parents[1] / "tools" / "prepare_intake.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class FrozenWindowTest(unittest.TestCase):
    def test_later_source_retains_boundary_item(self):
        doc = {
            "observed_at": "2026-12-26T12:40:00+00:00",
            "collection_id": "test",
            "galaster": [{
                "title": "Boundary answer",
                "url": "https://www.zhihu.com/question/123/answer/456",
                "published_at": "2026-12-16T12:35:00+00:00",
            }],
            "source_coverage": {"galaster": {"reached_boundary": True}},
        }
        [(key, batch)], missing = mod.convert(doc, 10, "2026-12-16T12:33:38+00:00")
        self.assertEqual(key, "galaster")
        self.assertEqual(len(batch["items"]), 1)
        self.assertFalse(missing)
        self.assertEqual(batch["run"]["coverage"]["window_start"], "2026-12-16T12:33:38+00:00")
        self.assertEqual(batch["run"]["coverage"]["window_end"], doc["observed_at"])
        [(key, legacy)], _ = mod.convert(doc)
        self.assertEqual(legacy["items"], [])

    def test_invalid_future_cutoff_rejected(self):
        with self.assertRaises(ValueError):
            mod.convert({"observed_at": "2026-12-26T12:40:00+00:00"}, window_start="2026-12-27T00:00:00+00:00")


if __name__ == "__main__":
    unittest.main()

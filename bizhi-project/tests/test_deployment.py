"""New publication receipts cannot fall back to retired destinations."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

from bizhiproof.cli import build_site, initialize, main, mark_published
from bizhiproof.deployment import READER_ROUTE, READER_URL
from bizhiproof.safety import ValidationError
from bizhiproof.storage import atomic_json


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        initialize(self.root)
        build_site(self.root)
        self.feed = self.root / "dist/data/feed.json"

    def test_missing_or_wrong_configuration_cannot_record_a_publication(self):
        before = (self.root / "data/state.json").read_bytes()
        with self.assertRaisesRegex(ValidationError, "configuration is required"):
            mark_published(self.root, self.feed, READER_URL)
        for key, value in (("repository_full_name", "LuckytoeUSTC/luckytoeustc.github.io"),
                           ("repository_id", 1450026826), ("required_visibility", "private"),
                           ("branch", "main"), ("path_prefix", "bizhi/"),
                           ("canonical_data_in_reader", True), ("canonical_repository_public", False)):
            atomic_json(self.root / "config/deployment.json", dict(READER_ROUTE, reader_url=READER_URL, **{key: value}))
            with self.subTest(key=key), self.assertRaisesRegex(ValidationError, "independent BiZhi"):
                mark_published(self.root, self.feed, READER_URL)
        self.assertEqual((self.root / "data/state.json").read_bytes(), before)

    def test_cli_rejects_retired_urls_and_accepts_only_the_independent_reader(self):
        atomic_json(self.root / "config/deployment.json", dict(READER_ROUTE, reader_url=READER_URL))
        before = (self.root / "data/state.json").read_bytes()
        for url in ("https://luckytoeustc.github.io/bizhi/",
                    "https://lucky-bizhi-reader.oddknoll4.chatgpt.site/",
                    "https://example.org/reader/"):
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                code = main(["--root", str(self.root), "mark-published", "--feed", str(self.feed), "--url", url])
            self.assertEqual(code, 2)
            self.assertEqual((self.root / "data/state.json").read_bytes(), before)
        self.assertTrue(mark_published(self.root, self.feed, READER_URL)["recorded"])
        self.assertFalse(mark_published(self.root, self.feed, READER_URL)["recorded"])


if __name__ == "__main__":
    unittest.main()

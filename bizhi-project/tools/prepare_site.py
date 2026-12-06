"""Stage only a verified public reader bundle into its configured Site."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof.layout import output_directory
from bizhiproof.model import validate_feed
from bizhiproof.public_bundle import read_public_bundle
from bizhiproof.safety import ValidationError
from bizhiproof.state_shards import _fsync_directory, _safe_path
from bizhiproof.storage import StateLock


ASSETS = {"index.html", "app.js", "styles.css", "data/feed.json"}
RUN_FIELDS = {"id", "source_id", "activity", "purpose", "collection_id",
              "started_at", "finished_at", "status"}
SOURCE_FIELDS = {"id", "enabled", "platform", "author"}


def validated_reader(source, expected_feed_sha256):
    """Return the exact public closure; caller must hold the project state lock."""
    feed_path = source / "data/feed.json"
    feed_bytes = _safe_path(feed_path).read_bytes()
    digest = hashlib.sha256(feed_bytes).hexdigest()
    if digest != expected_feed_sha256:
        raise ValidationError("Prepared feed SHA-256 differs from the expected build")
    index = json.loads(feed_bytes)
    if index.get("storage_format") != "bizhi-public-bundle-v1":
        raise ValidationError("Reader preparation requires the current sharded public projection")
    full_feed = read_public_bundle(feed_path)
    validate_feed(full_feed)
    if (set(full_feed) - {"schema_version", "updated_at", "items", "runs", "sources", "tide", "authors"}
            or len(full_feed["runs"]) > 2
            or any(set(run) - RUN_FIELDS for run in full_feed["runs"])
            or any(set(source) - SOURCE_FIELDS for source in full_feed["sources"])
            or any(set(source.get("author", {})) - {"id", "name", "url"}
                   for source in full_feed["sources"])):
        raise ValidationError("Reader build contains internal acquisition metadata")
    allowed = set(ASSETS)
    allowed.update("data/" + item["content_ref"]["path"] for item in index["items"])
    actual = set()
    for path in source.rglob("*"):
        _safe_path(path)
        if path.is_file():
            actual.add(path.relative_to(source).as_posix())
        elif not path.is_dir():
            raise ValidationError("Non-file entry in the reader build")
    if actual != allowed:
        raise ValidationError("Reader build differs from the public allowlist: "
                              + json.dumps({"unexpected": sorted(actual - allowed),
                                            "missing": sorted(allowed - actual)}))
    return feed_bytes, full_feed, allowed


def _exchange(staged, destination):
    if not destination.exists():
        os.replace(staged, destination)
    else:
        if destination.is_symlink() or not destination.is_dir():
            raise ValidationError("Site dist must be a regular directory")
        exchange = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
        if exchange is None:
            raise ValidationError("Atomic directory exchange is unavailable; Site dist was not changed")
        exchange.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        exchange.restype = ctypes.c_int
        if exchange(-100, os.fsencode(staged), -100, os.fsencode(destination), 2) != 0:
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error))
    _fsync_directory(destination.parent)


def prepare_site(root, site_root, expected_feed_sha256, expected_site_id, output="dist"):
    if not isinstance(expected_site_id, str) or not expected_site_id:
        raise ValidationError("An explicit Site project ID is required")
    root = _safe_path(root)
    site_root = _safe_path(site_root)
    source = output_directory(root, output)
    destination = site_root / "dist"
    if (not site_root.is_dir() or site_root == root or site_root.is_relative_to(root)
            or root.is_relative_to(site_root)):
        raise ValidationError("Use a separate existing Site checkout")
    manifest = _safe_path(site_root / ".openai/hosting.json")
    if json.loads(manifest.read_bytes()).get("project_id") != expected_site_id:
        raise ValidationError("Site project ID does not match the requested destination")
    with StateLock(root):
        feed_bytes, full_feed, allowed = validated_reader(source, expected_feed_sha256)
        digest = hashlib.sha256(feed_bytes).hexdigest()
        staged = Path(tempfile.mkdtemp(prefix=".bizhi-site-", dir=site_root))
        rows = []
        try:
            for relative in sorted(allowed):
                raw = _safe_path(source / relative).read_bytes()
                raw.decode("ascii")
                target = staged / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("wb") as handle:
                    handle.write(raw)
                    handle.flush()
                    os.fsync(handle.fileno())
                rows.append({"path": relative, "bytes": len(raw),
                             "sha256": hashlib.sha256(raw).hexdigest()})
            if (source / "data/feed.json").read_bytes() != feed_bytes:
                raise ValidationError("Build generation changed while preparing the Site")
            if (staged / "data/feed.json").read_bytes() != feed_bytes:
                raise ValidationError("Staged feed differs from the verified index")
            validate_feed(read_public_bundle(staged / "data/feed.json"))
            for directory in sorted((path for path in staged.rglob("*") if path.is_dir()),
                                    key=lambda path: len(path.parts), reverse=True):
                _fsync_directory(directory)
            _fsync_directory(staged)
            _exchange(staged, destination)
            delivered = set()
            for path in destination.rglob("*"):
                _safe_path(path)
                if path.is_file():
                    delivered.add(path.relative_to(destination).as_posix())
            if delivered != allowed:
                raise ValidationError("Site readback contains an unexpected file inventory")
            for row in rows:
                raw = (destination / row["path"]).read_bytes()
                if len(raw) != row["bytes"] or hashlib.sha256(raw).hexdigest() != row["sha256"]:
                    raise ValidationError("Site readback differs from the prepared inventory")
        finally:
            if staged.exists():
                shutil.rmtree(staged)
    return {"site_id": expected_site_id, "output": str(destination), "feed_sha256": digest,
            "files": len(rows), "bytes": sum(row["bytes"] for row in rows),
            "inventory": rows, "deployed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--output", default="dist")
    parser.add_argument("--site-root", type=Path, required=True)
    parser.add_argument("--expect-feed-sha256", required=True)
    parser.add_argument("--expect-site-id", required=True)
    args = parser.parse_args()
    try:
        result = prepare_site(args.root, args.site_root, args.expect_feed_sha256,
                              args.expect_site_id, args.output)
    except (OSError, ValueError, UnicodeError) as error:
        parser.exit(1, f"Site preparation rejected: {error}\n")
    print(json.dumps({key: value for key, value in result.items()
                      if key != "inventory"}, ensure_ascii=True))


if __name__ == "__main__":
    main()

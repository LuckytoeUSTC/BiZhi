"""Small public indexes backed by immutable, content-addressed item files."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from .safety import ValidationError
from .state_shards import _fsync_directory


PUBLIC_BUNDLE_FORMAT = "bizhi-public-bundle-v1"
CONTENT_FIELDS = frozenset({"body", "images", "comments", "ai_review"})
INDEX_FIELDS = frozenset({"last_checked_at", "change_kind"})
ITEM_PATH = re.compile(r"items/([0-9a-f]{64})\.json\Z")


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("ascii")


def _read_json(path):
    try:
        raw = path.read_bytes()
        return raw, json.loads(raw)
    except (OSError, ValueError, UnicodeError) as exc:
        raise ValidationError(f"Could not read public bundle file {path}: {exc}") from exc


def _atomic_bytes(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValidationError(f"Public bundle files cannot be symlinks: {path}")
    if path.exists() and path.read_bytes() == raw:
        return
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
            temporary = handle.name
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def _metadata(item):
    return {key: deepcopy(value) for key, value in item.items() if key not in CONTENT_FIELDS}


def _payload(item):
    return {key: value for key, value in item.items() if key not in INDEX_FIELDS}


def write_public_bundle(output, full_feed):
    """Write changed immutable items before replacing output/data/feed.json."""
    if not isinstance(full_feed, dict) or not isinstance(full_feed.get("items"), list):
        raise ValidationError("Public bundle requires a full public feed")
    if "storage_format" in full_feed:
        raise ValidationError("Public bundle input must be an expanded feed")
    output = Path(output)
    data = output / "data"
    item_directory = data / "items"
    if data.is_symlink() or item_directory.is_symlink():
        raise ValidationError("Public bundle directories cannot be symlinks")
    index = {key: deepcopy(value) for key, value in full_feed.items() if key != "items"}
    index["storage_format"] = PUBLIC_BUNDLE_FORMAT
    index["items"] = []
    seen = set()
    paths = []
    item_directory.mkdir(parents=True, exist_ok=True)
    for item in full_feed["items"]:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"] or item["id"] in seen or "content_ref" in item:
            raise ValidationError("Public bundle requires unique full item IDs")
        seen.add(item["id"])
        raw = _json_bytes(_payload(item))
        digest = hashlib.sha256(raw).hexdigest()
        relative = f"items/{digest}.json"
        path = data / relative
        if path.is_symlink() or (path.exists() and path.read_bytes() != raw):
            raise ValidationError(f"Immutable public item differs from its digest: {path}")
        _atomic_bytes(path, raw)
        paths.append(path)
        metadata = _metadata(item)
        metadata["content_ref"] = {"path": relative, "sha256": digest}
        index["items"].append(metadata)
    raw_index = _json_bytes(index)
    feed_path = data / "feed.json"
    # Persist shard names and their directory before publishing references.
    _fsync_directory(item_directory)
    _fsync_directory(data)
    _atomic_bytes(feed_path, raw_index)
    _fsync_directory(data)
    return {
        "feed": str(feed_path),
        "feed_sha256": hashlib.sha256(raw_index).hexdigest(),
        "items": len(index["items"]),
        "shards": len(paths),
        "index": index,
    }


def _expand_public_bundle(feed_path):
    feed_path = Path(feed_path)
    _, index = _read_json(feed_path)
    if not isinstance(index, dict) or not isinstance(index.get("items"), list):
        raise ValidationError("Invalid public feed envelope")
    marker = index.get("storage_format")
    if marker is None:
        return index, []
    if marker != PUBLIC_BUNDLE_FORMAT:
        raise ValidationError("Unknown public bundle format")
    if feed_path.is_symlink() or feed_path.parent.is_symlink() or (feed_path.parent / "items").is_symlink():
        raise ValidationError("Public bundle paths cannot be symlinks")
    full_feed = {key: deepcopy(value) for key, value in index.items()
                 if key not in {"storage_format", "items"}}
    full_feed["items"] = []
    paths = []
    seen = set()
    for metadata in index["items"]:
        if not isinstance(metadata, dict) or not isinstance(metadata.get("id"), str) or not metadata["id"] or metadata["id"] in seen:
            raise ValidationError("Public index requires unique item IDs")
        seen.add(metadata["id"])
        reference = metadata.get("content_ref")
        match = ITEM_PATH.fullmatch(reference.get("path", "")) if isinstance(reference, dict) and isinstance(reference.get("path"), str) else None
        if not match or set(reference) != {"path", "sha256"} or reference.get("sha256") != match.group(1):
            raise ValidationError("Invalid public item reference")
        path = feed_path.parent / reference["path"]
        if path.is_symlink() or path.resolve().parent != (feed_path.parent / "items").resolve():
            raise ValidationError("Public item reference escapes its bundle")
        raw, item = _read_json(path)
        if hashlib.sha256(raw).hexdigest() != reference["sha256"]:
            raise ValidationError(f"Public item checksum mismatch: {path}")
        expected = {key: value for key, value in metadata.items() if key != "content_ref"}
        if not isinstance(item, dict) or "content_ref" in item or _metadata(_payload(item)) != _payload(expected):
            raise ValidationError(f"Public item metadata mismatch: {path}")
        expanded = _payload(item)
        expanded.update({key: deepcopy(value) for key, value in expected.items() if key in INDEX_FIELDS})
        full_feed["items"].append(expanded)
        paths.append(path)
    return full_feed, paths


def read_public_bundle(feed_path):
    """Expand and verify a bundle, or read an unchanged legacy full feed."""
    return _expand_public_bundle(feed_path)[0]


def public_item_paths(feed_path):
    """Return only verified item files referenced by the current public index."""
    return _expand_public_bundle(feed_path)[1]

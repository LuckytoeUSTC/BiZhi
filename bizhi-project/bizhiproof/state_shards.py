"""Content-addressed item storage with an atomic canonical-state index."""

from __future__ import annotations

import base64
import binascii
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import zlib

from .safety import ValidationError


STORAGE_KEY = "_storage"
STORAGE_FORMAT = "bizhiproof-item-shards-v1"
INDEX_ITEM_FIELDS = frozenset({"last_checked_at", "change_kind"})
ITEM_STORAGE_KEY = "_item_storage"
ITEM_STORAGE_FORMAT = "bizhiproof-gzip-v1"
ITEM_COMPRESSION_THRESHOLD = 256 * 1024
MAX_ITEM_BYTES = 16 * 1024 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")


def is_state_path(path):
    path = Path(path)
    return path.name == "state.json" and path.parent.name == "data"


def is_logical_state(value):
    return (isinstance(value, dict) and value.get("schema_version") == 1
            and isinstance(value.get("items"), dict)
            and isinstance(value.get("runs"), list))


def _safe_path(path):
    path = Path(os.path.abspath(path))
    for candidate in reversed((path, *path.parents)):
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode):
            raise ValidationError(f"State storage cannot use a symlink: {candidate}")
        if candidate != path and not stat.S_ISDIR(info.st_mode):
            raise ValidationError(f"State storage parent is not a directory: {candidate}")
    return path


def _read_bytes(path):
    path = _safe_path(path)
    descriptor = None
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValidationError(f"State storage requires a regular file: {path}")
        with os.fdopen(descriptor, "rb") as handle:
            descriptor = None
            return handle.read()
    except OSError as exc:
        raise ValidationError(f"Could not read state storage at {path}: {exc}") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)


def _decode_json(raw, path, *, ascii_only=False):
    try:
        return json.loads(raw.decode("ascii" if ascii_only else "utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Could not read JSON at {path}: {exc}") from exc


def _read_document(path):
    return _decode_json(_read_bytes(path), path)


def _decode_item(raw, path):
    item = _decode_json(raw, path, ascii_only=True)
    if not isinstance(item, dict) or ITEM_STORAGE_KEY not in item:
        return item
    if (set(item) != {ITEM_STORAGE_KEY, "id", "sha256", "data"}
            or item.get(ITEM_STORAGE_KEY) != ITEM_STORAGE_FORMAT
            or not isinstance(item.get("id"), str) or not item["id"]
            or not isinstance(item.get("sha256"), str) or not SHA256.fullmatch(item["sha256"])
            or not isinstance(item.get("data"), str)):
        raise ValidationError("Invalid compressed state item envelope")
    try:
        compressed = base64.b64decode(item["data"], validate=True)
        decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
        decoded = decoder.decompress(compressed, MAX_ITEM_BYTES + 1)
    except (binascii.Error, ValueError, zlib.error) as exc:
        raise ValidationError(f"Invalid compressed state item data: {path}") from exc
    if len(decoded) > MAX_ITEM_BYTES or decoder.unconsumed_tail:
        raise ValidationError("Compressed state item exceeds the decompression limit")
    if not decoder.eof or decoder.unused_data:
        raise ValidationError("Compressed state item must contain one complete gzip stream")
    if hashlib.sha256(decoded).hexdigest() != item["sha256"]:
        raise ValidationError(f"Compressed state item logical hash mismatch: {path}")
    logical = _decode_json(decoded, path, ascii_only=True)
    if (not isinstance(logical, dict) or logical.get("id") != item["id"]
            or ITEM_STORAGE_KEY in logical):
        raise ValidationError("Compressed state item identity disagrees with its envelope")
    return logical


def _index_parts(path, document):
    if not isinstance(document, dict) or STORAGE_KEY not in document:
        return None
    if not is_state_path(path):
        raise ValidationError("Sharded state indexes must be stored at data/state.json")
    marker = document[STORAGE_KEY]
    if (not isinstance(marker, dict) or not {"format", "deliveries"}.issubset(marker)
            or set(marker) - {"format", "deliveries", "item_metadata"}
            or marker.get("format") != STORAGE_FORMAT):
        raise ValidationError("Unsupported canonical-state storage format")
    if not is_logical_state(document):
        raise ValidationError("Invalid sharded canonical-state envelope")
    deliveries = marker["deliveries"]
    if (not isinstance(deliveries, dict)
            or set(deliveries) - set(document["items"])
            or any(not isinstance(value, list) for value in deliveries.values())):
        raise ValidationError("Invalid per-item delivery index")
    metadata = marker.get("item_metadata", {})
    if (not isinstance(metadata, dict) or set(metadata) - set(document["items"])
            or any(not isinstance(value, dict) or set(value) - INDEX_ITEM_FIELDS
                   for value in metadata.values())):
        raise ValidationError("Invalid per-item observation metadata index")
    references = []
    for identity, reference in document["items"].items():
        if not isinstance(identity, str) or not identity:
            raise ValidationError("State item identities must be nonempty strings")
        if not isinstance(reference, dict) or set(reference) != {"path", "sha256"}:
            raise ValidationError("Every state item must reference an exact hashed shard")
        digest = reference["sha256"]
        if not isinstance(digest, str) or not SHA256.fullmatch(digest):
            raise ValidationError("State item shard hash must be lowercase SHA-256")
        if reference["path"] != f"items/{digest}.json":
            raise ValidationError("State item shard path must match its content hash")
        references.append((identity, _safe_path(Path(path).parent / reference["path"]), digest))
    return references, deliveries, metadata


def _load_references(path, document):
    parts = _index_parts(path, document)
    if parts is None:
        return None
    references, deliveries, metadata = parts
    items, paths = {}, []
    for identity, shard_path, digest in references:
        raw = _read_bytes(shard_path)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValidationError(f"State item shard content hash mismatch: {shard_path}")
        item = _decode_item(raw, shard_path)
        if not isinstance(item, dict) or item.get("id") != identity:
            raise ValidationError("State item shard identity disagrees with its index key")
        if "deliveries" in item:
            raise ValidationError("Item deliveries must be stored only in the state index")
        if set(metadata.get(identity, {})).intersection(item):
            raise ValidationError("Index-owned item metadata must not also be stored in its shard")
        item.update(metadata.get(identity, {}))
        if identity in deliveries:
            item["deliveries"] = deliveries[identity]
        items[identity] = item
        paths.append(shard_path)
    return items, sorted(set(paths))


def load_state(path):
    """Read a legacy ledger or reconstruct its current immutable item shards."""
    path = _safe_path(path)
    document = _read_document(path)
    loaded = _load_references(path, document)
    if loaded is None:
        return document
    result = {key: value for key, value in document.items() if key != STORAGE_KEY}
    result["items"] = loaded[0]
    return result


def state_item_paths(index_path, raw_document=None):
    """Return only validated shards referenced by the supplied canonical index."""
    index_path = _safe_path(index_path)
    document = _read_document(index_path) if raw_document is None else raw_document
    loaded = _load_references(index_path, document)
    return [] if loaded is None else loaded[1]


def state_file_closure(index_path):
    """Inventory the current index and shards, excluding superseded local blobs."""
    index_path = _safe_path(index_path)
    return [index_path, *state_item_paths(index_path)]


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def _encode_item(item):
    if ITEM_STORAGE_KEY in item:
        raise ValidationError("Logical state items cannot contain a storage envelope marker")
    raw = _json_bytes(item)
    if len(raw) > MAX_ITEM_BYTES:
        raise ValidationError("State item exceeds the supported decompression limit")
    if len(raw) <= ITEM_COMPRESSION_THRESHOLD:
        return raw
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", filename="", mtime=0, compresslevel=9) as handle:
        handle.write(raw)
    return _json_bytes({ITEM_STORAGE_KEY: ITEM_STORAGE_FORMAT, "id": item["id"],
                        "sha256": hashlib.sha256(raw).hexdigest(),
                        "data": base64.b64encode(buffer.getvalue()).decode("ascii")})


def _encode_state(value):
    if not is_logical_state(value) or STORAGE_KEY in value:
        raise ValidationError("Expected a logical canonical state, not a storage index")
    references, deliveries, metadata, blobs = {}, {}, {}, {}
    for identity, item in value["items"].items():
        if not isinstance(identity, str) or not identity or not isinstance(item, dict) or item.get("id") != identity:
            raise ValidationError("Canonical item identity disagrees with its state key")
        if "deliveries" in item:
            if not isinstance(item["deliveries"], list):
                raise ValidationError("Item deliveries must be an array")
            deliveries[identity] = item["deliveries"]
        observation = {key: item[key] for key in INDEX_ITEM_FIELDS if key in item}
        if observation:
            metadata[identity] = observation
        raw = _encode_item({key: entry for key, entry in item.items()
                            if key != "deliveries" and key not in INDEX_ITEM_FIELDS})
        digest = hashlib.sha256(raw).hexdigest()
        relative = f"items/{digest}.json"
        references[identity] = {"path": relative, "sha256": digest}
        blobs[relative] = raw
    index = {**value, "items": references,
             STORAGE_KEY: {"format": STORAGE_FORMAT, "deliveries": deliveries,
                           "item_metadata": metadata}}
    return _json_bytes(index), blobs


def _fsync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                         | getattr(os, "O_NOFOLLOW", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _write_immutable(path, raw):
    path = _safe_path(path)
    if path.exists():
        if _read_bytes(path) != raw:
            raise ValidationError(f"Existing immutable state shard has changed: {path}")
        return False
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent,
                                         prefix=".item-", delete=False) as handle:
            name = handle.name
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        _safe_path(path)
        try:
            os.link(name, path, follow_symlinks=False)
        except FileExistsError:
            if _read_bytes(path) != raw:
                raise ValidationError(f"Existing immutable state shard has changed: {path}")
            return False
        return True
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def _commit_index(path, raw):
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent,
                                         prefix=f".{path.name}.", delete=False) as handle:
            name = handle.name
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        _safe_path(path)
        os.replace(name, path)
        _fsync_directory(path.parent)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def write_state(path, value):
    """Stage immutable items, then publish their small index as the last write."""
    path = _safe_path(path)
    if not is_state_path(path):
        raise ValidationError("Sharded state indexes must be stored at data/state.json")
    index_bytes, blobs = _encode_state(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    items_path = _safe_path(path.parent / "items")
    items_path.mkdir(exist_ok=True)
    _safe_path(items_path)
    for relative, raw in blobs.items():
        _write_immutable(path.parent / relative, raw)
    # Make every referenced new blob durable before the index can name it.
    _fsync_directory(items_path)
    _fsync_directory(path.parent)
    _commit_index(path, index_bytes)

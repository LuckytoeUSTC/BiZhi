"""Atomic JSON persistence and a short exclusive mutation lock."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile

try:
    import fcntl
except ImportError:
    fcntl = None

from .safety import ValidationError
from .state_shards import (is_logical_state, is_state_path, load_state,
                           state_file_closure, state_item_paths, write_state,
                           _fsync_directory)


def load_json(path):
    if is_state_path(path):
        return load_state(path)
    try:
        with Path(path).open(encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Could not read JSON at {path}: {exc}") from exc


def atomic_json(path, value):
    path = Path(path)
    if is_state_path(path) and is_logical_state(value):
        write_state(path, value)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
            name = handle.name
            json.dump(value, handle, ensure_ascii=True, sort_keys=True, indent=2,
                      allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
        _fsync_directory(path.parent)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


class StateLock:
    def __init__(self, root):
        self.path = Path(root) / ".bizhi-state.lock"
        self.legacy_path = Path(root) / "data" / ".state.lock"
        self._descriptor = None

    def __enter__(self):
        if fcntl is None:
            raise ValidationError("State mutations require POSIX file locking; use Linux, macOS, or WSL")
        if self._descriptor is not None:
            raise ValidationError("This state lock is already held")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValidationError("Another mutation holds .bizhi-state.lock; retry after it completes") from exc
            if self.legacy_path.exists():
                raise ValidationError(
                    "Legacy data/.state.lock exists; stop old-version writers and verify the "
                    "recorded owner has exited before removing only that legacy file"
                )
        except BaseException:
            os.close(descriptor)
            raise
        self._descriptor = descriptor
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        descriptor, self._descriptor = self._descriptor, None
        if descriptor is not None:
            # Keep the inode: unlinking could let concurrent holders lock different files.
            os.close(descriptor)


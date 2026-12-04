"""Storage failures must preserve existing data and allow safe recovery."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from bizhiproof import storage
from bizhiproof.safety import ValidationError
from bizhiproof.storage import StateLock, atomic_json, load_json


ROOT = Path(__file__).resolve().parents[1]
HOLDER = """
import sys
from bizhiproof.storage import StateLock
with StateLock(sys.argv[1]):
    print('locked', flush=True)
    sys.stdin.read()
"""


class AtomicPersistenceTests(unittest.TestCase):
    def test_failure_before_replace_preserves_original_and_removes_temporary_file(self):
        for operation in ("fsync", "replace"):
            with self.subTest(operation=operation), tempfile.TemporaryDirectory() as directory:
                target = Path(directory) / "state.json"
                atomic_json(target, {"items": ["retained"]})
                before = target.read_bytes()
                with patch.object(storage.os, operation, side_effect=OSError("injected write failure")):
                    with self.assertRaisesRegex(OSError, "injected write failure"):
                        atomic_json(target, {"items": ["replacement"]})
                self.assertEqual(target.read_bytes(), before)
                self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_serialization_failure_preserves_original(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "state.json"
            atomic_json(target, {"items": ["retained"]})
            before = target.read_bytes()
            with self.assertRaises(TypeError):
                atomic_json(target, {"items": [object()]})
            self.assertEqual(target.read_bytes(), before)
            self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_nonfinite_json_is_rejected_without_replacing_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "config.json"
            atomic_json(target, {"limit": 10})
            before = target.read_bytes()
            for value in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    atomic_json(target, {"limit": value})
                self.assertEqual(target.read_bytes(), before)
                self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_directory_flush_failure_does_not_report_success(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "config.json"
            atomic_json(target, {"version": 1})
            with patch.object(storage, "_fsync_directory", side_effect=OSError("directory flush failed")):
                with self.assertRaisesRegex(OSError, "directory flush failed"):
                    atomic_json(target, {"version": 2})
            self.assertEqual(load_json(target), {"version": 2})

    def test_unavailable_lock_backend_fails_closed_but_reads_remain_available(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "state.json"
            atomic_json(target, {"items": ["retained"]})
            with patch.object(storage, "fcntl", None):
                self.assertEqual(load_json(target), {"items": ["retained"]})
                with self.assertRaisesRegex(ValidationError, "POSIX file locking"):
                    with StateLock(root):
                        self.fail("Unsupported lock backend admitted a mutation")
            self.assertFalse((root / ".bizhi-state.lock").exists())


@unittest.skipIf(storage.fcntl is None, "POSIX file locking is not available")
class StateLockRecoveryTests(unittest.TestCase):
    def test_killed_writer_releases_lock_without_losing_exclusion_or_existing_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "data" / "state.json"
            atomic_json(target, {"items": ["retained"]})
            before = target.read_bytes()
            process = subprocess.Popen(
                [sys.executable, "-c", HOLDER, directory], cwd=ROOT,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            )
            try:
                self.assertEqual(process.stdout.readline().strip(), "locked")
                with self.assertRaisesRegex(ValidationError, "Another mutation"):
                    with StateLock(root):
                        self.fail("Two processes entered the mutation section")
                inode = (root / ".bizhi-state.lock").stat().st_ino
                process.kill()
                process.wait(timeout=5)
                with StateLock(root):
                    self.assertEqual(target.read_bytes(), before)
                    with self.assertRaises(ValidationError):
                        with StateLock(root):
                            self.fail("Recovery lost mutual exclusion")
                self.assertEqual((root / ".bizhi-state.lock").stat().st_ino, inode)
                with StateLock(root):
                    pass
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
                process.stdin.close()
                process.stdout.close()

    def test_exception_releases_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(RuntimeError, "injected mutation failure"):
                with StateLock(directory):
                    raise RuntimeError("injected mutation failure")
            with StateLock(directory):
                pass

    def test_reentering_one_lock_does_not_release_its_original_hold(self):
        with tempfile.TemporaryDirectory() as directory:
            lock = StateLock(directory)
            with lock:
                with self.assertRaisesRegex(ValidationError, "already held"):
                    with lock:
                        self.fail("Reentrant mutation was admitted")
                with self.assertRaises(ValidationError):
                    with StateLock(directory):
                        self.fail("The original hold was lost")
            with StateLock(directory):
                pass

    def test_legacy_marker_requires_explicit_owner_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            legacy = root / "data" / ".state.lock"
            legacy.parent.mkdir()
            legacy.write_text("12345", encoding="ascii")
            with self.assertRaisesRegex(ValidationError, "verify the recorded owner"):
                with StateLock(root):
                    self.fail("An unverified legacy lock was ignored")
            self.assertEqual(legacy.read_text(encoding="ascii"), "12345")
            legacy.unlink()
            with StateLock(root):
                pass


if __name__ == "__main__":
    unittest.main()

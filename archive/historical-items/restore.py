"""Verify and restore the private historical item archive with Python stdlib."""

import argparse
import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def restore(archive_root, destination=None):
    manifest = json.loads((archive_root / "manifest.json").read_bytes())
    if manifest.get("format") != "bizhiproof-historical-items-tar-gzip-parts-v1":
        raise ValueError("Unknown historical archive format")
    compressed = bytearray()
    for number, record in enumerate(manifest["parts"], 1):
        if record["path"] != f"parts/{number:06d}.json":
            raise ValueError("Unexpected archive part ordering")
        path = archive_root / record["path"]
        if path.is_symlink():
            raise ValueError("Archive part cannot be a symlink")
        raw = path.read_bytes()
        if len(raw) != record["bytes"] or digest(raw) != record["sha256"]:
            raise ValueError("Encoded archive part checksum mismatch")
        part = json.loads(raw)
        if (part.get("format") != "bizhiproof-archive-part-v1"
                or part.get("index") != number or part.get("count") != len(manifest["parts"])
                or part.get("archive_sha256") != manifest["archive_sha256"]
                or part.get("offset") != len(compressed)):
            raise ValueError("Archive part metadata mismatch")
        decoded = base64.b64decode(part["data"], validate=True)
        if (len(decoded) != record["decoded_bytes"] or digest(decoded) != record["decoded_sha256"]
                or len(decoded) != part["decoded_bytes"] or digest(decoded) != part["decoded_sha256"]):
            raise ValueError("Decoded archive part checksum mismatch")
        compressed.extend(decoded)
    compressed = bytes(compressed)
    if len(compressed) != manifest["archive_bytes"] or digest(compressed) != manifest["archive_sha256"]:
        raise ValueError("Complete archive checksum mismatch")
    expected = {row["path"]: row for row in manifest["files"]}
    if len(expected) != len(manifest["files"]):
        raise ValueError("Duplicate historical file record")
    restored = {}
    with tarfile.open(fileobj=io.BytesIO(compressed), mode="r:gz") as archive:
        for member in archive.getmembers():
            path = PurePosixPath(member.name)
            if (not member.isfile() or member.name not in expected or member.name in restored
                    or path.is_absolute() or ".." in path.parts
                    or not re.fullmatch(r"(?:bizhi-project|bizhi)/data/items/[0-9a-f]{64}\.json", member.name)):
                raise ValueError("Unsafe or unexpected historical archive member")
            record = expected[member.name]
            if member.size != record["bytes"]:
                raise ValueError("Historical archive member size mismatch")
            raw = archive.extractfile(member).read()
            if len(raw) != record["bytes"] or digest(raw) != record["sha256"]:
                raise ValueError("Historical item checksum mismatch")
            restored[member.name] = raw
    if set(restored) != set(expected):
        raise ValueError("Historical archive is incomplete")
    if destination is not None:
        destination = destination.resolve()
        destination.mkdir(parents=True, exist_ok=False, mode=0o700)
        (destination / "historical-items.tar.gz").write_bytes(compressed)
        for name, raw in restored.items():
            path = destination / "files" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    return {"valid": True, "files": len(restored), "file_bytes": sum(map(len, restored.values())),
            "archive_bytes": len(compressed), "archive_sha256": digest(compressed)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path, help="A new private directory; never an existing checkout")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    if args.verify_only == bool(args.output):
        parser.error("Choose either --verify-only or --output")
    print(json.dumps(restore(args.archive_root, args.output), sort_keys=True))

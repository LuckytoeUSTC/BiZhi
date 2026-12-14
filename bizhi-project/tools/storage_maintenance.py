#!/usr/bin/env python3
"""Bounded local storage maintenance; never calls a network service."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bizhiproof.maintenance import plan_maintenance, register_archive, run_maintenance
from bizhiproof.safety import ValidationError


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--now", help="Explicit ISO-8601 observation time with timezone")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan", help="Read-only eligibility summary")
    commands.add_parser("run", help="Archive and reclaim eligible unreferenced copies")
    register = commands.add_parser("register-archive", help="Verify an existing source archive against its exact public main Git tree")
    register.add_argument("--archive-root", type=Path, required=True)
    register.add_argument("--snapshot", type=Path, required=True)
    register.add_argument("--base-tree", type=Path, required=True)
    register.add_argument("--archive-prefix", default="archive/historical-items")
    args = parser.parse_args(argv)
    try:
        if args.command == "register-archive":
            result = register_archive(args.root, args.archive_root,
                                      json.loads(args.snapshot.read_bytes()), json.loads(args.base_tree.read_bytes()),
                                      archive_prefix=args.archive_prefix, now=args.now)
        else:
            action = plan_maintenance if args.command == "plan" else run_maintenance
            result = action(args.root, now=args.now)
        print(json.dumps(result, ensure_ascii=True, sort_keys=True))
        return 0
    except (ValidationError, OSError, ValueError, TypeError, KeyError) as exc:
        message = str(exc).replace("\n", " ")[:800]
        print(json.dumps({"format": "bizhi-storage-maintenance-summary-v1", "status": "failed",
                          "error": message, "feed_outcome_unchanged": True}, ensure_ascii=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

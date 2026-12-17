"""Small durable handoff for caller-verified manual workflows; no network access."""

import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bizhiproof import handoff
from bizhiproof.safety import ValidationError
from bizhiproof.storage import load_json


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--snapshot", type=Path, required=True, help="Caller-verified public main identity/head/tree JSON")
    parser.add_argument("--base-tree", type=Path, help="Complete caller-verified recursive tree for read-only maintenance persistence comparison")
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start")
    start.add_argument("--run-id", required=True)
    start.add_argument("--mode", choices=("feed", "seek", "launch"), default="feed")
    start.add_argument("--days", type=int, default=10)
    start.add_argument("--item-id", action="append", default=[])
    start.add_argument("--authorization-ref", action="append", default=[])
    start.add_argument("--delivery-requested", action="store_true", help="Include separately authorized deployment/receipt work")
    commands.add_parser("show")
    begin = commands.add_parser("begin")
    begin.add_argument("--action-id", required=True)
    begin.add_argument("--expect-checkpoint", required=True)
    record = commands.add_parser("record")
    record.add_argument("--action-id", required=True)
    record.add_argument("--expect-checkpoint", required=True)
    record.add_argument("--status", choices=("complete", "partial", "blocked", "skipped"), default="complete")
    record.add_argument("--evidence", type=Path, required=True)
    record.add_argument("--previous-head")
    reconcile = commands.add_parser("reconcile")
    reconcile.add_argument("--expect-checkpoint", required=True)
    reconcile.add_argument("--previous-head", required=True)
    reconcile.add_argument("--evidence-ref", required=True)
    reconcile.add_argument("--unblock", action="store_true", help="Record externally supplied approval/resolution evidence; never grant permission")
    reconcile.add_argument("--supplement-run-id", action="append", default=[], help="Explicit same-collection supplement receipt for pre-build recovery")
    args = parser.parse_args(argv)
    try:
        remote = load_json(args.snapshot)
        if args.command == "start":
            result = handoff.start(args.root, remote, run_id=args.run_id, mode=args.mode, days=args.days,
                                   item_ids=args.item_id, evidence_refs=args.authorization_ref, delivery=args.delivery_requested)
        elif args.command == "show":
            result = handoff.show(args.root, remote)
        elif args.command == "begin":
            result = handoff.begin(args.root, remote, action_id=args.action_id, expected_checkpoint=args.expect_checkpoint)
        elif args.command == "record":
            result = handoff.record_result(args.root, remote, action_id=args.action_id,
                                           expected_checkpoint=args.expect_checkpoint, status=args.status,
                                           evidence=load_json(args.evidence), previous_head=args.previous_head)
        else:
            result = handoff.reconcile(args.root, remote, expected_checkpoint=args.expect_checkpoint,
                                       evidence_ref=args.evidence_ref, previous_head=args.previous_head, unblock=args.unblock, supplement_run_ids=args.supplement_run_id)
        if args.base_tree and result.get("status") == "complete":
            from tools.publication_manifest import maintenance_persistence_status
            persistence = maintenance_persistence_status(args.root, load_json(args.base_tree), remote)
            result["maintenance_persistence"] = persistence
            result["private_persistence_required"] = persistence["private_persistence_required"]
            result["persistence_status_basis"] = "caller_verified_recursive_tree"
        print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
        return 0 if result.get("resumable", True) else 3
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print("Workflow rejected: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

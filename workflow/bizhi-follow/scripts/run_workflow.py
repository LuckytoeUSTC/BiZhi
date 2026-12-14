#!/usr/bin/env python3
"""Compact preparation and durable continuation for a caller-verified BiZhi snapshot."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", choices=("feed", "status", "seek", "launch", "resume", "continue"))
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path, help="Caller-verified public main repository identity/head/tree JSON")
    parser.add_argument("--base-tree", type=Path, help="Matching verified recursive tree for read-only maintenance persistence status")
    parser.add_argument("--remote-head", help="Compatible head assertion; must match --snapshot when supplied")
    parser.add_argument("--days", type=int, default=10)
    parser.add_argument("--item-id", action="append", default=[])
    parser.add_argument("--output", default="dist")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--run-id")
    parser.add_argument("--authorization-ref", action="append", default=[])
    parser.add_argument("--delivery-requested", action="store_true")
    return parser.parse_args()


def run_json(root, command, accepted=(0,)):
    result = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False)
    if result.returncode not in accepted:
        raise RuntimeError(json.dumps({"command": command, "returncode": result.returncode,
                                      "stderr": result.stderr[-2000:]}, ensure_ascii=True))
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError("The verified project helper did not return valid JSON.") from error


def run_cli(root, arguments):
    return run_json(root, [sys.executable, "-m", "bizhiproof", "--root", str(root), *arguments])


def progress(root, snapshot, arguments, base_tree=None):
    command = [sys.executable, str(root / "tools/workflow_progress.py"),
               "--root", str(root), "--snapshot", str(snapshot)]
    if base_tree is not None:
        command.extend(["--base-tree", str(base_tree)])
    return run_json(root, [*command, *arguments], accepted=(0, 3))


def reader_url_for(settings, deployment):
    expected = {
        "provider": "github_pages", "repository_full_name": "LuckytoeUSTC/BiZhi",
        "repository_id": 1482265102, "required_visibility": "public", "branch": "gh-pages",
        "path_prefix": "", "audience": "public", "static_directory": "dist",
        "canonical_data_in_reader": False, "canonical_repository_public": True,
        "expected_url": "https://luckytoeustc.github.io/BiZhi/",
    }
    reader = settings.get("public_reader")
    if (settings.get("reader_provider") != expected["provider"] or not isinstance(reader, dict)
            or any(reader.get(key) != value for key, value in expected.items())):
        raise ValueError("The skill must retain the owner's exact authorized GitHub Pages route.")
    url = expected["expected_url"]
    if (settings.get("reader_url") not in (None, url)
            or settings.get("public_feed_url") not in (None, url + "data/feed.json")):
        raise ValueError("An alternative reader provider or domain requires explicit owner direction.")
    if deployment is None:
        return settings.get("reader_url")
    if (not isinstance(deployment, dict)
            or any(deployment.get(key) != value for key, value in expected.items())
            or deployment.get("mode") != settings["publication_mode"]
            or deployment.get("source_repository") != settings["repository_full_name"]
            or deployment.get("source_repository_id") != settings["repository_id"]
            or deployment.get("reader_url") not in (None, url)
            or deployment.get("public_feed_url") not in (None, url + "data/feed.json")):
        raise ValueError("The verified deployment contract does not match the authorized Pages route; reconcile it before proceeding.")
    return deployment.get("reader_url")


def retirement_followup(settings, deployment, reader_url):
    retirement = deployment.get("retiring_site") if deployment is not None else None
    if retirement is None:
        return None
    if (not isinstance(retirement, dict) or retirement.get("provider") != "sites"
            or retirement.get("project_id") != "appgprj_6b133223e54c8191b54ce6161528544f"):
        raise ValueError("Only the explicitly identified extra Sites project may be retired.")
    status = retirement.get("status", retirement.get("deletion_status", "pending"))
    if status in ("deleted", "deleted_verified"):
        return None
    result = {"project_id": retirement["project_id"], "status": str(status)[:80],
              "next_action": ("Resume the authorized Sites deletion and resolve its recorded access blocker; do not start a new Feed."
                              if reader_url else "Complete Pages delivery verification before retiring the extra Sites project.")}
    blocker = retirement.get("blocked_reason", retirement.get("blocker"))
    if isinstance(blocker, str) and blocker:
        result["blocked_reason"] = blocker[:300]
    return result


def hosting_migration_followup(deployment):
    migration = deployment.get("hosting_migration") if isinstance(deployment, dict) else None
    if migration is None:
        return None
    if (not isinstance(migration, dict) or migration.get("id") != "independent-pages-20261214"
            or not isinstance(migration.get("status"), str) or not migration["status"]):
        raise ValueError("Expected the recorded independent Pages migration status.")
    result = {"id": migration["id"], "status": migration["status"][:80]}
    result["pending"] = result["status"] not in ("complete", "completed", "cancelled")
    for key, limit in (("next_action", 600), ("blocker", 300), ("evidence_ref", 512)):
        value = migration.get(key)
        if value is not None:
            if not isinstance(value, str) or any(ord(char) < 32 for char in value):
                raise ValueError("Migration follow-up fields must be bounded plain text.")
            result[key] = value[:limit]
    if result["pending"] and not result.get("next_action"):
        raise ValueError("A pending hosting migration needs its recorded next action.")
    return result


def main():
    args = parse_args()
    root = args.repo_root.resolve()
    module = "resume" if args.module == "continue" else args.module
    if not 1 <= args.days <= 365 or not 1 <= args.limit <= 50:
        raise ValueError("Use days between 1 and 365 and limit between 1 and 50.")
    if args.item_id and module != "seek":
        raise ValueError("Item selection belongs to seek; resume preserves saved targets.")
    if module in ("resume", "status") and (args.run_id or args.authorization_ref or args.delivery_requested):
        raise ValueError("Read-only continuation cannot create or change a workflow.")
    required = ("AGENTS.md", "config/sources.json", "config/creator-permissions.json", "data/state.json")
    missing = [path for path in required if not (root / path).is_file()]
    if missing:
        raise FileNotFoundError("Materialize the verified project first: " + ", ".join(missing))
    settings = json.loads((Path(__file__).resolve().parents[1] / "references/project.json").read_text())
    if (settings.get("publication_mode") != "public_git_public_reader"
            or settings.get("required_repository_visibility") != "public"):
        raise ValueError("Expected the public project repository with a separate reader branch.")
    deployment_path = root / "config/deployment.json"
    deployment = json.loads(deployment_path.read_text()) if deployment_path.is_file() else None
    reader_url = reader_url_for(settings, deployment)
    retirement = retirement_followup(settings, deployment, reader_url)
    migration = hosting_migration_followup(deployment)
    snapshot_path = args.snapshot.resolve() if args.snapshot else None
    base_tree_path = args.base_tree.resolve() if args.base_tree else None
    if base_tree_path is not None and snapshot_path is None:
        raise ValueError("--base-tree requires the matching --snapshot identity/head/tree.")
    supplied = json.loads(snapshot_path.read_text()) if snapshot_path else None
    if snapshot_path is not None:
        if (not isinstance(supplied, dict)
                or supplied.get("repository_full_name") != settings["repository_full_name"]
                or supplied.get("repository_id") != settings["repository_id"]
                or supplied.get("private") is not False or supplied.get("branch") != "main"
                or not re.fullmatch(r"[0-9a-f]{40}", supplied.get("head", ""))
                or not re.fullmatch(r"[0-9a-f]{40}", supplied.get("tree_sha", ""))):
            raise ValueError("Snapshot identity, public visibility, main branch, head, and actual tree are required.")
        if args.remote_head and args.remote_head.lower() != supplied["head"]:
            raise ValueError("--remote-head does not match the supplied snapshot.")
    elif not args.remote_head or not re.fullmatch(r"[0-9a-fA-F]{40}", args.remote_head):
        raise ValueError("Supply --snapshot, or --remote-head for compatible read-only inspection.")
    if module == "resume" and snapshot_path is None:
        raise ValueError("Resume requires --snapshot to check saved identity/head bindings.")
    if snapshot_path is None and (args.run_id or args.authorization_ref or args.delivery_requested):
        raise ValueError("Workflow creation options require --snapshot.")
    destination = (root / args.output).resolve()
    if module == "launch" and (destination == root or root not in destination.parents):
        raise ValueError("Build output must be a child directory of the project root.")
    output = {"module": module, "remote_head_supplied": supplied["head"] if supplied else args.remote_head.lower(),
              "repository_locator": settings["repository_full_name"],
              "publication_mode": settings["publication_mode"], "remote_verification_performed": False,
              "reader_url": reader_url,
              "reader_deployment_status": deployment.get("status") if isinstance(deployment, dict) else None,
              "publication_performed": False}
    checkpoint_exists = (root / "data/workflow/current.json").is_file()
    current = progress(root, snapshot_path, ["show"], base_tree_path) if snapshot_path and checkpoint_exists else None
    if module in ("status", "resume"):
        output["checkpoint"] = current
        if module == "status" or current is None:
            output["status"] = run_cli(root, ["status", "--compact", "--limit", str(args.limit)])
        if module == "resume" and current is None:
            output["next_action"] = "Read docs/handoff.md and saved task evidence; no new run was started."
    elif current and current["status"] != "complete":
        output["checkpoint"] = current
        output["next_action"] = "Continue the saved action using its checkpoint digest; do not restart."
    elif snapshot_path:
        run_id = args.run_id or (module + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                                 + "-" + uuid.uuid4().hex[:8])
        arguments = ["start", "--run-id", run_id, "--mode", module, "--days", str(args.days)]
        for identity in dict.fromkeys(args.item_id):
            arguments.extend(["--item-id", identity])
        for ref in dict.fromkeys(args.authorization_ref):
            arguments.extend(["--authorization-ref", ref])
        if args.delivery_requested:
            arguments.append("--delivery-requested")
        output["checkpoint"] = progress(root, snapshot_path, arguments, base_tree_path)
        output["next_action"] = "Begin the saved next_action before side effects; record its evidence afterward."
    elif module in ("feed", "seek"):
        arguments = ["plan", "--mode", module, "--compact", "--limit", str(args.limit), "--days", str(args.days)]
        for identity in dict.fromkeys(args.item_id):
            arguments.extend(["--item-id", identity])
        output["plan"] = run_cli(root, arguments)
        output["next_action"] = "Read-only compatibility plan; supply --snapshot before durable execution."
    else:
        raise ValueError("Launch requires --snapshot; start or resume the durable build action.")
    if module == "launch":
        output["build_output"] = str(destination)
        output["build_command"] = [sys.executable, "-m", "bizhiproof", "--root", str(root),
                                   "build", "--output", str(destination)]
    if retirement:
        output["retirement"] = retirement
        if module == "resume" and (current is None or current.get("status") == "complete"):
            output["next_action"] = retirement["next_action"]
    if migration:
        output["hosting_migration"] = migration
        if (migration["pending"] and module in ("resume", "status")
                and (current is None or current.get("status") == "complete")):
            output["next_action"] = migration["next_action"]
    print(json.dumps(output, ensure_ascii=True, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=True), file=sys.stderr)
        raise SystemExit(1)

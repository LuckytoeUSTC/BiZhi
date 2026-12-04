#!/usr/bin/env python3
"""Reuse the project's CLI for manual BiZhi workflow preparation."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", choices=("feed", "status", "seek", "launch"))
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--remote-head", required=True)
    parser.add_argument("--days", type=int, default=10)
    parser.add_argument("--item-id", action="append", default=[])
    parser.add_argument("--output", default="dist")
    return parser.parse_args()


def run_cli(root, arguments, expect_json=False):
    command = [sys.executable, "-m", "bizhiproof", "--root", str(root), *arguments]
    result = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(json.dumps({
            "command": command,
            "returncode": result.returncode,
            "stdout": result.stdout[-2000:],
            "stderr": result.stderr[-2000:],
        }, ensure_ascii=True))
    if expect_json:
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as error:
            raise RuntimeError("The current project CLI did not return valid JSON.") from error
    return result.stdout.strip()


def main():
    args = parse_args()
    root = args.repo_root.resolve()
    if not re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})", args.remote_head):
        raise ValueError("Pass the exact remote commit SHA read for this run.")
    if not 1 <= args.days <= 365:
        raise ValueError("The lookback must be between 1 and 365 days.")
    if args.item_id and args.module != "seek":
        raise ValueError("Item selection belongs to the seek module.")
    required = ("AGENTS.md", "config/sources.json", "config/creator-permissions.json", "data/state.json")
    missing = [path for path in required if not (root / path).is_file()]
    if missing:
        raise FileNotFoundError("Materialize the remote project first: " + ", ".join(missing))

    settings_path = Path(__file__).resolve().parents[1] / "references" / "project.json"
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    if (settings.get("publication_mode") != "private_git_only"
            or settings.get("required_repository_visibility") != "private"
            or settings.get("reader_url") is not None
            or settings.get("public_feed_url") is not None):
        raise ValueError("This workflow requires private Git mode with no active reader URLs.")
    persistence_steps = [
        "Verify the configured repository exists and its metadata reports private before any project write.",
        "If destination creation or access is pending, preserve prepared files and stop remote persistence; never use the historical repository as a fallback.",
        "Run publication_manifest.py --mode plan with a complete private base tree and this same --output.",
        "Read changed blobs with --mode content and --expect-sha; skip unchanged files.",
        "Persist planned source, configuration, canonical state, and prepared artifacts only to the configured private repository with an expected head; skip empty plans.",
        "Verify committed file SHAs and canonical/public item reference closures, preserving run history and existing receipts.",
        "Report private persistence separately from reader deployment; no active reader URL is configured.",
    ]
    output = {
        "module": args.module,
        "project_root": str(root),
        "remote_head_supplied": args.remote_head.lower(),
        "repository_locator": settings["repository_full_name"],
        "required_repository_visibility": settings["required_repository_visibility"],
        "publication_mode": settings["publication_mode"],
        "migration_status": settings["migration_status"],
        "remote_verification_performed": False,
        "reader_url": settings["reader_url"],
        "public_feed_url": settings["public_feed_url"],
        "requested_item_ids": list(dict.fromkeys(args.item_id)),
        "acquisition_performed": False,
        "publication_performed": False,
        "delivery_acknowledged": False,
    }

    if args.module == "status":
        output["status"] = run_cli(root, ["status", "--json"], expect_json=True)
    elif args.module in ("feed", "seek"):
        output["collection_purpose"] = "discovery" if args.module == "feed" else "supplement"
        arguments = ["plan", "--json", "--mode", args.module, "--days", str(args.days)]
        for identity in output["requested_item_ids"]:
            arguments.extend(["--item-id", identity])
        output["plan"] = run_cli(root, arguments, expect_json=True)
        output["next_steps"] = [
            "Use the plan's targets for seek, or sources/pending/discussion_refresh for feed.",
            "Combine overlapping item/component work and reuse the current browser-adapters README.",
            "Set observation purpose from collection_purpose and share one collection_id across source runs.",
            "Use the existing metadata/original/comment normalizer for each actual observation.",
            "Preserve per-item observation times, initial preview evidence, and explicit failures.",
            "Prepare required current AI Reviews before launch; reuse valid fingerprint-bound reviews.",
            "Build through launch after permitted collection and preparation.",
        ] + persistence_steps
    else:
        destination = (root / args.output).resolve()
        if destination == root or root not in destination.parents:
            raise ValueError("Build output must be a child directory of the project root.")
        feed = destination / "data" / "feed.json"
        output["build"] = run_cli(root, ["build", "--output", str(destination)], expect_json=True)
        output["validation"] = output["build"].get("validation")
        if not output["validation"] or not output["validation"].get("valid"):
            raise RuntimeError("Refresh the verified project: build must return its validation result.")
        output["prepared_feed"] = str(feed)
        output["feed_sha256"] = output["build"]["feed_sha256"]
        output["publication_output"] = str(destination)
        output["next_steps"] = persistence_steps

    print(json.dumps(output, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=True), file=sys.stderr)
        raise SystemExit(1)

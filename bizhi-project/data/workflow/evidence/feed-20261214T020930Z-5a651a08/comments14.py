"""Review Dec 14 initial comments and prepare scratch-only supplements."""

from copy import deepcopy
from new14 import *
from bizhiproof.model import stable_hash, walk_comments
from bizhiproof.policies import selected_threads
from tools.prepare_comments import convert as prepare


CHOICES = {
    ("2", 0): ("2ee86fce1045ff44", False,
               "A question about a deleted criticism receives only a personal decision to be cautious on the platform."),
    ("2", 1): ("f4de027302025ae5", False,
               "The creator promises a future explanation without explaining knowledge organization, storage or retrieval here."),
    ("5", 0): ("60b14ac35e201b54", True,
               "The creator explains the storage choice through cost per terabyte, write endurance and enterprise SSD prices."),
    ("5", 3): ("fd5749e21512fd94", True,
               "A comparison of hard-drive prices prompts the creator's explanation in terms of demand for data storage."),
    ("5", 4): ("57cdd563c76da421", False,
               "The response is a wish for falling hardware prices without analysis or practical information."),
    ("5", 6): ("a1a01a8712ec6c2e", True,
               "The creator discusses how personal knowledge-base practices could become routine for graduate students."),
    ("5", 9): ("8ea8560c4d532a85", True,
               "The creator clarifies a concrete storage need using projected library growth and the volume of video material."),
    ("7", 0): ("c4328f3ad688968e", False,
               "The creator calls a response strange without explaining the objection; the default reply is a personal put-down."),
}


def run():
    targets = capture("targets")
    raw = capture("comments")
    check(set(targets) == {"2", "3", "4", "5", "6", "7", "8"},
          "Unexpected comment targets")
    check(set(raw) == set(targets) | {"0"}, "Missing or unexpected raw capture")
    check(raw["0"].get("attempt_status") == "blocked" and not raw["0"].get("threads"),
          "Preserve the separate paywall evidence")
    items = load(work / "bili14.json")["items"]
    by_url = {item["permalink"]: item for item in items}
    reviewed, used = [], set()
    for key, option in targets.items():
        record = deepcopy(raw[key])
        check(option["url"] == record.get("url") and
              canonical(record["url"])[0] == option["item_id"],
              "Comment permalink mismatch at " + key)
        check(record.get("item_id") in (None, option["item_id"]),
              "Comment identity mismatch at " + key)
        record["item_id"] = option["item_id"]
        uid = by_url[record["url"]]["uid"]
        check(uid in {"180947374", "2061331764"}, "Unexpected creator at " + key)
        check(not record.get("observed_author_id") or str(record["observed_author_id"]) == uid,
              "Creator UID mismatch at " + key)
        check(commenters[uid]["scope"] == "uploader_selected", "Unexpected policy")
        threads = record.get("threads") or []
        if record.get("error"):
            check(key == "8" and not threads and record.get("attempt_status") == "failed",
                  "Unexpected failed snapshot")
            record["capture_kind"] = "failure"
            record["error_code"] = "initial_adapter_argument_error"
            reviewed.append(record)
            continue
        diag, acq = record["diagnostics"], record["acquisition"]
        nodes = list(walk_comments(threads))
        check(record.get("capture_kind") == "snapshot" and diag["preview_phase"] == "initial",
              "Initial snapshot required at " + key)
        check(diag["loaded_comment_count"] == len(nodes) and diag["loaded_root_count"] == len(threads),
              "Observed comment count mismatch at " + key)
        check(all(reply.get("is_default_preview") is True
                  for thread in threads for reply in walk_comments(thread.get("replies", []))),
              "Missing default-preview evidence at " + key)
        fully_observed = (
            acq.get("root_scan_complete") is True
            and acq.get("replies_complete") is True
            and acq.get("total_count") == len(nodes)
            and not acq.get("omitted_media")
            and not diag.get("pending_expansions")
            and not diag.get("warnings")
            and diag["readiness"].get("incomplete_node_count") == 0
            and all(str(node["author"]["id"]).isdigit() for node in nodes)
        )
        check(fully_observed == (key == "4"), "Review complete-scope evidence at " + key)
        acq["creator_scan_complete"] = fully_observed
        acq["default_preview_complete"] = fully_observed
        acq["notes"] += (
            " All two comments, the root terminal marker and absence of reply expansions were observed."
            if fully_observed else
            " Only the initial rendered default replies are preserved; their completeness and a full creator scan were not established."
        )
        for index, thread in enumerate(threads):
            if not any(str(node["author"]["id"]) == uid for node in walk_comments([thread])):
                continue
            choice = (key, index)
            digest, include, reason = CHOICES[choice]
            check(stable_hash(thread).startswith(digest), "Changed initial thread at " + str(choice))
            used.add(choice)
            thread["selection"] = {"include": include, "reason": reason}
        reviewed.append(record)
    check(used == set(CHOICES), "Missing semantic decisions")
    state = read_state(root)
    check(all(record["item_id"] in state["items"] for record in reviewed),
          "Discovery ingestion is required before normalizing supplements")
    batches, report = prepare(reviewed, state, registry, sources,
                              collection_id=clock["run_id"] + "-comments")
    check(not any(item["decisions_pending"] for item in report["items"]),
          "Unreviewed uploader participation")
    summary = []
    for key, batch in batches:
        for item in batch["items"]:
            comments = item.get("comments")
            if not comments:
                summary.append({"id": item["id"], "attempt_only": True})
                continue
            selected = selected_threads(comments["threads"], comments["scope"])
            nodes = list(walk_comments(selected))
            roots = len(selected)
            previews = sum(node["is_default_preview"] for node in nodes)
            check(len(nodes) - roots == previews, "Unexpected expanded replies")
            summary.append({"id": item["id"], "coverage": comments["coverage"],
                            "roots": roots, "default_replies": previews})
    check(sum(item.get("roots", 0) for item in summary) == 4
          and sum(item.get("default_replies", 0) for item in summary) == 4,
          "Unexpected selected discussion count")
    if "--check" not in sys.argv:
        save_once(work / "comments14.json", reviewed)
        save_once(work / "comments14-report.json", report)
        for key, batch in batches:
            save_once(work / ("comments14-" + key + ".json"), batch)
    print(json.dumps({"run_id": clock["run_id"], "observations": len(reviewed),
                      "decisions": len(used), "summary": summary,
                      "paths": [str(work / ("comments14-" + key + ".json")) for key, _ in batches],
                      "state_written": False}, ensure_ascii=True))


if __name__ == "__main__":
    run()

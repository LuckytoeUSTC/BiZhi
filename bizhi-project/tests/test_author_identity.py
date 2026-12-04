"""Primary authors survive feed collaborators and explicit corrections retire grants."""

from copy import deepcopy
import json
import unittest

from bizhiproof.cli import DEFAULT_SOURCES
from bizhiproof.model import ingest_document, new_state, public_feed, validate_state
from bizhiproof.safety import ValidationError


T1 = "2026-12-02T09:00:00+00:00"
T2 = "2026-12-03T09:00:00+00:00"
T3 = "2026-12-03T10:00:00+00:00"
IDENTITY = "bilibili:video:BV1uM1QzZEPU"
URL = "https://www.bilibili.com/video/BV1uM1QzZEPU/"


def author(uid, name):
    return {"id": uid, "name": name, "url": "https://space.bilibili.com/" + uid}


PRIMARY = author("441167301", "Primary uploader")
COLLABORATOR = author("2061331764", "Feed collaborator")


def record(owner=PRIMARY):
    return {"platform": "bilibili", "kind": "video", "source_id": "BV1uM1QzZEPU",
            "url": URL, "author": deepcopy(owner), "title": "Observed collaboration video",
            "published_at": "2026-11-30T10:00:00+00:00"}


def correction(owner=PRIMARY, previous="2061331764"):
    return {"platform": "bilibili", "kind": "video", "source_id": "BV1uM1QzZEPU",
            "url": URL, "author": deepcopy(owner), "observed_at": T2,
            "author_correction": {"previous_author_id": previous, "source_url": URL,
                                  "observed_at": T2,
                                  "reason": "The unique primary UP role on the source video identifies this profile; the feed actor is a performer."}}


def put(state, patch, at=T1, purpose="discovery"):
    document = {"run": {"id": purpose + "-" + at, "source_id": "bilibili:following",
                         "purpose": purpose, "finished_at": at, "status": "partial"}, "items": [patch]}
    return ingest_document(state, document, now=at, sources=DEFAULT_SOURCES)


class AuthorIdentityTests(unittest.TestCase):
    def test_exact_collaborator_regression_fails_without_mutating_the_batch(self):
        state, _ = put(new_state(), record())
        before = deepcopy(state)
        valid_update = record()
        valid_update["title"] = "An earlier patch in the rejected batch"
        document = {"run": {"finished_at": T2}, "items": [valid_update, record(COLLABORATOR)]}
        with self.assertRaisesRegex(ValidationError, "Author UID conflict.*BV1uM1QzZEPU.*441167301.*2061331764"):
            ingest_document(state, document, now=T2, sources=DEFAULT_SOURCES)
        self.assertEqual(state, before)
        self.assertEqual(state["items"][IDENTITY]["author"], PRIMARY)
        self.assertEqual(state["items"][IDENTITY]["comments"]["scope"], "not_requested")

    def test_same_uid_profile_refresh_is_allowed_and_reported(self):
        state, _ = put(new_state(), record())
        patch = record()
        patch["author"].update({"name": "Updated source name", "url": PRIMARY["url"] + "/"})
        updated, counts = put(state, patch, T2)
        self.assertEqual(updated["items"][IDENTITY]["author"], patch["author"])
        self.assertEqual(counts["supplement"], 1)
        self.assertEqual(updated["items"][IDENTITY]["version"], 2)

    def test_unresolved_feed_name_cannot_relabel_an_identified_author(self):
        state, _ = put(new_state(), record())
        patch = record()
        patch["author"] = {"id": "", "name": "Unresolved feed actor", "url": ""}
        updated, _ = put(state, patch, T2)
        self.assertEqual(updated["items"][IDENTITY]["author"], PRIMARY)

    def test_initial_unknown_uid_can_be_resolved(self):
        raw = record()
        raw["author"] = {"id": "", "name": "Unresolved creator", "url": ""}
        state, _ = put(new_state(), raw)
        updated, counts = put(state, record(), T2)
        self.assertEqual(updated["items"][IDENTITY]["author"], PRIMARY)
        self.assertEqual(counts["supplement"], 1)

    def test_correction_retires_old_content_and_grants_before_reapplying_policy(self):
        raw = record(COLLABORATOR)
        raw.update({"reuse": {"basis": "permission", "source": "Old owner grant"},
                    "body": {"text": "Old owner protected body"},
                    "images": [{"url": "https://i0.hdslb.com/old-owner.png"}],
                    "references": [{"url": "https://example.org/old-reference", "label": "Old reference"}],
                    "comments": {"coverage": "partial", "threads": [
                        {"id": "1", "author": {"id": COLLABORATOR["id"], "name": COLLABORATOR["name"], "is_up": True},
                         "text": "Old owner discussion", "replies": []}]},
                    "attempts": {"body": {"status": "ready"}, "comments": {"status": "partial"}}})
        state, _ = put(new_state(), raw)
        before = deepcopy(state)
        updated, counts = put(state, correction(), T2, "supplement")
        item = updated["items"][IDENTITY]
        self.assertEqual(counts["edited"], 1)
        self.assertEqual(item["version"], 2)
        self.assertEqual(item["author"], PRIMARY)
        self.assertEqual(item["body"]["text"], "")
        self.assertEqual(item["images"], [])
        self.assertEqual(item["references"], [])
        self.assertEqual(item["comments"]["threads"], [])
        self.assertEqual(item["comments"]["scope"], "not_requested")
        self.assertNotIn("reuse", item["comments"])
        self.assertEqual(item["reuse"], {"basis": "metadata_only", "source": ""})
        self.assertNotIn("body", item["attempts"])
        self.assertNotIn("comments", item["attempts"])
        self.assertEqual(item["status"]["body"], "missing")
        self.assertEqual(item["status"]["video"], "ready")
        self.assertEqual(item["first_seen_at"], before["items"][IDENTITY]["first_seen_at"])
        self.assertEqual(item["author_corrections"][0]["retired"]["body"]["text"], "Old owner protected body")
        self.assertEqual(state, before)
        public = json.dumps(public_feed(updated, DEFAULT_SOURCES))
        self.assertNotIn("author_corrections", public)
        self.assertNotIn("Old owner protected body", public)
        self.assertNotIn("Old owner grant", public)
        validate_state(updated)

    def test_correction_replay_does_not_clear_later_authorized_content(self):
        state, _ = put(new_state(), record(COLLABORATOR))
        patch = correction()
        state, _ = put(state, patch, T2, "supplement")
        fresh = record()
        fresh.update({"body": {"text": "New owner reobserved original"},
                      "reuse": {"basis": "permission", "source": "Independent new owner grant"}})
        state, _ = put(state, fresh, T3, "supplement")
        version = state["items"][IDENTITY]["version"]
        replay, counts = put(state, patch, T2, "supplement")
        item = replay["items"][IDENTITY]
        self.assertEqual(counts["unchanged"], 1)
        self.assertEqual(item["body"]["text"], "New owner reobserved original")
        self.assertEqual(item["reuse"]["source"], "Independent new owner grant")
        self.assertEqual(item["version"], version)
        self.assertEqual(len(item["author_corrections"]), 1)

    def test_correction_requires_current_primary_source_evidence_and_no_content(self):
        state, _ = put(new_state(), record(COLLABORATOR))
        cases = []
        for field, value in (("previous_author_id", "wrong"), ("source_url", "https://t.bilibili.com/?tab=all"),
                             ("observed_at", T1), ("reason", "")):
            patch = correction()
            patch["author_correction"][field] = value
            cases.append((field, patch, "supplement"))
        patch = correction()
        patch["author"]["url"] = COLLABORATOR["url"]
        cases.append(("profile_mismatch", patch, "supplement"))
        patch = correction()
        patch["body"] = {"text": "Content cannot bypass the new owner's authorization check"}
        cases.append(("content", patch, "supplement"))
        patch = correction()
        patch["reuse"] = {"basis": "permission", "source": "Old owner grant"}
        cases.append(("grant", patch, "supplement"))
        cases.append(("discovery", correction(), "discovery"))
        for name, patch, purpose in cases:
            with self.subTest(name=name), self.assertRaises(ValidationError):
                put(state, patch, T2, purpose)
        newer, _ = put(state, record(COLLABORATOR), T3)
        with self.assertRaisesRegex(ValidationError, "stale"):
            put(newer, correction(), T2, "supplement")

    def test_owner_change_retires_ai_review_permissions_too(self):
        raw = {"platform": "zhihu", "kind": "answer", "source_id": "22",
               "url": "https://www.zhihu.com/question/11/answer/22",
               "author": {"id": "GalAster", "name": "First owner", "url": "https://www.zhihu.com/people/GalAster"},
               "title": "Question", "published_at": T1}
        state, _ = put(new_state(), raw)
        self.assertIn("ai_review", state["items"]["zhihu:answer:22"])
        patch = {key: deepcopy(raw[key]) for key in ("platform", "kind", "source_id", "url")}
        patch.update({"author": {"id": "he-luo-wu", "name": "Corrected owner", "url": "https://www.zhihu.com/people/he-luo-wu"},
                      "observed_at": T2, "author_correction": {"previous_author_id": "GalAster", "source_url": raw["url"],
                                                                "observed_at": T2, "reason": "Direct answer-page author profile observed."}})
        updated, _ = put(state, patch, T2, "supplement")
        self.assertNotIn("ai_review", updated["items"]["zhihu:answer:22"])
        validate_state(updated)


if __name__ == "__main__":
    unittest.main()

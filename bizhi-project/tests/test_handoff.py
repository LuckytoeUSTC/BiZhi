"""Interrupted manual work resumes without new collections or implicit authority."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bizhiproof import handoff
from bizhiproof.deployment import READER_ROUTE, READER_URL, ROUTE_AUTHORIZATION_ID, ROUTE_AUTHORIZATION_REF
from bizhiproof.cli import build_site, initialize, mark_published, read_sources, read_state
from bizhiproof.model import ingest_document, public_feed
from bizhiproof.safety import ValidationError
from bizhiproof.storage import StateLock, atomic_json, load_json


REMOTE = {"repository_full_name": "LuckytoeUSTC/BiZhi", "repository_id": 1482265102,
          "private": False, "branch": "main", "head": "a" * 40, "tree_sha": "b" * 40}


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        initialize(self.root)
        atomic_json(self.root / "config/deployment.json", dict(READER_ROUTE, reader_url=READER_URL))

    def start(self, **options):
        return handoff.start(self.root, REMOTE, run_id="feed-20261204", **options)

    def begin(self, view, remote=REMOTE):
        return handoff.begin(self.root, remote, action_id=view["next_action"]["id"],
                             expected_checkpoint=view["checkpoint_sha256"])

    def record(self, view, evidence, remote=REMOTE, **options):
        return handoff.record_result(self.root, remote, action_id=view["next_action"]["id"],
                                     expected_checkpoint=view["checkpoint_sha256"], evidence=evidence, **options)

    def _standing_fixture(self, root):
        reader = dict(READER_ROUTE)
        url = READER_URL
        evidence = {"id": handoff.RECURRING_ID, "original_instruction": "Fixture", "status": "active",
                    "expires_at": None}
        registry = {"repository": {"full_name": REMOTE["repository_full_name"], "id": REMOTE["repository_id"],
                                   "required_visibility": "public",
                                   "authority_evidence_ref": ROUTE_AUTHORIZATION_ID},
                    "evidence": [evidence, {"id": ROUTE_AUTHORIZATION_ID, "status": "active",
                                            "original_instruction": "The repository is public; transfer all upload and publication permission to it."}],
                    "platform_review_override": False,
                    "project_authorization_inheritance": {"recurring_publication_evidence_ref": handoff.RECURRING_ID},
                    "standing_scope": {"persist_project_incrementally": True, "publish_validated_reader_projection": True},
                    "public_reader": dict(reader, url=url, authority_evidence_ref=ROUTE_AUTHORIZATION_ID)}
        atomic_json(root / "config/authorization.json", registry)
        atomic_json(root / "config/deployment.json", dict(reader, reader_url=url))
        return registry

    def test_recurring_evidence_for_new_runs_is_scoped_and_idempotent(self):
        for mode in ("feed", "seek", "launch"):
            with self.subTest(mode=mode):
                root = self.root / mode
                initialize(root)
                self._standing_fixture(root)
                args = dict(run_id="standing-" + mode, mode=mode, delivery=True,
                            evidence_refs=["owner:prior", "owner:prior"])
                view = handoff.start(root, REMOTE, **args)
                self.assertEqual(view["recurring_evidence_ref"], handoff.RECURRING_REF)
                self.assertFalse(view["permission_granted_by_checkpoint"])
                self.assertEqual(view["stages"]["delivery"]["total"], 1)
                before = (root / handoff.CURRENT).read_bytes()
                self.assertEqual(json.loads(before)["authorization_evidence"],
                                 sorted(["owner:prior", handoff.RECURRING_REF, ROUTE_AUTHORIZATION_REF]))
                self.assertEqual(view["reader_route_evidence_ref"], ROUTE_AUTHORIZATION_REF)
                self.assertEqual(view["repository_authority_evidence_ref"], ROUTE_AUTHORIZATION_REF)
                self.assertFalse(handoff.start(root, REMOTE, **args)["created"])
                self.assertEqual(before, (root / handoff.CURRENT).read_bytes())

    def test_recurring_reference_preserves_source_only_and_all_explicit_refs(self):
        self._standing_fixture(self.root)
        refs = ["owner:" + str(i) for i in range(20)]
        view = self.start(mode="launch", evidence_refs=refs)
        self.assertEqual(view["recurring_evidence_ref"], handoff.RECURRING_REF)
        self.assertEqual(view["stages"]["delivery"]["total"], 0)
        self.assertEqual(view["repository_authority_evidence_ref"], ROUTE_AUTHORIZATION_REF)
        self.assertEqual(load_json(self.root / handoff.CURRENT)["authorization_evidence"], sorted(refs))

    def test_source_only_run_attaches_public_transfer_without_delivery(self):
        self._standing_fixture(self.root)
        view = self.start(mode="launch")
        saved = load_json(self.root / handoff.CURRENT)
        self.assertIs(saved["base"]["private"], False)
        self.assertEqual(saved["base"]["branch"], "main")
        self.assertEqual(saved["authorization_evidence"],
                         sorted([handoff.RECURRING_REF, ROUTE_AUTHORIZATION_REF]))
        self.assertEqual(view["repository_authority_evidence_ref"], ROUTE_AUTHORIZATION_REF)
        self.assertIsNone(view["reader_route_evidence_ref"])

    def test_missing_revoked_or_misdirected_evidence_never_auto_attaches(self):
        self.assertFalse(handoff._recurring_evidence(self.root, REMOTE, True))
        config = self._standing_fixture(self.root)
        self.assertFalse(handoff._recurring_evidence(self.root, dict(REMOTE, branch="other"), True))
        for update in ({"status": "revoked"}, {"expires_at": "2026-12-12"}, {"original_instruction": ""}):
            modified = deepcopy(config)
            modified["evidence"][0].update(update)
            atomic_json(self.root / "config/authorization.json", modified)
            self.assertFalse(handoff._recurring_evidence(self.root, REMOTE, False))
        self._standing_fixture(self.root)
        route = self.root / "config/deployment.json"
        atomic_json(route, dict(load_json(route), path_prefix="other/"))
        self.assertFalse(handoff._recurring_evidence(self.root, REMOTE, True))
        with self.assertRaisesRegex(ValidationError, "independent BiZhi"):
            self.start(delivery=True)
        self.assertFalse((self.root / handoff.CURRENT).exists())

    def test_public_transfer_evidence_is_required_for_source_and_reader(self):
        config = self._standing_fixture(self.root)
        for change in ("missing", "revoked", "wrong-reference", "wrong-source-reference"):
            modified = deepcopy(config)
            if change == "missing":
                modified["evidence"] = modified["evidence"][:1]
            elif change == "revoked":
                modified["evidence"][1]["status"] = "revoked"
            elif change == "wrong-source-reference":
                modified["repository"]["authority_evidence_ref"] = "unrelated"
            else:
                modified["public_reader"]["authority_evidence_ref"] = "unrelated"
            atomic_json(self.root / "config/authorization.json", modified)
            self.assertFalse(handoff._recurring_evidence(self.root, REMOTE, True))
            self.assertEqual(handoff._recurring_evidence(self.root, REMOTE, False), change == "wrong-reference")

    def test_ingest_interruption_resumes_existing_run_without_duplicate_or_restart(self):
        first = self.start()
        self.assertFalse(first["permission_granted_by_checkpoint"])
        begun = self.begin(first)
        action = begun["next_action"]
        batch = {"schema_version": 1, "run": {"id": action["ingest_run_id"],
                 "source_id": action["target_id"], "purpose": "discovery", "collection_id": action["collection_id"],
                 "status": "partial", "started_at": "2026-12-04T21:30:00+00:00",
                 "finished_at": "2026-12-04T21:30:00+00:00"}, "items": []}
        state, _ = ingest_document(read_state(self.root), batch, sources=read_sources(self.root))
        atomic_json(self.root / "data/state.json", state)
        state_bytes = (self.root / "data/state.json").read_bytes()
        resumed = handoff.show(self.root, REMOTE)
        self.assertFalse(resumed["resumable"])
        self.assertEqual(resumed["next_action"]["action"], "record_existing_ingest")
        done = self.record(begun, {"run_id": action["ingest_run_id"]}, status="partial")
        repeated = self.record(begun, {"run_id": action["ingest_run_id"]}, status="partial")
        self.assertFalse(repeated["recorded"])
        self.assertEqual(done["checkpoint_sha256"], repeated["checkpoint_sha256"])
        self.assertNotEqual(done["next_action"]["id"], action["id"])
        self.assertEqual(len(read_state(self.root)["runs"]), 1)
        self.assertEqual((self.root / "data/state.json").read_bytes(), state_bytes)
        with self.assertRaisesRegex(ValidationError, "unfinished"):
            handoff.start(self.root, REMOTE, run_id="another")

    def test_stale_remote_head_config_and_plan_digest_cannot_silently_resume(self):
        view = self.start()
        changed = {**REMOTE, "head": "c" * 40}
        self.assertFalse(handoff.show(self.root, changed)["resumable"])
        with self.assertRaisesRegex(ValidationError, "Remote head changed"):
            self.begin(view, changed)
        config = self.root / "config/sources.json"
        config.write_text(config.read_text() + " ", encoding="ascii")
        self.assertFalse(handoff.show(self.root, REMOTE)["resumable"])
        plan = self.root / view["plan_ref"]["path"]
        plan.write_text(plan.read_text() + " ", encoding="ascii")
        with self.assertRaisesRegex(ValidationError, "plan digest changed"):
            handoff.show(self.root, REMOTE)

    def test_identity_path_escape_and_symlinks_are_rejected(self):
        for changed in ({**REMOTE, "private": True}, {**REMOTE, "repository_id": 1},
                        {**REMOTE, "repository_full_name": "LuckytoeUSTC/luckytoeustc.github.io"},
                        {**REMOTE, "branch": "gh-pages"}):
            with self.assertRaisesRegex(ValidationError, "repository identity"):
                handoff.start(self.root, changed, run_id="safe")
        for name in ("../escape", "/tmp/escape", "a/../../b", "a\\b"):
            with self.assertRaises(ValidationError):
                handoff.safe_path(self.root, name)
        outside = self.root.parent / (self.root.name + "-outside")
        (self.root / "data/workflow").symlink_to(outside)
        with self.assertRaisesRegex(ValidationError, "Symlinks"):
            self.start()

    def test_interruption_between_frozen_plan_and_current_write_reuses_plan(self):
        real_atomic = atomic_json
        def interrupted(path, value):
            if Path(path).name == "current.json":
                raise OSError("simulated interruption")
            real_atomic(path, value)
        with patch.object(handoff, "atomic_json", interrupted), self.assertRaises(OSError):
            self.start()
        plan = self.root / "data/workflow/runs/feed-20261204.plan.json"
        original = plan.read_bytes()
        restored = self.start()
        self.assertTrue(restored["created"])
        self.assertEqual(plan.read_bytes(), original)
        self.assertFalse(self.start()["created"])
        with self.assertRaisesRegex(ValidationError, "cannot change mode or targets"):
            self.start(days=7)

    def _build(self, delivery=False):
        view = self.begin(self.start(mode="launch", delivery=delivery))
        result = build_site(self.root)
        artifact = {"path": "dist/data/feed.json", "sha256": result["feed_sha256"]}
        return self.record(view, {"artifact": artifact})

    def test_build_source_persistence_and_delivery_have_separate_evidence(self):
        built = self._build(delivery=True)
        self.assertEqual(built["next_action"]["stage"], "private_persistence")
        begun = self.begin(built)
        new_remote = {**REMOTE, "head": "c" * 40, "tree_sha": "d" * 40}
        evidence = {"commit": new_remote["head"], "tree_sha": new_remote["tree_sha"], "inventory_sha256": "e" * 64}
        with self.assertRaisesRegex(ValidationError, "previous-head lease"):
            self.record(begun, evidence, new_remote)
        persisted = self.record(begun, evidence, new_remote, previous_head=REMOTE["head"])
        self.assertEqual(persisted["next_action"]["stage"], "delivery")
        self.assertEqual(len(read_state(self.root)["publications"]), 0)
        delivering = self.begin(persisted, new_remote)
        with self.assertRaisesRegex(ValidationError, "verified-deployment receipt"):
            self.record(delivering, {"receipt_id": "invented", "url": READER_URL,
                                    "verification_ref": "observed-deployment"}, new_remote)
        with self.assertRaisesRegex(ValidationError, "retired routes"):
            self.record(delivering, {"receipt_id": "historical-personal-site",
                                     "url": "https://luckytoeustc.github.io/bizhi/",
                                     "verification_ref": "historical-deployment"}, new_remote)
        receipt = mark_published(self.root, self.root / "dist/data/feed.json", READER_URL)
        complete = self.record(delivering, {"receipt_id": receipt["id"], "url": READER_URL,
                                           "verification_ref": "observed-deployment"}, new_remote)
        self.assertEqual(complete["status"], "complete")
        self.assertEqual(complete["stages"]["delivery"]["outcomes"]["complete"], 1)
        self.assertFalse(complete["remote_verified_by_helper"])

    def test_changed_build_and_checkpoint_races_block_persistence(self):
        built = self._build()
        with self.assertRaisesRegex(ValidationError, "checkpoint changed"):
            handoff.begin(self.root, REMOTE, action_id="persist", expected_checkpoint="0" * 64)
        feed = self.root / "dist/data/feed.json"
        feed.write_text(feed.read_text() + " ", encoding="ascii")
        with self.assertRaisesRegex(ValidationError, "artifact digest changed"):
            self.begin(built)

    def test_blocked_source_moves_on_but_blocked_persistence_waits_for_evidence(self):
        first = self.begin(self.start())
        blocked = self.record(first, {"note": "Source unavailable; stop here"}, status="blocked")
        self.assertEqual(blocked["stages"]["acquisition"]["outcomes"]["blocked"], 1)
        self.assertNotEqual(blocked["next_action"]["id"], first["next_action"]["id"])
        self.assertFalse(blocked["comment_backlog_required"])

    def _failed_seek_fixture(self, run_status="failed", mutate=None):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        initialize(root)
        author = {"id": "2061331764", "name": "Fixture", "url": "https://space.bilibili.com/2061331764"}
        records = [{"platform": "bilibili", "kind": "text_post", "source_id": value,
                    "url": "https://t.bilibili.com/" + value, "title": "Complete original",
                    "published_at": "2026-12-04T21:00:00+00:00", "author": author,
                    "body": {"text": "An authorized original."},
                    "reuse": {"basis": "permission", "source": "Fixture grant"},
                    "status": {"body": "ready", "images": "not_applicable"}}
                   for value in ("100", "101")]
        sources = read_sources(root)
        state, _ = ingest_document(read_state(root), {
            "run": {"id": "baseline", "source_id": "bilibili:following", "status": "partial",
                    "finished_at": "2026-12-04T21:00:00+00:00"}, "items": records}, sources=sources)
        atomic_json(root / "data/state.json", state)
        before = public_feed(state, sources)
        selected = handoff.start(root, REMOTE, run_id="failure-seek", mode="seek", item_ids=["bilibili:dynamic:100"])
        begun = handoff.begin(root, REMOTE, action_id=selected["next_action"]["id"], expected_checkpoint=selected["checkpoint_sha256"])
        action = begun["next_action"]
        item = state["items"][action["target_id"]]
        raw = {key: deepcopy(item[key]) for key in ("id", "platform", "kind", "source_id", "url", "author")}
        raw.update({"observed_at": "2026-12-06T07:00:00+00:00",
                    "attempts": {"comments": {"at": "2026-12-06T07:00:00+00:00", "status": run_status,
                                              "error": "The bounded initial comment wait ended."}}})
        document = {"schema_version": 1, "run": {
            "id": action["ingest_run_id"], "source_id": "bilibili:following", "status": run_status,
            "purpose": "supplement", "collection_id": action["collection_id"],
            "started_at": raw["observed_at"], "finished_at": raw["observed_at"],
            "coverage": {"window_start": None, "window_end": None, "reached_boundary": False}}, "items": [raw]}
        if mutate:
            mutate(document, state)
        path = root / "data/workflow/evidence/failed-intake.json"
        atomic_json(path, document)
        updated, _ = ingest_document(state, document, sources=sources)
        atomic_json(root / "data/state.json", updated)
        evidence = {"run_id": action["ingest_run_id"], "ingest_ref": {
            "path": "data/workflow/evidence/failed-intake.json", "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}}
        return root, begun, evidence, before

    def test_failed_attempt_ingests_advance_without_successful_freshness_or_retry(self):
        for canonical_status, outcome in (("failed", "skipped"), ("blocked", "blocked")):
            with self.subTest(canonical_status=canonical_status):
                root, begun, evidence, before = self._failed_seek_fixture(canonical_status)
                original_bytes = (root / "data/state.json").read_bytes()
                resumed = handoff.show(root, REMOTE)
                self.assertEqual(resumed["next_action"]["action"], "record_existing_ingest")
                self.assertEqual(resumed["next_action"]["existing_run_status"], canonical_status)
                self.assertEqual(resumed["next_action"]["record_status"], outcome)
                self.assertTrue(resumed["next_action"]["ingest_ref_required"])
                for wrong_outcome in ("complete", "partial", "blocked" if outcome == "skipped" else "skipped"):
                    with self.assertRaisesRegex(ValidationError, "canonical ingest run"):
                        handoff.record_result(root, REMOTE, action_id=begun["next_action"]["id"],
                                              expected_checkpoint=begun["checkpoint_sha256"], evidence=evidence, status=wrong_outcome)
                done = handoff.record_result(root, REMOTE, action_id=begun["next_action"]["id"],
                                             expected_checkpoint=begun["checkpoint_sha256"], evidence=evidence, status=outcome)
                self.assertTrue(done["resumable"])
                self.assertEqual(done["next_action"]["stage"], "build")
                self.assertEqual(done["stages"]["acquisition"]["outcomes"][outcome], 1)
                self.assertEqual(done["stages"]["acquisition"]["outcomes"]["complete"], 0)
                self.assertFalse(done["comment_backlog_required"])
                self.assertEqual((root / "data/state.json").read_bytes(), original_bytes)
                after = public_feed(read_state(root), read_sources(root))
                self.assertEqual(after["runs"], before["runs"])
                self.assertEqual(after["tide"], before["tide"])
                repeated = handoff.record_result(root, REMOTE, action_id=begun["next_action"]["id"],
                                                 expected_checkpoint=begun["checkpoint_sha256"], evidence=evidence, status=outcome)
                self.assertFalse(repeated["recorded"])
                self.assertEqual(repeated["checkpoint_sha256"], done["checkpoint_sha256"])

    def test_failed_ingest_receipts_reject_wrong_target_run_and_unbound_or_successful_content(self):
        for scenario in ("wrong_target", "wrong_source", "wrong_collection", "wrong_purpose", "wrong_run", "missing_input", "input_hash", "input_digest", "successful_attempt", "content_update"):
            def mutate(document, state):
                if scenario == "wrong_target":
                    other = state["items"]["bilibili:dynamic:101"]
                    document["items"][0].update({key: deepcopy(other[key]) for key in ("id", "platform", "kind", "source_id", "url", "author")})
                elif scenario == "wrong_source":
                    document["run"]["source_id"] = "other-source"
                elif scenario == "wrong_collection":
                    document["run"]["collection_id"] = "other-collection"
                elif scenario == "wrong_purpose":
                    document["run"]["purpose"] = "discovery"
                elif scenario == "successful_attempt":
                    document["items"][0]["attempts"]["comments"]["status"] = "ready"
                elif scenario == "content_update":
                    document["items"][0]["status"] = {"comments": "missing"}
            with self.subTest(scenario=scenario):
                root, begun, evidence, _ = self._failed_seek_fixture(mutate=mutate)
                if scenario == "wrong_run":
                    evidence["run_id"] = "different-run"
                elif scenario == "missing_input":
                    evidence.pop("ingest_ref")
                elif scenario == "input_hash":
                    evidence["ingest_ref"]["sha256"] = "0" * 64
                elif scenario == "input_digest":
                    path = root / evidence["ingest_ref"]["path"]
                    document = load_json(path)
                    document["run"]["coverage"]["notes"] = "Changed after ingestion."
                    atomic_json(path, document)
                    evidence["ingest_ref"]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
                before = (root / handoff.CURRENT).read_bytes()
                with self.assertRaises(ValidationError):
                    handoff.record_result(root, REMOTE, action_id=begun["next_action"]["id"],
                                          expected_checkpoint=begun["checkpoint_sha256"], evidence=evidence, status="skipped")
                self.assertEqual((root / handoff.CURRENT).read_bytes(), before)

    def test_progress_contains_references_not_canonical_content(self):
        view = self.start(evidence_refs=["user-message:current-explicit-request"])
        current = load_json(self.root / handoff.CURRENT)
        self.assertNotIn("items", current)
        self.assertNotIn("runs", current)
        self.assertLess(len(json.dumps(view)), 3500)
        self.assertIn("cannot grant permission", current["authority_note"])

    def test_implicit_seek_does_not_queue_a_comment_only_backlog(self):
        item = {"platform": "bilibili", "kind": "text_post", "source_id": "100",
                "url": "https://t.bilibili.com/100", "title": "Complete original",
                "published_at": "2026-12-04T21:00:00+00:00",
                "author": {"id": "2061331764", "name": "Fixture", "url": "https://space.bilibili.com/2061331764"},
                "body": {"text": "An authorized original."},
                "reuse": {"basis": "permission", "source": "Fixture grant"},
                "status": {"body": "ready", "images": "not_applicable"}}
        document = {"schema_version": 1, "run": {"id": "baseline", "source_id": "bilibili:following", "status": "partial"},
                    "items": [item]}
        state, _ = ingest_document(read_state(self.root), document, sources=read_sources(self.root))
        atomic_json(self.root / "data/state.json", state)
        view = self.start(mode="seek")
        self.assertEqual(view["stages"]["acquisition"]["total"], 0)
        self.assertEqual(view["next_action"]["stage"], "build")
        with tempfile.TemporaryDirectory() as temporary:
            other = Path(temporary)
            initialize(other)
            atomic_json(other / "data/state.json", state)
            selected = handoff.start(other, REMOTE, run_id="explicit-comments", mode="seek", item_ids=["bilibili:dynamic:100"])
            self.assertEqual(selected["stages"]["acquisition"]["total"], 1)

    def test_build_respects_shared_state_and_manifest_lock(self):
        with StateLock(self.root), self.assertRaisesRegex(ValidationError, "Another mutation"):
            build_site(self.root)

    def test_blocked_persistence_needs_external_resolution_and_never_grants_authority(self):
        self._standing_fixture(self.root)
        view = self.begin(self._build())
        blocked = self.record(view, {"note": "Automatic approval review requires current scope confirmation"}, status="blocked")
        self.assertEqual(blocked["recurring_evidence_ref"], handoff.RECURRING_REF)
        self.assertEqual(blocked["status"], "blocked")
        self.assertFalse(blocked["resumable"])
        with self.assertRaisesRegex(ValidationError, "blocked"):
            self.begin(blocked)
        resolved = handoff.reconcile(self.root, REMOTE, expected_checkpoint=blocked["checkpoint_sha256"],
                                     previous_head=REMOTE["head"], evidence_ref="user-message:explicit-current-approval", unblock=True)
        self.assertTrue(resolved["resumable"])
        self.assertFalse(resolved["permission_granted_by_checkpoint"])
        self.assertEqual(resolved["stages"]["private_persistence"]["recorded"], 0)

    def test_changed_optional_deployment_or_authorization_evidence_blocks_resume(self):
        for name, before, after in (
                ("deployment", {"site_id": "original-site"}, {"site_id": "different-site"}),
                ("authorization", {"scope": "private-project"}, {"scope": "changed-scope"}),
                ("retention", {"grace_days": 30}, {"grace_days": 60})):
            with self.subTest(config=name):
                root = self.root / name
                initialize(root)
                path = root / "config" / (name + ".json")
                atomic_json(path, before)
                view = handoff.start(root, REMOTE, run_id="guard-" + name, mode="launch")
                self.assertTrue(view["resumable"])
                self.assertFalse(view["permission_granted_by_checkpoint"])
                atomic_json(path, after)
                resumed = handoff.show(root, REMOTE)
                self.assertFalse(resumed["resumable"])
                with self.assertRaisesRegex(ValidationError, "digest changed"):
                    handoff.begin(root, REMOTE, action_id=view["next_action"]["id"],
                                  expected_checkpoint=view["checkpoint_sha256"])

    def _finish_launch(self, maintenance=None):
        begun = self.begin(self._build())
        remote = {**REMOTE, "head": "c" * 40, "tree_sha": "d" * 40}
        evidence = {"commit": remote["head"], "tree_sha": remote["tree_sha"], "inventory_sha256": "e" * 64}
        if maintenance is None:
            result = self.record(begun, evidence, remote, previous_head=REMOTE["head"])
        else:
            with patch("bizhiproof.maintenance.run_maintenance_locked", side_effect=maintenance):
                result = self.record(begun, evidence, remote, previous_head=REMOTE["head"])
        return begun, result, remote, evidence

    def test_completion_saved_before_locked_cleanup_and_duplicate_does_not_repeat(self):
        observed = []
        def cleanup(root):
            saved = load_json(root / handoff.CURRENT)
            observed.append(saved["status"])
            self.assertEqual(saved["maintenance"]["status"], "pending")
            with self.assertRaisesRegex(ValidationError, "Another mutation"):
                with StateLock(root):
                    pass
            return {"status": "complete", "changed": True, "private_persistence_required": True}
        begun, complete, remote, evidence = self._finish_launch(cleanup)
        self.assertEqual(observed, ["complete"])
        self.assertEqual(complete["status"], "complete")
        self.assertTrue(complete["private_persistence_required"])
        with patch("bizhiproof.maintenance.run_maintenance_locked") as cleanup_again:
            repeated = self.record(begun, evidence, remote, previous_head=REMOTE["head"])
        cleanup_again.assert_not_called()
        self.assertFalse(repeated["recorded"])
        self.assertEqual(repeated["checkpoint_sha256"], complete["checkpoint_sha256"])

    def test_cleanup_failure_retains_success_and_requires_separate_followup(self):
        begun, complete, remote, evidence = self._finish_launch(OSError("simulated archive disk failure"))
        self.assertEqual(complete["status"], "complete")
        self.assertTrue(complete["resumable"])
        self.assertEqual(complete["maintenance"]["status"], "failed")
        self.assertIn("do not restart", complete["maintenance"]["resume_recommendation"])
        with patch("bizhiproof.maintenance.run_maintenance_locked") as cleanup:
            self.record(begun, evidence, remote, previous_head=REMOTE["head"])
        cleanup.assert_not_called()

    def test_pending_cleanup_after_interruption_replays_once_without_workflow_restart(self):
        with self.assertRaises(KeyboardInterrupt):
            self._finish_launch(KeyboardInterrupt())
        saved = load_json(self.root / handoff.CURRENT)
        self.assertEqual(saved["status"], "complete")
        self.assertEqual(saved["maintenance"]["status"], "pending")
        remote = saved["base"]
        evidence = saved["receipts"]["persist"]["result"]["evidence"]
        with patch("bizhiproof.maintenance.run_maintenance_locked", return_value={"status": "complete", "changed": False}) as cleanup:
            result = handoff.record_result(self.root, remote, action_id="persist", expected_checkpoint="f" * 64,
                                           evidence=evidence, previous_head=REMOTE["head"])
        cleanup.assert_called_once()
        self.assertEqual(result["status"], "complete")
        self.assertFalse(result["recorded"])
        self.assertEqual(result["stages"]["private_persistence"]["recorded"], 1)

    def test_completed_config_drift_stays_historical_and_new_run_preserves_exact_checkpoint(self):
        _, complete, remote, _ = self._finish_launch()
        original = (self.root / handoff.CURRENT).read_bytes()
        original_record = load_json(self.root / handoff.CURRENT)
        atomic_json(self.root / "config/retention.json", {"grace_days": 60})
        current_remote = {**remote, "head": "f" * 40, "tree_sha": "1" * 40}
        historical = handoff.show(self.root, current_remote)
        self.assertEqual(historical["status"], "complete")
        self.assertTrue(historical["resumable"])
        self.assertTrue(historical["superseded_inputs"])
        self.assertEqual((self.root / handoff.CURRENT).read_bytes(), original)
        fresh = handoff.start(self.root, current_remote, run_id="new-launch", mode="launch")
        archived = self.root / "data/workflow/runs/feed-20261204.complete.json"
        self.assertEqual(archived.read_bytes(), original)
        self.assertEqual(load_json(archived)["fingerprint"], original_record["fingerprint"])
        self.assertTrue(fresh["created"])

    def test_archived_historical_run_id_cannot_be_reused_when_plan_is_missing(self):
        self._finish_launch()
        current = load_json(self.root / handoff.CURRENT)
        atomic_json(self.root / "data/workflow/runs/old-run.complete.json", {"run_id": "old-run"})
        with self.assertRaisesRegex(ValidationError, "Historical completed run IDs"):
            handoff.start(self.root, current["base"], run_id="old-run", mode="launch")
        self.assertEqual(load_json(self.root / handoff.CURRENT), current)

    def test_pending_cleanup_does_not_silently_adopt_changed_retention(self):
        with self.assertRaises(KeyboardInterrupt):
            self._finish_launch(KeyboardInterrupt())
        saved = load_json(self.root / handoff.CURRENT)
        original = (self.root / handoff.CURRENT).read_bytes()
        atomic_json(self.root / "config/retention.json", {"grace_days": 60})
        with patch("bizhiproof.maintenance.run_maintenance_locked") as cleanup:
            result = handoff.record_result(self.root, saved["base"], action_id="persist", expected_checkpoint="f" * 64,
                                           evidence=saved["receipts"]["persist"]["result"]["evidence"])
        cleanup.assert_not_called()
        self.assertEqual(result["status"], "complete")
        self.assertIn("digest changed", result["maintenance_resume_blocked"])
        self.assertEqual((self.root / handoff.CURRENT).read_bytes(), original)


if __name__ == "__main__":
    unittest.main()

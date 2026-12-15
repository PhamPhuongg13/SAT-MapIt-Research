"""Isolated fixtures for fail-closed Stage 6 release assembly."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from assemble_stage6_release import seal
from supervisor import GATES, STAGE6_RESERVE, STAGE6_SCOPE, atomic_json, load_release, sha256
import supervisor


NOW = datetime(2026, 12, 14, 22, tzinfo=timezone.utc)


class Stage6ReleaseTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.plan = root / "plan.json"
        self.output = root / "release.json"
        self.certificates = root / "reviews"
        self.certificates.mkdir()
        self.evidence = root / "fixture.log"
        self.evidence.write_text("synthetic unit test only\n")
        self.values = {
            "window_started_at": NOW.isoformat(),
            "hard_deadline": "2026-12-15T01:00:00Z",
            "cpu_id": 0,
            "runner_revision": "f" * 40,
            "runner_sha256": sha256(Path(supervisor.__file__)),
            "candidate_author": "fixture author",
            "trials": [{"trial_id": "fixture-case"}],
        }
        atomic_json(self.plan, self.values)
        for gate in GATES:
            atomic_json(self.certificate(gate), {
                "schema_version": 1, "scope": STAGE6_SCOPE, "gate": gate, "plan_sha256": sha256(self.plan),
                "decision": "APPROVED", "reviewer": "fixture reviewer", "score": 94,
                "high": 0, "critical": 0,
                "artifacts": [{"path": self.evidence.name, "sha256": sha256(self.evidence)}],
            })

    def certificate(self, gate):
        return self.certificates / f"{gate}.json"

    def assemble(self, now=NOW):
        return seal(self.plan, self.certificates, self.output, now=now)

    def update_certificate(self, gate, **updates):
        path = self.certificate(gate)
        record = json.loads(path.read_text())
        record.update(updates)
        atomic_json(path, record)

    def test_exact_release_seals_only_after_the_supervisor_accepts(self):
        def validate(path, digest):
            raw = path.read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
            release = json.loads(raw)
            self.assertEqual(release["flush_reserve_seconds"], STAGE6_RESERVE)
            self.assertEqual(release["reviewed_plan_sha256"], sha256(self.plan))
            self.assertEqual(set(release["gates"]), set(GATES))
            for gate in GATES:
                self.assertEqual(release["gates"][gate]["evidence_sha256"], sha256(self.certificate(gate)))
            self.assertFalse(self.output.exists())
        with patch("assemble_stage6_release.load_release", side_effect=validate):
            digest = self.assemble()
        self.assertEqual(digest, sha256(self.output))
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.assemble()

    def test_valid_stage5_schema_trial_seals_and_rechecks_reviewed_bytes(self):
        from test_supervisor import QueueTests
        fixture = QueueTests()
        fixture.setUp()
        fixture.configure_witness_validator()
        fixture.write_release()
        self.addCleanup(fixture.doCleanups)
        root = self.output.parent
        trial = fixture.release["trials"][0]
        trial["contract_id"] = "STAGE6_A0"
        trial["witness_validator"]["validation_scope"] = "A0"
        trial["row_review"]["validation_scope"] = "A0"
        evidence = fixture.directory / trial["row_review"]["evidence"]
        target = root / evidence.name
        target.write_bytes(evidence.read_bytes())
        self.values["trials"] = [trial]
        atomic_json(self.plan, self.values)
        for gate in GATES:
            self.update_certificate(gate, plan_sha256=sha256(self.plan))
        digest = self.assemble()
        release, _, _ = load_release(self.output, digest)
        self.assertEqual(release["trials"], [trial])
        self.evidence.write_text("changed after sealing\n")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            load_release(self.output, digest)

    def test_real_supervisor_rejects_an_incomplete_trial(self):
        with self.assertRaises(KeyError):
            self.assemble()
        self.assertFalse(self.output.exists())

    def test_missing_review_blocks_assembly(self):
        self.certificate("G4").unlink()
        with self.assertRaisesRegex(ValueError, "missing regular review artifact"):
            self.assemble()
        self.assertFalse(self.output.exists())

    def test_review_of_old_plan_does_not_transfer_to_changed_plan(self):
        self.values["cpu_id"] = 1
        atomic_json(self.plan, self.values)
        with self.assertRaisesRegex(ValueError, "exact Stage 6 plan"):
            self.assemble()

    def test_changed_evidence_blocks_assembly(self):
        self.evidence.write_text("changed evidence\n")
        with self.assertRaisesRegex(ValueError, "artifact changed"):
            self.assemble()

    def test_self_review_rejected(self):
        self.update_certificate("G4", reviewer="Fixture Author")
        with self.assertRaisesRegex(ValueError, "must be independent"):
            self.assemble()

    def test_ineligible_review_status_rejected(self):
        self.update_certificate("G5", decision="NOT_REVIEWED")
        with self.assertRaisesRegex(ValueError, "has no approval"):
            self.assemble()

    def test_positive_findings_or_invalid_score_rejected(self):
        self.update_certificate("G4", high=1)
        with self.assertRaisesRegex(ValueError, "unresolved"):
            self.assemble()

    def test_elapsed_window_rejected(self):
        with self.assertRaisesRegex(ValueError, "flush reserve"):
            self.assemble(now=datetime(2026, 12, 15, 0, 31, tzinfo=timezone.utc))

    def test_expired_release_not_sealed(self):
        with self.assertRaisesRegex(ValueError, "deadline has elapsed"):
            self.assemble(now=datetime(2026, 12, 15, 1, tzinfo=timezone.utc))

    def test_reopened_window_uses_reviewed_start_and_deadline(self):
        later = datetime(2026, 12, 16, 10, tzinfo=timezone.utc)
        self.values["window_started_at"] = later.isoformat()
        self.values["hard_deadline"] = "2026-12-16T13:00:00Z"
        atomic_json(self.plan, self.values)
        for gate in GATES:
            self.update_certificate(gate, plan_sha256=sha256(self.plan))
        with patch("assemble_stage6_release.load_release"):
            self.assemble(now=later)
        self.assertEqual(json.loads(self.output.read_text())["hard_deadline"], self.values["hard_deadline"])

    def test_supervisor_validation_error_cannot_leave_a_final_file(self):
        validator = Mock(side_effect=ValueError("row metadata mismatch"))
        with patch("assemble_stage6_release.load_release", validator):
            with self.assertRaisesRegex(ValueError, "row metadata mismatch"):
                self.assemble()
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.output.parent.glob(".stage6-release-*")), [])


if __name__ == "__main__":
    unittest.main()

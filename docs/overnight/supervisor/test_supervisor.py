"""Schema and checkpoint tests. Run only on cgra with the VM lease held."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory
import unittest

from supervisor import (
    GATES, atomic_json, initial_state, latest_deadline, latest_launch, load_release,
    recover, queue_action, adapter_outcome, cgroup_populated, lease, checked_file,
    verified_cgroup_root,
)


SHA = "a" * 64
START = datetime(2026, 12, 13, 16, 0, tzinfo=timezone.utc)


class QueueTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.release_path = self.directory / "release.json"
        evidence = self.directory / "review.md"
        evidence.write_text("Synthetic review metadata for schema testing only\n")
        stamp = hashlib.sha256(evidence.read_bytes()).hexdigest()
        executable = str(Path("/bin/true").resolve())
        self.release = {
            "schema_version": 1,
            "status": "APPROVED_FOR_PRODUCTION",
            "vm_hostname": "cgra",
            "window_started_at": START.isoformat(),
            "hard_deadline": latest_deadline(START).isoformat(),
            "cpu_id": 0,
            "gates": {name: {
                "decision": "APPROVED", "reviewer": "schema-test", "score": 90,
                "high": 0, "critical": 0, "evidence": "review.md", "evidence_sha256": stamp,
            } for name in GATES},
            "trials": [{
                "trial_id": "fixture-1", "candidate_id": "test-fixture", "contract_id": "test-model",
                "mapper": "research", "cohort": "INDEPENDENT_EVALUATION",
                "argv": [executable], "exec_chain": [executable],
                "verified_files": {executable: hashlib.sha256(Path(executable).read_bytes()).hexdigest()},
                "timeout_seconds": 10, "seed": None, "seed_policy": "uncontrolled",
                "eligibility": {
                    "author_revision_verified": True, "same_graph_verified": True,
                    "same_arch_verified": True, "same_output_contract_verified": True,
                    "ii_comparable": True, "review_id": "schema-test",
                },
            }],
        }

    def write_release(self):
        command = json.dumps(self.release["trials"][0]["argv"], separators=(",", ":"), ensure_ascii=False)
        self.release["trials"][0]["reviewed_argv_sha256"] = hashlib.sha256(command.encode()).hexdigest()
        self.release_path.write_text(json.dumps(self.release))
        return hashlib.sha256(self.release_path.read_bytes()).hexdigest()

    def parse(self):
        return load_release(self.release_path, self.write_release())

    def test_release_accepts_reviewed_schema_without_dispatch(self):
        self.assertEqual(self.parse()[0], self.release)

    def test_changed_release_bytes_rejected(self):
        digest = self.write_release()
        self.release_path.write_bytes(self.release_path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "release SHA"):
            load_release(self.release_path, digest)

    def test_draft_release_rejected(self):
        self.release["status"] = "DRAFT"
        with self.assertRaisesRegex(ValueError, "production release"):
            self.parse()

    def test_missing_pilot_gate_rejected(self):
        self.release["gates"]["G5"]["decision"] = "PENDING"
        with self.assertRaisesRegex(ValueError, "G5"):
            self.parse()

    def test_unresolved_high_finding_rejected(self):
        self.release["gates"]["G4"]["high"] = 1
        with self.assertRaisesRegex(ValueError, "threshold"):
            self.parse()

    def test_changed_review_evidence_rejected(self):
        (self.directory / "review.md").write_text("changed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.parse()

    def test_historical_published_cohort_rejected(self):
        self.release["trials"][0]["cohort"] = "PUBLISHED_DATE_2023"
        with self.assertRaisesRegex(ValueError, "cohort"):
            self.parse()

    def test_unverified_date_trial_rejected(self):
        self.release["trials"][0]["cohort"] = "DATE_INPUT_RESEARCH_VM"
        with self.assertRaisesRegex(ValueError, "DATE identity"):
            self.parse()

    def test_unverified_pathseeker_rejected(self):
        self.release["trials"][0]["mapper"] = "pathseeker"
        with self.assertRaisesRegex(ValueError, "PathSeeker"):
            self.parse()

    def test_unmatched_contract_rejected(self):
        self.release["trials"][0]["eligibility"]["same_graph_verified"] = False
        with self.assertRaisesRegex(ValueError, "contract"):
            self.parse()

    def test_duplicate_trial_rejected(self):
        self.release["trials"].append(deepcopy(self.release["trials"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.parse()

    def test_unpinned_executable_rejected(self):
        self.release["trials"][0]["verified_files"] = {}
        with self.assertRaisesRegex(ValueError, "unpinned executable"):
            self.parse()

    def test_symlinked_artifact_path_rejected(self):
        executable = self.release["trials"][0]["argv"][0]
        symlink = self.directory / "true-symlink"
        symlink.symlink_to(executable)
        with self.assertRaisesRegex(ValueError, "symlinked or non-canonical"):
            checked_file(symlink, hashlib.sha256(Path(executable).read_bytes()).hexdigest())

    def test_unpinned_script_in_execution_chain_rejected(self):
        python_path = str(Path("/usr/bin/python3").resolve())
        self.release["trials"][0]["argv"] = [python_path, "/tmp/adapter.py"]
        self.release["trials"][0]["exec_chain"] = [python_path, "/tmp/adapter.py"]
        self.release["trials"][0]["verified_files"] = {
            python_path: hashlib.sha256(Path(python_path).read_bytes()).hexdigest(),
        }
        with self.assertRaisesRegex(ValueError, "unpinned interpreter or adapter"):
            self.parse()

    def test_unpinned_absolute_input_rejected(self):
        executable = self.release["trials"][0]["argv"][0]
        self.release["trials"][0]["argv"] = [executable, "--graph=/tmp/input.dot"]
        with self.assertRaisesRegex(ValueError, "command path must be absolute and pinned"):
            self.parse()

    def test_reviewed_argv_digest_mismatch_rejected(self):
        digest = self.write_release()
        self.release["trials"][0]["argv"].append("--changed-after-approval")
        self.release_path.write_text(json.dumps(self.release))
        with self.assertRaisesRegex(ValueError, "command differs from reviewed argv"):
            load_release(self.release_path, hashlib.sha256(self.release_path.read_bytes()).hexdigest())

    def test_interrupted_attempt_is_skipped_without_blocking_later_trials(self):
        self.assertEqual(queue_action("INTERRUPTED"), "SKIP")
        self.assertEqual(queue_action("NOT_RUN"), "RUN")

    def test_adapter_claim_never_becomes_validation_or_comparison_result(self):
        status, validation = adapter_outcome("PROVEN_OPTIMAL")
        self.assertEqual((status, validation), ("MAPPING_CLAIM_UNVERIFIED", "NOT_EVALUATED"))

    def test_shared_lease_rejects_a_second_dispatcher(self):
        lock_path = self.directory / ".review-run.lock"
        with lease(lock_path):
            with self.assertRaisesRegex(ValueError, "lease is held"):
                with lease(lock_path):
                    pass

    def test_hierarchical_cgroup_population_parser(self):
        events = self.directory / "cgroup.events"
        events.write_text("populated 1\nfrozen 0\n")
        self.assertTrue(cgroup_populated(self.directory))
        events.write_text("populated 0\nfrozen 0\n")
        self.assertFalse(cgroup_populated(self.directory))

    def test_deadline_uses_earlier_limit(self):
        self.assertEqual(latest_deadline(START), START + timedelta(hours=8))
        dawn = datetime(2026, 12, 14, 0, 30, tzinfo=timezone.utc)
        self.assertEqual(latest_deadline(dawn), datetime(2026, 12, 14, 1, 0, tzinfo=timezone.utc))
        self.release["hard_deadline"] = (START + timedelta(hours=9)).isoformat()
        with self.assertRaisesRegex(ValueError, "deadline"):
            self.parse()

    def test_no_launch_inside_flush_reserve(self):
        deadline = latest_deadline(START)
        self.assertFalse(latest_launch(deadline - timedelta(minutes=20), deadline, 10))
        self.assertTrue(latest_launch(deadline - timedelta(minutes=21), deadline, 10))

    def test_checkpoint_preserves_interrupted_attempt_without_implicit_retry(self):
        checkpoint = self.directory / "checkpoint.json"
        deadline = latest_deadline(START)
        state = initial_state(checkpoint, self.release, SHA, self.directory, deadline)
        state["trials"]["fixture-1"]["status"] = "RUNNING"
        atomic_json(checkpoint, state)
        resumed = initial_state(checkpoint, self.release, SHA, self.directory, deadline)
        recover(resumed, checkpoint, self.directory, self.directory)
        self.assertEqual(json.loads(checkpoint.read_text())["trials"]["fixture-1"]["status"], "INTERRUPTED")

    def test_checkpoint_rejects_different_release(self):
        checkpoint = self.directory / "checkpoint.json"
        deadline = latest_deadline(START)
        atomic_json(checkpoint, initial_state(checkpoint, self.release, SHA, self.directory, deadline))
        with self.assertRaisesRegex(ValueError, "checkpoint disagree"):
            initial_state(checkpoint, self.release, "b" * 64, self.directory, deadline)

    def test_current_session_cgroup_does_not_pass_hard_limit_preflight(self):
        relative = next(line.split(":", 2)[2] for line in Path("/proc/self/cgroup").read_text().splitlines()
                        if line.startswith("0::"))
        target = Path("/sys/fs/cgroup") / relative.lstrip("/")
        with self.assertRaisesRegex(ValueError, "delegat|controllers|writable"):
            verified_cgroup_root(target)


if __name__ == "__main__":
    if not sys.platform.startswith("linux") or socket.gethostname().split(".")[0] != "cgra":
        raise SystemExit("Run supervisor tests only on VM cgra")
    unittest.main()

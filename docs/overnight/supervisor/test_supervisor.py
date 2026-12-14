"""Schema and checkpoint tests. Run only on cgra with the VM lease held."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from supervisor import (
    GATES, atomic_json, initial_state, latest_deadline, latest_launch, load_release,
    recover, queue_action, adapter_outcome, cgroup_populated, lease, checked_file,
    checked_tree, tree_sha256, check_active_dispatch,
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
        row_evidence = self.directory / "row-review.md"
        row_evidence.write_text("Synthetic row review metadata for schema testing only\n")
        row_stamp = hashlib.sha256(row_evidence.read_bytes()).hexdigest()
        self.adapter_root = self.directory / "adapter"
        self.adapter_root.mkdir()
        executable = str(self.adapter_root / "mapper")
        shutil.copyfile(Path("/bin/true").resolve(), executable)
        Path(executable).chmod(0o755)
        executable_hash = hashlib.sha256(Path(executable).read_bytes()).hexdigest()
        graph_file = self.directory / "graph.dot"
        graph_file.write_text("digraph { a -> b }\n")
        architecture_file = self.directory / "architecture.json"
        architecture_file.write_text('{"rows":4,"cols":4}\n')
        graph_hash = hashlib.sha256(graph_file.read_bytes()).hexdigest()
        architecture_hash = hashlib.sha256(architecture_file.read_bytes()).hexdigest()
        graph_path, architecture_path = str(graph_file), str(architecture_file)
        self.tree_hash = tree_sha256(self.adapter_root)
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
                "argv": [executable, f"--graph={graph_path}", f"--architecture={architecture_path}"],
                "exec_chain": [executable],
                "verified_files": {executable: executable_hash, graph_path: graph_hash,
                                   architecture_path: architecture_hash},
                "verified_trees": {str(self.adapter_root): self.tree_hash},
                "adapter_invocation": {
                    "kind": "native", "entrypoint": executable, "entrypoint_sha256": executable_hash,
                    "mapper_binary": executable, "mapper_sha256": executable_hash,
                    "adapter_revision": "a" * 40, "mapper_revision": "b" * 40,
                },
                "input_graph": {"path": graph_path, "sha256": graph_hash, "reviewed_sha256": graph_hash,
                                "argv_option": "--graph"},
                "architecture_config": {"path": architecture_path, "sha256": architecture_hash,
                                         "argv_option": "--architecture",
                                         "reviewed_sha256": architecture_hash},
                "timeout_seconds": 10, "seed": None, "seed_policy": "uncontrolled",
                "eligibility": {
                    "author_revision_verified": True, "same_graph_verified": True,
                    "same_arch_verified": True, "same_output_contract_verified": True,
                    "ii_comparable": True, "review_id": "schema-test",
                    "reviewed_graph_sha256": graph_hash,
                    "reviewed_architecture_sha256": architecture_hash,
                    "reviewed_adapter_revision": "a" * 40,
                    "reviewed_mapper_revision": "b" * 40,
                    "reviewed_adapter_sha256": executable_hash,
                    "reviewed_mapper_sha256": executable_hash,
                    "reviewed_graph_argv_option": "--graph",
                    "reviewed_architecture_argv_option": "--architecture",
                },
                "row_review": {
                    "review_id": "schema-test", "reviewer": "schema-test",
                    "evidence": "row-review.md", "evidence_sha256": row_stamp,
                    "graph_sha256": graph_hash, "architecture_sha256": architecture_hash,
                    "argv_sha256": None, "graph_argv_option": "--graph",
                    "architecture_argv_option": "--architecture",
                    "adapter_revision": "a" * 40, "mapper_revision": "b" * 40,
                    "adapter_sha256": executable_hash, "mapper_sha256": executable_hash,
                    "interpreter_sha256": None,
                },
            }],
        }

    def write_release(self):
        command = json.dumps(self.release["trials"][0]["argv"], separators=(",", ":"), ensure_ascii=False)
        self.release["trials"][0]["reviewed_argv_sha256"] = hashlib.sha256(command.encode()).hexdigest()
        self.release["trials"][0]["eligibility"]["reviewed_argv_sha256"] = \
            self.release["trials"][0]["reviewed_argv_sha256"]
        self.release["trials"][0]["row_review"]["argv_sha256"] = \
            self.release["trials"][0]["reviewed_argv_sha256"]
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

    def test_changed_row_review_evidence_rejected(self):
        (self.directory / "row-review.md").write_text("changed")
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

    def test_graph_digest_must_match_independent_row_review(self):
        self.release["trials"][0]["eligibility"]["reviewed_graph_sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "row review is not bound to exact graph"):
            self.parse()

    def test_graph_option_must_match_independent_row_review(self):
        self.release["trials"][0]["eligibility"]["reviewed_graph_argv_option"] = "--input"
        with self.assertRaisesRegex(ValueError, "row review is not bound to exact graph"):
            self.parse()

    def test_mapper_digest_must_match_independent_row_review(self):
        self.release["trials"][0]["eligibility"]["reviewed_mapper_sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "row review is not bound to exact adapter and mapper"):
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

    def test_python_module_invocation_rejected(self):
        executable = self.release["trials"][0]["argv"][0]
        script = self.adapter_root / "adapter.py"
        script.write_text("print('adapter')\n")
        script_path = str(script)
        interpreter = str(Path(sys.executable).resolve())
        interpreter_hash = hashlib.sha256(Path(interpreter).read_bytes()).hexdigest()
        script_hash = hashlib.sha256(script.read_bytes()).hexdigest()
        old_args = self.release["trials"][0]["argv"][1:]
        self.release["trials"][0].update(
            argv=[interpreter, "-I", "-S", "-B", script_path, "-m", "unverified_module", *old_args],
            exec_chain=[interpreter, script_path],
            verified_files={executable: hashlib.sha256(Path(executable).read_bytes()).hexdigest(),
                            interpreter: interpreter_hash, script_path: script_hash},
            verified_trees={str(self.adapter_root): tree_sha256(self.adapter_root)},
            adapter_invocation={
                "kind": "python_script", "entrypoint": script_path, "entrypoint_sha256": script_hash,
                "interpreter": interpreter, "interpreter_sha256": interpreter_hash,
                "mapper_binary": executable,
                "mapper_sha256": hashlib.sha256(Path(executable).read_bytes()).hexdigest(),
                "adapter_revision": "a" * 40, "mapper_revision": "b" * 40,
                "python_roots": [str(self.adapter_root)],
                "python_extra_roots": [],
            },
        )
        with self.assertRaisesRegex(ValueError, "module-based Python invocation"):
            self.parse()

    def configure_python_invocation(self):
        trial = self.release["trials"][0]
        script = self.adapter_root / "adapter.py"
        script.write_text("print('adapter')\n")
        script_path = str(script)
        interpreter = str(self.adapter_root / "python")
        # A minimal fake ELF header is enough for schema preflight. It must never be executed
        # while loading/checking a release; the real content digest is checked before dispatch.
        Path(interpreter).write_bytes(b"\x7fELF" + b"X" * 128)
        Path(interpreter).chmod(0o755)
        interpreter_hash = hashlib.sha256(Path(interpreter).read_bytes()).hexdigest()
        script_hash = hashlib.sha256(script.read_bytes()).hexdigest()
        old_args = trial["argv"][1:]
        trial.update(
            argv=[interpreter, "-I", "-S", "-B", script_path, *old_args],
            exec_chain=[interpreter, script_path],
            verified_files={trial["argv"][0]: hashlib.sha256(Path(trial["argv"][0]).read_bytes()).hexdigest(),
                            interpreter: interpreter_hash, script_path: script_hash,
                            trial["input_graph"]["path"]: trial["input_graph"]["sha256"],
                            trial["architecture_config"]["path"]: trial["architecture_config"]["sha256"]},
            verified_trees={str(self.adapter_root): tree_sha256(self.adapter_root)},
            adapter_invocation={
                "kind": "python_script", "entrypoint": script_path, "entrypoint_sha256": script_hash,
                "interpreter": interpreter, "interpreter_sha256": interpreter_hash,
                "mapper_binary": trial["argv"][0], "mapper_sha256": trial["verified_files"][trial["argv"][0]],
                "adapter_revision": "a" * 40, "mapper_revision": "b" * 40,
                "python_roots": [str(self.adapter_root)], "python_extra_roots": [],
            },
        )
        trial["eligibility"]["reviewed_adapter_sha256"] = script_hash
        trial["row_review"]["adapter_sha256"] = script_hash
        trial["row_review"]["interpreter_sha256"] = interpreter_hash
        return interpreter

    def test_python_invocation_accepts_flags_and_check_only_never_executes_interpreter(self):
        interpreter = self.configure_python_invocation()
        Path(interpreter).write_bytes(b"\x7fELF" + b"M" * 128)
        with patch("supervisor.subprocess.check_output", side_effect=AssertionError("preflight executed interpreter")), \
             patch("supervisor.subprocess.Popen", side_effect=AssertionError("preflight spawned interpreter")):
            self.parse()
        original_hash = self.release["trials"][0]["verified_files"][interpreter]
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            checked_file(Path(interpreter), original_hash)

    def test_graph_path_prefix_substitution_is_rejected(self):
        trial = self.release["trials"][0]
        graph_path = trial["input_graph"]["path"]
        neighbor = Path(graph_path + ".old")
        neighbor.write_text("different graph\n")
        trial["verified_files"][str(neighbor)] = hashlib.sha256(neighbor.read_bytes()).hexdigest()
        trial["argv"].append(f"--graph={neighbor}")
        with self.assertRaisesRegex(ValueError, "graph path is not part of reviewed argv"):
            self.parse()

    def test_graph_and_architecture_paths_accept_exact_separate_tokens(self):
        trial = self.release["trials"][0]
        graph = trial["input_graph"]["path"]
        architecture = trial["architecture_config"]["path"]
        trial["argv"] = [trial["argv"][0], "--graph", graph, "--architecture", architecture]
        self.assertEqual(self.parse()[0], self.release)

    def test_unpinned_absolute_input_rejected(self):
        self.release["trials"][0]["argv"].append("--extra=/tmp/input.dot")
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
        events.write_text("frozen 0\n")
        with self.assertRaisesRegex(ValueError, "valid populated field"):
            cgroup_populated(self.directory)

    def test_pinned_tree_hash_detects_content_change(self):
        checked_tree(self.adapter_root, self.tree_hash)
        (self.adapter_root / "unexpected.py").write_text("# changed\n")
        with self.assertRaisesRegex(ValueError, "tree SHA-256 mismatch"):
            checked_tree(self.adapter_root, self.tree_hash)

    def test_active_dispatch_marker_blocks_populated_cgroup(self):
        relative = next(line.split(":", 2)[2] for line in Path("/proc/self/cgroup").read_text().splitlines()
                        if line.startswith("0::"))
        group = Path("/sys/fs/cgroup") / relative.lstrip("/")
        marker = self.directory / "results/overnight/.active_dispatch.json"
        marker.parent.mkdir(parents=True)
        marker.write_text(json.dumps({"status": "ACTIVE", "cgroup_path": str(group)}))
        with self.assertRaisesRegex(ValueError, "orphaned dispatch still has active processes"):
            check_active_dispatch(self.directory)

    def test_drained_active_dispatch_marker_is_preserved(self):
        marker = self.directory / "results/overnight/.active_dispatch.json"
        marker.parent.mkdir(parents=True)
        marker.write_text(json.dumps({"status": "ACTIVE", "cgroup_path":
                                      "/sys/fs/cgroup/cgra-benchmarks/nonexistent"}))
        check_active_dispatch(self.directory)
        self.assertEqual(json.loads(marker.read_text())["status"], "ORPHAN_DRAINED")

    def test_noncanonical_active_cgroup_path_is_rejected(self):
        marker = self.directory / "results/overnight/.active_dispatch.json"
        marker.parent.mkdir(parents=True)
        marker.write_text(json.dumps({"status": "ACTIVE", "cgroup_path":
                                      "/sys/fs/cgroup/../cgroup/nonexistent"}))
        with self.assertRaisesRegex(ValueError, "not canonical"):
            check_active_dispatch(self.directory)

    def test_deadline_is_capped_to_authorized_window(self):
        self.assertEqual(latest_deadline(START), START + timedelta(minutes=270))
        restarted = datetime(2026, 12, 14, 2, 0, 29, tzinfo=timezone.utc)
        self.assertEqual(latest_deadline(restarted), datetime(2026, 12, 14, 6, 30, 29, tzinfo=timezone.utc))
        self.release["hard_deadline"] = (START + timedelta(minutes=271)).isoformat()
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

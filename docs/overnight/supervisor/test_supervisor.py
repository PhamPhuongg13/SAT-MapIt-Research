"""Platform-independent supervisor schema, state and subprocess fixture tests."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from supervisor import (
    GATES, STAGE6_SCOPE, atomic_json, initial_state, latest_deadline, latest_launch, load_release,
    recover, queue_action, adapter_outcome, cgroup_populated, lease, checked_file,
    checked_tree, tree_sha256, check_active_dispatch,
    run_trial, sha256, utc,
)


SHA = "a" * 64
START = datetime(2026, 12, 13, 16, 0, tzinfo=timezone.utc)


class QueueTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name).resolve()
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
        Path(executable).write_bytes(b"\x7fELF" + b"synthetic schema fixture")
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
        self.configure_python_invocation()
        self.release["trials"][0]["argv"].extend(["-m", "unverified_module"])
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

    def test_directory_argv_requires_exact_tree_pin(self):
        trial = self.release["trials"][0]
        directory = self.directory / "dependencies"
        directory.mkdir()
        trial["argv"].extend([f"--mapper-root={self.adapter_root}", "--dependency-root", str(directory)])
        trial["verified_trees"][str(directory)] = tree_sha256(directory)
        self.parse()
        del trial["verified_trees"][str(directory)]
        with self.assertRaisesRegex(ValueError, "command path must be absolute and pinned"):
            self.parse()

    def test_python_mapper_requires_file_pin_and_tree_coverage(self):
        self.configure_python_invocation()
        trial = self.release["trials"][0]
        mapper_root = self.directory / "mapper-source"
        mapper_root.mkdir()
        mapper = mapper_root / "Mapper.py"
        mapper.write_text("class Mapper: pass\n")
        digest = sha256(mapper)
        trial["adapter_invocation"].update(mapper_binary=str(mapper), mapper_sha256=digest)
        trial["eligibility"]["reviewed_mapper_sha256"] = digest
        trial["row_review"]["mapper_sha256"] = digest
        trial["verified_trees"][str(mapper_root)] = tree_sha256(mapper_root)
        with self.assertRaisesRegex(ValueError, "mapper executable must be byte-pinned"):
            self.parse()
        trial["verified_files"][str(mapper)] = digest
        self.parse()
        del trial["verified_trees"][str(mapper_root)]
        with self.assertRaisesRegex(ValueError, "covered by a pinned tree"):
            self.parse()

    def configure_witness_validator(self, interpreter=None, source="print('{}')\n"):
        trial = self.release["trials"][0]
        if interpreter is None:
            interpreter = self.directory / "python"
            interpreter.write_bytes(b"\x7fELF" + b"synthetic interpreter")
        script = self.adapter_root / "validator.py"
        script.write_text(source)
        interpreter_digest, script_digest = sha256(interpreter), sha256(script)
        argv = [str(interpreter), "-I", "-S", "-B", str(script), f"--reference-root={self.adapter_root}"]
        digest = hashlib.sha256(json.dumps(argv, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        trial["witness_validator"] = {
            "kind": "python_script", "interpreter": str(interpreter), "interpreter_sha256": interpreter_digest,
            "entrypoint": str(script), "entrypoint_sha256": script_digest,
            "argv": argv, "reviewed_argv_sha256": digest, "exec_chain": [str(interpreter), str(script)],
            "witness_option": "--witness", "timeout_seconds": 2,
        }
        trial["verified_files"].update({str(interpreter): interpreter_digest, str(script): script_digest})
        trial["verified_trees"][str(self.adapter_root)] = tree_sha256(self.adapter_root)
        trial["row_review"].update(validator_argv_sha256=digest, validator_sha256=script_digest)
        return trial

    def test_pinned_witness_validator_schema_is_accepted(self):
        self.configure_witness_validator()
        self.assertEqual(self.parse()[0], self.release)

    def test_unpinned_witness_validator_script_is_rejected(self):
        trial = self.configure_witness_validator()
        del trial["verified_files"][trial["witness_validator"]["entrypoint"]]
        with self.assertRaisesRegex(ValueError, "witness validator entrypoint must be byte-pinned"):
            self.parse()

    def test_witness_validator_requires_both_row_review_bindings(self):
        for field in ("validator_sha256", "validator_argv_sha256"):
            with self.subTest(field=field):
                trial = self.configure_witness_validator()
                del trial["row_review"][field]
                with self.assertRaisesRegex(ValueError, "row review is not bound to exact witness validator"):
                    self.parse()

    def test_witness_validator_rejects_module_flag(self):
        trial = self.configure_witness_validator()
        trial["witness_validator"]["argv"].extend(["-m", "module"])
        with self.assertRaisesRegex(ValueError, "module-based Python invocation"):
            self.parse()

    def test_symlinked_witness_validator_is_rejected(self):
        trial = self.configure_witness_validator()
        script = Path(trial["witness_validator"]["entrypoint"])
        target = script.rename(self.directory / "target.py")
        script.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "symlinked or non-canonical"):
            self.parse()

    def test_witness_validator_rejects_malformed_spec(self):
        for field, value, reason in (
            ("extra", True, "unknown or missing fields"),
            ("witness_option", "--reference-root", "invalid or duplicate"),
            ("witness_option", "--witness=x", "invalid or duplicate"),
            ("timeout_seconds", True, "invalid witness validator timeout"),
            ("timeout_seconds", 121, "invalid witness validator timeout"),
        ):
            with self.subTest(field=field, value=value):
                trial = self.configure_witness_validator()
                trial["witness_validator"][field] = value
                with self.assertRaisesRegex(ValueError, reason):
                    self.parse()

    def dispatch_fixture(self, attempt_name, claim="MAPPED", adapter_ii=2, witness="2", validator_source=None,
                         with_validator=True):
        interpreter = Path(sys.executable).resolve()
        if validator_source is None:
            validator_source = """\
import json
from pathlib import Path
import sys
assert sys.argv[-2] == "--witness"
ii = json.loads(Path(sys.argv[-1]).read_text())
print(json.dumps({"status": "VALID_PRE_RA_WITNESS" if ii == 2 else "INVALID_WITNESS", "ii": ii}))
"""
        trial = self.configure_witness_validator(interpreter, validator_source)
        if not with_validator:
            del trial["witness_validator"]
        script = self.adapter_root / "adapter.py"
        report = json.dumps({"trial_id": trial["trial_id"], "status": claim, "ii": adapter_ii})
        source = "from pathlib import Path\n"
        source += f"Path('adapter-result.json').write_text({report!r})\n"
        if witness == "symlink":
            source += "Path('placement-witness.json').symlink_to('adapter-result.json')\n"
        elif witness is not None:
            source += f"Path('placement-witness.json').write_text({witness!r})\n"
        script.write_text(source)
        trial["argv"] = [str(interpreter), "-I", "-S", "-B", str(script)]
        trial["verified_files"][str(script)] = sha256(script)
        trial["verified_trees"][str(self.adapter_root)] = tree_sha256(self.adapter_root)

        state_dir = self.directory / attempt_name / "results" / "overnight" / "queue"
        state_dir.mkdir(parents=True)
        checkpoint = state_dir / "checkpoint.json"
        deadline = utc() + timedelta(hours=1)
        state = initial_state(checkpoint, self.release, SHA, self.directory, deadline)
        real_popen = subprocess.Popen

        def launch(argv, **kwargs):
            if argv[4:5] == ["_watchdog"]:
                os.write(kwargs["pass_fds"][0], b"1")
                return Mock(poll=Mock(return_value=None))
            return real_popen(argv, **kwargs)

        with patch("supervisor.create_cgroup", return_value={}), \
             patch("supervisor.write_control"), \
             patch("supervisor.cgroup_populated", return_value=False), \
             patch("supervisor.cgroup_values", return_value={"memory.events": {}}), \
             patch("supervisor.os.sched_setaffinity", create=True), \
             patch("supervisor.subprocess.Popen", side_effect=launch), \
             lease(self.directory / "dispatch.lock") as lock:
            self.assertTrue(run_trial(trial, self.release, deadline, state, checkpoint, state_dir,
                                      self.directory, lambda: False, lock.fileno()))
        attempt = state_dir / trial["trial_id"]
        result = json.loads((attempt / "result.json").read_text())
        self.assertEqual(json.loads(checkpoint.read_text())["trials"][trial["trial_id"]],
                         {"dispatched_at": state["trials"][trial["trial_id"]]["dispatched_at"],
                          "evidence": f"{trial['trial_id']}/result.json",
                          "result_sha256": sha256(attempt / "result.json"), **result})
        return attempt, result

    def test_dispatch_accepts_independently_validated_mapping(self):
        attempt, result = self.dispatch_fixture("valid")
        self.assertEqual(result["status"], "MAPPED")
        self.assertEqual(result["validation"], "VALID_PRE_RA_WITNESS")
        self.assertEqual(result["validated_ii"], 2)
        self.assertIs(result["comparison_eligible"], True)
        self.assertEqual(result["witness_sha256"], sha256(attempt / "placement-witness.json"))
        self.assertEqual(result["validator_exit_code"], 0)
        self.assertGreater(result["validator_wall_seconds"], 0)
        self.assertEqual(json.loads((attempt / "validator-stdout.log").read_text())["ii"], 2)
        self.assertEqual((attempt / "validator-stderr.log").read_bytes(), b"")

    def test_dispatch_rejects_witness_failures(self):
        for case, kwargs, reason, code in (
            ("tampered", {"witness": "3"}, "invalid witness validator verdict", 0),
            ("missing", {"witness": None}, "regular non-symlink file", None),
            ("symlink", {"witness": "symlink"}, "regular non-symlink file", None),
            ("mismatch", {"adapter_ii": 3}, "II mismatch", 0),
            ("crash", {"validator_source": "raise RuntimeError('validator crashed')"}, "exited with code", 1),
            ("malformed", {"validator_source": "print('garbage')"}, "Expecting value", 0),
            ("bool-ii", {"validator_source": """print('{"status":"VALID_PRE_RA_WITNESS","ii":true}')"""},
             "invalid witness validator verdict", 0),
            ("timeout", {"validator_source": "import time\ntime.sleep(10)\n"}, "timed out", None),
        ):
            with self.subTest(case=case):
                attempt, result = self.dispatch_fixture(case, **kwargs)
                self.assertEqual(result["status"], "INVALID_WITNESS")
                self.assertEqual(result["validation"], "INVALID_WITNESS")
                self.assertIs(result["comparison_eligible"], False)
                self.assertIsNone(result["validated_ii"])
                self.assertEqual(result["validator_exit_code"], code)
                self.assertIn(reason, result["failure"])
                if case == "crash":
                    self.assertIn("validator crashed", (attempt / "validator-stderr.log").read_text())

    def test_dispatch_skips_validation_for_non_mapping_claims_or_legacy_trial(self):
        for claim, validation, expected, with_validator in (
            ("II_LIMIT", "NOT_APPLICABLE", "II_LIMIT", True),
            ("INVALID_WITNESS", "INVALID_WITNESS", "INVALID_WITNESS", True),
            ("PROVEN_INFEASIBLE", "NOT_EVALUATED", "MAPPING_CLAIM_UNVERIFIED", True),
            ("MAPPED", "NOT_EVALUATED", "MAPPING_CLAIM_UNVERIFIED", False),
        ):
            with self.subTest(claim=claim):
                attempt, result = self.dispatch_fixture(claim, claim=claim, with_validator=with_validator)
                self.assertEqual(result["status"], expected)
                self.assertEqual(result["validation"], validation)
                self.assertIs(result["comparison_eligible"], False)
                self.assertFalse((attempt / "validator-stdout.log").exists())

    def test_reviewed_argv_digest_mismatch_rejected(self):
        digest = self.write_release()
        self.release["trials"][0]["argv"].append("--changed-after-approval")
        self.release_path.write_text(json.dumps(self.release))
        with self.assertRaisesRegex(ValueError, "command differs from reviewed argv"):
            load_release(self.release_path, hashlib.sha256(self.release_path.read_bytes()).hexdigest())

    def test_interrupted_attempt_is_skipped_without_blocking_later_trials(self):
        self.assertEqual(queue_action("INTERRUPTED"), "SKIP")
        self.assertEqual(queue_action("NOT_RUN"), "RUN")

    def test_stage6_censored_and_failed_jobs_allow_independent_rows_but_infra_does_not(self):
        for status in ("OOM", "PROCESS_ERROR", "UNSUPPORTED", "TIMEOUT"):
            self.assertEqual(queue_action(status, stage6=True), "SKIP")
        for status in ("WATCHDOG_BLOCKED", "RESOURCE_SETUP_BLOCKED", "INVALID_WITNESS"):
            self.assertEqual(queue_action(status, stage6=True), "STOP")
        self.assertEqual(queue_action("OOM"), "STOP")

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

    def test_recover_writes_durable_interruption_and_preserves_raw_logs(self):
        checkpoint = self.directory / "checkpoint.json"
        deadline = latest_deadline(START)
        state = initial_state(checkpoint, self.release, SHA, self.directory, deadline)
        state["trials"]["fixture-1"]["status"] = "RUNNING"
        attempt = self.directory / "fixture-1"
        attempt.mkdir()
        stdout = attempt / "stdout.log"
        stdout.write_bytes(b"partial output")
        atomic_json(checkpoint, state)
        recover(state, checkpoint, self.directory, self.directory)
        durable = json.loads((attempt / "result.json").read_text())
        self.assertEqual(durable["status"], "INTERRUPTED")
        self.assertEqual(durable["release_sha256"], SHA)
        self.assertEqual(durable["stdout_sha256"], sha256(stdout))
        self.assertEqual(stdout.read_bytes(), b"partial output")
        self.assertEqual({**durable, "result_sha256": sha256(attempt / "result.json")},
                         json.loads(checkpoint.read_text())["trials"]["fixture-1"])

    def test_recover_prefers_durable_result_left_before_checkpoint(self):
        checkpoint = self.directory / "checkpoint.json"
        state = initial_state(checkpoint, self.release, SHA, self.directory, latest_deadline(START))
        state["trials"]["fixture-1"]["status"] = "RUNNING"
        attempt = self.directory / "fixture-1"
        attempt.mkdir()
        durable = {"status": "OOM", "trial_id": "fixture-1", "release_sha256": SHA}
        atomic_json(attempt / "result.json", durable)
        recover(state, checkpoint, self.directory, self.directory)
        self.assertEqual({**durable, "result_sha256": sha256(attempt / "result.json")},
                         json.loads(checkpoint.read_text())["trials"]["fixture-1"])

    def test_recovery_rejects_modified_evidence_before_checkpoint_update(self):
        checkpoint = self.directory / "checkpoint.json"
        deadline = latest_deadline(START)
        state = initial_state(checkpoint, self.release, SHA, self.directory, deadline)
        state["trials"]["fixture-1"]["status"] = "RUNNING"
        atomic_json(checkpoint, state)
        attempt = self.directory / "fixture-1"
        attempt.mkdir()
        stdout = attempt / "stdout.log"
        stdout.write_bytes(b"original output")
        result = {"status": "INTERRUPTED", "trial_id": "fixture-1", "release_sha256": SHA,
                  "stdout_sha256": sha256(stdout)}
        atomic_json(attempt / "result.json", result)
        stdout.write_bytes(b"modified output")
        with self.assertRaisesRegex(ValueError, "artifact SHA-256 mismatch"):
            recover(state, checkpoint, self.directory, self.directory)
        self.assertEqual(json.loads(checkpoint.read_text())["trials"]["fixture-1"]["status"], "RUNNING")

    def test_terminal_checkpoint_rechecks_artifact_and_result_digest(self):
        checkpoint = self.directory / "checkpoint.json"
        deadline = latest_deadline(START)
        state = initial_state(checkpoint, self.release, SHA, self.directory, deadline)
        state["trials"]["fixture-1"]["status"] = "RUNNING"
        attempt = self.directory / "fixture-1"
        attempt.mkdir()
        stdout = attempt / "stdout.log"
        stdout.write_bytes(b"frozen output")
        recover(state, checkpoint, self.directory, self.directory)
        # A clean terminal checkpoint can resume.
        recover(state, checkpoint, self.directory, self.directory)
        frozen = (attempt / "result.json").read_bytes()
        (attempt / "result.json").write_bytes(frozen + b" ")
        with self.assertRaisesRegex(ValueError, "checkpoint disagrees"):
            recover(state, checkpoint, self.directory, self.directory)
        (attempt / "result.json").write_bytes(frozen)
        stdout.unlink()
        with self.assertRaisesRegex(ValueError, "artifact SHA-256 mismatch"):
            recover(state, checkpoint, self.directory, self.directory)
        stdout.write_bytes(b"frozen output")
        (attempt / "result.json").unlink()
        with self.assertRaisesRegex(ValueError, "missing for terminal trial"):
            recover(state, checkpoint, self.directory, self.directory)

    def test_modern_checkpoints_fail_closed_on_missing_signatures_or_stale_attempt(self):
        for mode in ("missing-result-digest", "unsigned-stdout", "stale-attempt"):
            with self.subTest(mode=mode):
                case = self.directory / mode
                attempt = case / "fixture-1"
                attempt.mkdir(parents=True)
                checkpoint = case / "checkpoint.json"
                state = initial_state(checkpoint, self.release, SHA, case, latest_deadline(START))
                item = state["trials"]["fixture-1"]
                result = {"status": "INTERRUPTED", "trial_id": "fixture-1", "release_sha256": SHA}
                terminal = attempt / "result.json"
                if mode == "missing-result-digest":
                    item.update(result)
                    atomic_json(terminal, result)
                    expected = "checkpoint disagrees"
                elif mode == "unsigned-stdout":
                    item["status"] = "RUNNING"
                    atomic_json(terminal, result)
                    (attempt / "stdout.log").write_bytes(b"unsigned")
                    expected = "artifact is unsigned"
                else:
                    expected = "unexpected attempt directory"
                with self.assertRaisesRegex(ValueError, expected):
                    recover(state, checkpoint, case, case)

    def test_comparable_recovery_requires_required_evidence_roles(self):
        checkpoint = self.directory / "checkpoint.json"
        state = initial_state(checkpoint, self.release, SHA, self.directory, latest_deadline(START))
        item = state["trials"]["fixture-1"]
        item["status"] = "RUNNING"
        attempt = self.directory / "fixture-1"
        attempt.mkdir()
        result = {"status": "PROVEN_OPTIMAL", "trial_id": "fixture-1", "release_sha256": SHA}
        atomic_json(attempt / "result.json", result)
        with self.assertRaisesRegex(ValueError, "comparable result is missing required evidence"):
            recover(state, checkpoint, self.directory, self.directory)
        self.assertEqual(item["status"], "RUNNING")

    def test_reviewed_stage6_release_rejects_checkpoint_schema_downgrade(self):
        self.release["approval_scope"] = STAGE6_SCOPE
        checkpoint = self.directory / "checkpoint.json"
        deadline = latest_deadline(START)
        initial = initial_state(checkpoint, self.release, SHA, self.directory, deadline)
        self.assertEqual(initial["checkpoint_version"], 2)
        self.assertEqual(initial["approval_scope"], STAGE6_SCOPE)
        initial.pop("checkpoint_version")
        initial.pop("approval_scope")
        atomic_json(checkpoint, initial)
        with self.assertRaisesRegex(ValueError, "Stage 6 checkpoint schema"):
            initial_state(checkpoint, self.release, SHA, self.directory, deadline)

    def test_atomic_json_preserves_existing_value_on_serialization_error(self):
        path = self.directory / "atomic.json"
        atomic_json(path, {"value": "stable"})
        with self.assertRaises(TypeError):
            atomic_json(path, {"value": object()})
        self.assertEqual(json.loads(path.read_text()), {"value": "stable"})
        self.assertEqual(list(self.directory.glob(".atomic.json.*")), [])

    def test_stage6_release_flush_reserve_closes_queue_earlier(self):
        self.release["flush_reserve_seconds"] = 1800
        _, _, deadline = self.parse()
        self.assertTrue(latest_launch(deadline - timedelta(minutes=31), deadline, 10, 1800))
        self.assertFalse(latest_launch(deadline - timedelta(minutes=29), deadline, 10, 1800))
        self.release["flush_reserve_seconds"] = 0
        with self.assertRaisesRegex(ValueError, "flush reserve"):
            self.parse()

    def test_checkpoint_rejects_different_release(self):
        checkpoint = self.directory / "checkpoint.json"
        deadline = latest_deadline(START)
        atomic_json(checkpoint, initial_state(checkpoint, self.release, SHA, self.directory, deadline))
        with self.assertRaisesRegex(ValueError, "checkpoint disagree"):
            initial_state(checkpoint, self.release, "b" * 64, self.directory, deadline)

if __name__ == "__main__":
    unittest.main()

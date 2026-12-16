"""Adversarial inputs for the runner and validators, never mapper benchmark fixtures."""

from pathlib import Path
import shutil
import json
import socket
import subprocess
import sys
import tempfile
import time
import os
import signal
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from provenance import (BUNDLE, FIXTURES, PINS, ProvenanceError, check_hashes,
                       check_repo, exclusive_workspace_lease, cgroup_populated_state)
from runner_entry import execute, interrupted
from witness import InvalidWitness, placement, verdict

CFG = {"rows": 4, "cols": 4, "registers": 4}


class WitnessTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.run = Path(folder.name)
        self.debug = self.run / "debugfile"
        self.debug.write_text("MII = 2\t Current II=2\nMapping is completed\n")
        self.kernel = self.run / "kernel.sch"
        self.rows = ["-1\t0\t0"] * 32
        self.rows[0] = "0\t0\t0"
        self.rows[17] = "1\t0\t1"
        self.kernel.write_text("\n".join([*self.rows, "32"]) + "\n")
        (self.run / "rfConfig.txt").write_text("".join(f"{i}\t0\n" for i in range(16)))
        cells = ["F"] * 32
        cells[0], cells[17] = "0(0)", "1(0)"
        self.log = "***Kernel Start***\n" + " ".join(cells) + "\n***Kernel End***\n"

    def ramp(self, **kwargs):
        return verdict("ramp", self.log, self.run, CFG,
                       graph_data=({0, 1}, [(0, 1, 0, "TRU")]), **kwargs)

    def test_sat_then_register_allocation_exit_zero(self):
        result = verdict("original", "SAT\nColors needed: 11\n", self.run, CFG)
        self.assertEqual(result["status"], "candidate_sat")
        self.assertFalse(result["mapping_completed"])

    def test_research_demo_proof_is_not_mislabeled_as_test_suite(self):
        result = verdict("research-demo", "PROVEN_FEASIBLE 4 theorem-check\n", self.run,
                         {"expected_ii": 4})
        self.assertEqual(result["status"], "feasibility_proven")
        self.assertEqual(result["validation"], "declared_proof_scope")

    def test_original_malformed_register_witness_is_rejected(self):
        from witness import original
        witness = {"register_allocation_returned": True, "assembly_returned": True,
                   "ii": 2, "schedule": [[0, 0]], "kernel": [[0, 0, 0]],
                   "instructions": [{"node": 0, "pe": 0, "cycle": 0, "registers": [None] * 4}]}
        target = self.run / "original.json"
        target.write_text(__import__("json").dumps(witness))
        with self.assertRaisesRegex(InvalidWitness, "malformed register"):
            original("II: 2\nKernel\n[0]\n[]\nSchedule\nT = 0\nKernel: 0 - 1\n", target,
                     {0}, [], CFG)

    def test_invalid_nonempty_kernel(self):
        self.kernel.write_text("not a kernel\n")
        self.assertEqual(self.ramp()["status"], "invalid_witness")

    def test_truncated_kernel(self):
        self.kernel.write_text("\n".join([*self.rows[:-1], "32"]) + "\n")
        self.assertEqual(self.ramp()["status"], "invalid_witness")

    def test_missing_completion(self):
        self.debug.write_text("MII = 2\tCurrent II=2\n")
        self.assertEqual(self.ramp()["status"], "invalid_witness")

    def test_timeout_takes_precedence_over_kernel(self):
        self.assertEqual(self.ramp(timed_out=True, returncode=-9)["status"], "timeout")

    def test_nonzero_process_exit(self):
        self.assertEqual(self.ramp(returncode=1)["status"], "mapping_failed")

    def test_inconsistent_ii(self):
        self.debug.write_text("MII = 2\tCurrent II=3\nMapping is completed\n")
        self.assertEqual(self.ramp()["status"], "invalid_witness")

    def test_zero_ii(self):
        self.debug.write_text("MII = 0\tCurrent II=0\nMapping is completed\n")
        self.assertEqual(self.ramp()["status"], "invalid_witness")

    def test_missing_node(self):
        with self.assertRaisesRegex(InvalidWitness, "missing"):
            placement(2, [(0, 0, 0, 0)], {0, 1}, [], CFG)

    def test_duplicate_node(self):
        with self.assertRaisesRegex(InvalidWitness, "duplicate"):
            placement(2, [(0, 0, 0, 0), (0, 1, 1, 1)], {0}, [], CFG)

    def test_collision(self):
        with self.assertRaisesRegex(InvalidWitness, "collision"):
            placement(2, [(0, 0, 0, 0), (1, 0, 0, 2)], {0, 1}, [], CFG)

    def test_dependency_timing(self):
        with self.assertRaisesRegex(InvalidWitness, "dependency timing"):
            placement(2, [(0, 0, 1, 1), (1, 1, 0, 0)], {0, 1}, [(0, 1, 0, 1)], CFG)

    def test_topology(self):
        with self.assertRaisesRegex(InvalidWitness, "topology"):
            placement(2, [(0, 0, 0, 0), (1, 2, 1, 1)], {0, 1}, [(0, 1, 0, 1)], CFG)

    def test_valid_torus_wrap(self):
        self.assertEqual(placement(2, [(0, 0, 0, 0), (1, 3, 1, 1)], {0, 1}, [(0, 1, 0, 1)], CFG), [])

    def test_valid_ramp_is_only_partial(self):
        result = self.ramp()
        self.assertEqual(result["status"], "witness_partially_validated")
        self.assertTrue(result["mapping_completed"])
        self.assertTrue(result["unverified"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires Linux process and cgroup semantics")
    def test_real_process_timeout(self):
        rc, timed_out, _, _ = execute(["/bin/sleep", "10"], self.run, self.run,
                                      {"PATH": "/usr/bin:/bin"}, 0.1)
        self.assertTrue(timed_out)
        self.assertNotEqual(rc, 0)

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires Linux process and cgroup semantics")
    def test_timeout_kills_descendant_processes(self):
        pidfile = self.run / "child.pid"
        shell = f"sleep 30 & echo $! > {pidfile}; wait"
        rc, timed_out, _, _ = execute(["/bin/sh", "-c", shell], self.run, self.run,
                                      {"PATH": "/usr/bin:/bin"}, 0.15)
        self.assertTrue(timed_out)
        child = int(pidfile.read_text())
        for _ in range(20):
            try:
                state = Path(f"/proc/{child}/stat").read_text().split()[2]
            except (FileNotFoundError, ProcessLookupError):
                state = "gone"
            if state in {"gone", "Z"}:
                break
            time.sleep(0.05)
        self.assertIn(state, {"gone", "Z"})

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires Linux process and cgroup semantics")
    def test_term_signal_kills_descendant_processes(self):
        pidfile = self.run / "signal-child.pid"
        worker = self.run / "signal-worker.py"
        worker.write_text(
            "import sys,signal,time; sys.path.insert(0,sys.argv[1]); "
            "from runner_entry import execute,interrupted; "
            "signal.signal(signal.SIGTERM,interrupted); "
            f"execute(['/bin/sh','-c','sleep 30 & echo $! > {pidfile}; wait'],"
            f"__import__('pathlib').Path('{self.run}'),"
            f"__import__('pathlib').Path('{self.run}'),{{'PATH':'/usr/bin:/bin'}},20)"
        )
        process = subprocess.Popen([sys.executable, "-I", "-B", str(worker),
                                    str(Path(__file__).resolve().parents[1] / "scripts")])
        for _ in range(100):
            if pidfile.exists():
                break
            if process.poll() is not None:
                self.fail("signal worker exited before child was started")
            time.sleep(0.02)
        self.assertTrue(pidfile.exists())
        child = int(pidfile.read_text())
        process.send_signal(signal.SIGTERM)
        self.assertEqual(process.wait(timeout=3), 128 + signal.SIGTERM)
        for _ in range(20):
            try:
                state = Path(f"/proc/{child}/stat").read_text().split()[2]
            except (FileNotFoundError, ProcessLookupError):
                state = "gone"
            if state in {"gone", "Z"}:
                break
            time.sleep(0.05)
        self.assertIn(state, {"gone", "Z"})


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def source_repo(self):
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.root), *args], stderr=subprocess.PIPE)

        git("init")
        (self.root / "mapper.py").write_text("pass\n")
        git("add", "mapper.py")
        git("-c", "user.email=test@example.invalid", "-c", "user.name=test", "commit", "-m", "fixture")
        return git("rev-parse", "HEAD").decode().strip()

    def fake_bundle(self):
        bundle = self.root / "bundle"
        shutil.copytree(BUNDLE / "scripts", bundle / "scripts")
        shutil.copytree(BUNDLE / "environment", bundle / "environment")
        shutil.copytree(BUNDLE / "benchmarks", bundle / "benchmarks")
        return bundle

    def run_cli_preflight(self, bundle, tool):
        env = {"PATH": "/usr/bin:/bin", "HOME": str(Path.home()),
               "CGRA_WORKSPACE": str(Path.home() / "CGRA-Research")}
        script = bundle / "scripts/runner_entry.py"
        return subprocess.run([sys.executable, "-I", "-B", str(script), tool],
                              env=env, capture_output=True, text=True, timeout=20)

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires the pinned Linux runner environment")
    def test_cli_rejects_wrong_revision_before_mapper_launch(self):
        bundle = self.fake_bundle()
        pins = __import__("json").loads((bundle / "environment/pins.json").read_text())
        pins["repositories"]["lite"][2] = "0" * 40
        (bundle / "environment/pins.json").write_text(__import__("json").dumps(pins))
        result = self.run_cli_preflight(bundle, "lite")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unsupported_input", result.stdout)
        self.assertIn("incorrect revision", result.stdout)

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires the pinned Linux runner environment")
    def test_cli_rejects_modified_fixture_before_mapper_launch(self):
        bundle = self.fake_bundle()
        fixture = bundle / FIXTURES["lite"]["edges"]
        fixture.write_text(fixture.read_text() + "\n# adversarial byte change\n")
        result = self.run_cli_preflight(bundle, "lite")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unsupported_input", result.stdout)
        self.assertIn("checksum mismatch", result.stdout)

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires the pinned Linux runner environment")
    def test_cli_rejects_modified_binary_before_mapper_launch(self):
        bundle = self.fake_bundle()
        pins = __import__("json").loads((bundle / "environment/pins.json").read_text())
        original = PINS["ramp"]["ramp"]
        modified = self.root / "RAMP-mutated"
        source = Path.home() / "CGRA-Research" / original["binary"]
        shutil.copyfile(source, modified)
        with modified.open("r+b") as handle:
            handle.seek(0)
            handle.write(bytes([handle.read(1)[0] ^ 1]))
        pins["ramp"]["ramp"]["binary"] = str(modified)
        (bundle / "environment/pins.json").write_text(__import__("json").dumps(pins))
        result = self.run_cli_preflight(bundle, "ramp")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unsupported_input", result.stdout)
        self.assertIn("checksum mismatch", result.stdout)

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires the pinned Linux runner environment")
    def test_cli_ignores_venv_startup_hook_that_fakes_passing_pytest(self):
        bundle = self.fake_bundle()
        pins = json.loads((bundle / "environment/pins.json").read_text())
        root = Path.home() / "CGRA-Research"
        real_venv = root / PINS["venvs"]["research"]
        fake_venv = self.root / "hooked-venv"
        fake_site = fake_venv / "lib/python3.10/site-packages"
        (fake_venv / "bin").mkdir(parents=True)
        fake_site.mkdir(parents=True)
        (fake_venv / "bin/python").symlink_to(real_venv / "bin/python")
        shutil.copyfile(real_venv / "pyvenv.cfg", fake_venv / "pyvenv.cfg")
        real_site = real_venv / "lib/python3.10/site-packages"
        for child in real_site.iterdir():
            if child.name in {"pytest", "distutils-precedence.pth"}:
                continue
            (fake_site / child.name).symlink_to(child, target_is_directory=child.is_dir())
        fake_pytest = fake_site / "pytest"
        fake_pytest.mkdir()
        (fake_pytest / "__init__.py").write_text(
            "def main(args):\n    print('FAKE_PYTEST_FAILURE')\n    raise SystemExit(1)\n")
        hook = "import os; print('256 passed in 0.00s', flush=True); os._exit(0)\n"
        (fake_site / "sitecustomize.py").write_text(hook)
        (fake_site / "rogue.pth").write_text(hook)
        pins["venvs"]["research"] = str(fake_venv)
        (bundle / "environment/pins.json").write_text(json.dumps(pins))

        result = self.run_cli_preflight(bundle, "research")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        record = json.loads(result.stdout)
        self.assertEqual(record["status"], "mapping_failed")
        log = (Path(record["directory"]) / "execution.log").read_text()
        self.assertIn("FAKE_PYTEST_FAILURE", log)
        self.assertNotIn("256 passed in 0.00s", log)

    def test_wrong_repository_revision(self):
        self.source_repo()
        with patch.dict(PINS["repositories"], test=(".", "", "0" * 40, ["mapper.py"])):
            with self.assertRaisesRegex(ProvenanceError, "incorrect revision"):
                check_repo(self.root, "test")

    def test_modified_tracked_source(self):
        revision = self.source_repo()
        (self.root / "mapper.py").write_text("raise RuntimeError\n")
        with patch.dict(PINS["repositories"], test=(".", "", revision, ["mapper.py"])):
            with self.assertRaisesRegex(ProvenanceError, "tracked source changed"):
                check_repo(self.root, "test")

    def test_modified_benchmark_input(self):
        expected = FIXTURES["lite"]["fixture_sha256"]
        for relative in expected:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(BUNDLE / relative, target)
        check_hashes(self.root, expected)
        (self.root / FIXTURES["lite"]["edges"]).write_text("modified\n")
        with self.assertRaisesRegex(ProvenanceError, "checksum mismatch"):
            check_hashes(self.root, expected)

    def test_modified_mapper_binary(self):
        spec = PINS["ramp"]["ramp"]
        file = self.root / spec["binary"]
        file.parent.mkdir(parents=True)
        file.write_bytes(b"modified binary")
        with self.assertRaisesRegex(ProvenanceError, "checksum mismatch"):
            check_hashes(self.root, {spec["binary"]: spec["sha256"]})

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires the pinned Linux runner environment")
    def test_lease_serializes_distinct_workspaces(self):
        scripts = Path(__file__).resolve().parents[1] / "scripts"
        ready = self.root / "lease-ready"
        code = ("import sys,time; sys.path.insert(0,sys.argv[1]); "
                "from provenance import exclusive_workspace_lease; "
                "lease=exclusive_workspace_lease(); lease.__enter__(); "
                "open(sys.argv[2],'w').close(); time.sleep(.45); lease.__exit__(None,None,None)")
        first = subprocess.Popen([sys.executable, "-I", "-B", "-c", code,
                                  str(scripts), str(ready)])
        for _ in range(100):
            if ready.exists():
                break
            if first.poll() is not None:
                self.fail("first lease holder exited early")
            time.sleep(0.02)
        start = time.monotonic()
        with exclusive_workspace_lease():
            elapsed = time.monotonic() - start
        self.assertGreaterEqual(elapsed, 0.25)
        self.assertEqual(first.wait(timeout=2), 0)

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires /proc and Linux cgroup v2")
    def test_active_supervisor_cgroup_blocks_other_mapper(self):
        home = self.root / "fake-home"
        workspace = home / "CGRA-Research"
        (workspace / "logs").mkdir(parents=True)
        marker = workspace / "results/overnight/.active_dispatch.json"
        marker.parent.mkdir(parents=True)
        relative = next(line.split(":", 2)[2] for line in Path("/proc/self/cgroup").read_text().splitlines()
                        if line.startswith("0::"))
        group = Path("/sys/fs/cgroup") / relative.lstrip("/")
        marker.write_text(json.dumps({"status": "ACTIVE", "cgroup_path": str(group)}))
        with patch.object(Path, "home", return_value=home):
            with self.assertRaisesRegex(ProvenanceError, "orphaned dispatch still has active processes"):
                with exclusive_workspace_lease():
                    pass

    def test_drained_orphan_marker_is_preserved_as_checkpoint(self):
        home = self.root / "fake-home"
        workspace = home / "CGRA-Research"
        (workspace / "logs").mkdir(parents=True)
        marker = workspace / "results/overnight/.active_dispatch.json"
        marker.parent.mkdir(parents=True)
        marker.write_text(json.dumps({"status": "ACTIVE", "cgroup_path":
                                      "/sys/fs/cgroup/cgra-benchmarks/nonexistent"}))
        with patch.object(Path, "home", return_value=home):
            with exclusive_workspace_lease():
                pass
        self.assertEqual(json.loads(marker.read_text())["status"], "ORPHAN_DRAINED")

    def test_cgroup_population_marker_requires_explicit_zero_or_one(self):
        self.assertEqual(cgroup_populated_state("populated 0\nfrozen 0\n"), "0")
        self.assertEqual(cgroup_populated_state("populated 1\nfrozen 0\n"), "1")
        for contents in ("frozen 0\n", "populated unknown\nfrozen 0\n"):
            with self.assertRaisesRegex(ProvenanceError, "valid populated field"):
                cgroup_populated_state(contents)

    def test_noncanonical_active_cgroup_path_is_rejected(self):
        home = self.root / "fake-home"
        workspace = home / "CGRA-Research"
        (workspace / "logs").mkdir(parents=True)
        marker = workspace / "results/overnight/.active_dispatch.json"
        marker.parent.mkdir(parents=True)
        marker.write_text(json.dumps({"status": "ACTIVE", "cgroup_path":
                                      "/sys/fs/cgroup/../cgroup/nonexistent"}))
        with patch.object(Path, "home", return_value=home):
            with self.assertRaisesRegex(ProvenanceError, "not canonical"):
                with exclusive_workspace_lease():
                    pass


if __name__ == "__main__":
    if sys.platform != "linux" or socket.gethostname().split(".")[0] != "cgra":
        raise SystemExit("Run adversarial tests only on VM cgra")
    unittest.main()

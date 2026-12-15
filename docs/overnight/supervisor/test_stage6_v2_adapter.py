"""End-to-end, oracle, and release-pipeline tests for Stage 6 V2 adapter and row drafter."""

from datetime import datetime, timezone
from itertools import product
import json
from pathlib import Path
import site
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SUPERVISOR_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUPERVISOR_DIR.parents[2]
ORACLE_ROOT = REPO_ROOT / "docs/overnight/independent_review/remediation"
PROVENANCE_CSV = REPO_ROOT / "docs/stage6/20261214t180608z/raw/graph_provenance.csv"

sys.path.insert(0, str(SUPERVISOR_DIR))
sys.path.insert(0, str(REPO_ROOT))

from assemble_stage6_release import seal
from draft_stage6_rows import BASELINE_REVISION, ORIGINAL_REVISION, pin_mapper, revision
from draft_stage6_v2_rows import (
    V2_ABLATION_VARIANTS, V2_ALL_VARIANTS, V2_CORE_VARIANTS, bind_rows, make_rows, parse_variants,
)
from stage6_inputs import ARCHITECTURE, BENCHMARKS, ROLES
from stage6_v2_adapter import V2_VARIANTS, solve_problem
from supervisor import GATES, STAGE6_SCOPE, atomic_json, sha256, validate_argv_paths, validate_invocation

from src.cgra_fixed_ii_verified import sufficient_horizon
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, register_allocation


BIT_COUNT1_FILES = {
    "nodes": (
        "0 phi 4 31 -1 40\n"
        "1 phi 2 17 -1 40\n"
        "2 add 1 18 -1 1\n"
        "3 add 0 19 -1 1\n"
        "4 and 3 0 -1 11\n"
        "5 beq 4 20 -1 24\n"
    ),
    "edges": (
        "0 4 0 1\n"
        "0 3 0 1\n"
        "1 2 0 1\n"
        "2 1 1 1\n"
        "3 4 0 1\n"
        "4 5 0 1\n"
        "4 0 1 1\n"
    ),
    "constants": (
        "17 1 0 1\n"
        "18 2 1 1\n"
        "19 3 -1 1\n"
    ),
    "liveinnodes": "20\n31\n",
    "liveoutnodes": "42\n",
    "livein_edges": "20 5 0 1\n31 0 0 1\n",
    "liveout_edges": "2 42 0 1\n",
}


def _dependency_roots():
    roots = [Path(p) for p in site.getsitepackages() if Path(p).is_dir()]
    if not roots:
        import pysat
        roots = [Path(pysat.__file__).resolve().parents[1]]
    return [p.resolve() for p in roots]


def _brute_force_min_ii(nodes, edges, connections, max_ii, *, registers=None):
    """Independent brute-force absolute-time oracle over [1..max_ii]."""
    pes = sorted(connections)
    for ii in range(1, max_ii + 1):
        horizon = sufficient_horizon(nodes, edges, ii)
        coords = list(product(pes, range(horizon)))
        for combo in product(coords, repeat=len(nodes)):
            mapping = dict(zip(nodes, combo))
            valid, _ = validate_mapping(nodes, edges, connections, ii, mapping)
            if not valid:
                continue
            if registers is None:
                return ii
            ra = register_allocation(
                mapping, edges, ii, registers,
                nodes=nodes, connections=connections, iteration_convention="absolute",
            )
            if ra.get("status") == STATUS_PROVEN_FEASIBLE and ra.get("proven_feasible") is True:
                return ii
    return None


class Stage6V2AdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = TemporaryDirectory()
        cls.work = Path(cls._tmpdir.name)
        cls.baseline_src = cls.work / "baseline_v1"
        pin_mapper(REPO_ROOT, BASELINE_REVISION, cls.baseline_src)
        cls.arch_path = cls.work / "architecture.json"
        cls.arch_path.write_text(json.dumps(ARCHITECTURE))
        cls.bm_dir = cls.work / "BitCount"
        cls.bm_dir.mkdir()
        for role, content in BIT_COUNT1_FILES.items():
            (cls.bm_dir / f"bit_count1_{role}").write_text(content)
        cls.dep_roots = _dependency_roots()

    @classmethod
    def tearDownClass(cls):
        cls._tmpdir.cleanup()

    def _run_adapter_and_validator(self, variant, model, *, registers=None, max_ii=6, ra_timeout=10.0):
        trial_dir = self.work / f"run-{variant}-{model}-r{registers or 0}"
        trial_dir.mkdir(exist_ok=True)
        mapper_root = self.baseline_src if variant == "v1" else REPO_ROOT
        role_args = [
            part for role in ROLES
            for part in ("--" + role.replace("_", "-"), str(self.bm_dir / f"bit_count1_{role}"))
        ]
        shared = [
            "--architecture", str(self.arch_path),
            "--oracle-root", str(ORACLE_ROOT),
            "--model", model,
            "--max-ii", str(max_ii),
            *role_args,
        ]
        if registers is not None:
            shared.extend(("--registers", str(registers)))

        adapter_argv = [
            sys.executable, "-I", "-S", "-B", str(SUPERVISOR_DIR / "stage6_v2_adapter.py"),
            *shared,
            "--mapper-root", str(mapper_root),
            "--trial-id", f"test-{variant}-{model}",
            "--variant", variant,
        ]
        for dep in self.dep_roots:
            adapter_argv.extend(("--dependency-root", str(dep)))
        if registers is not None:
            adapter_argv.extend(("--ra-timeout", str(ra_timeout)))

        proc = subprocess.run(adapter_argv, cwd=trial_dir, capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, f"{variant} {model} failed:\n{proc.stderr}")

        result = json.loads((trial_dir / "adapter-result.json").read_text())
        self.assertEqual(result["status"], "MAPPED", result)
        self.assertEqual(result["ii"], 3, result)
        self.assertEqual(result["variant"], variant)
        self.assertEqual(result["model"], model)
        self.assertTrue(result["per_ii"])
        for entry in result["per_ii"]:
            for key in ("ii", "horizon", "sat", "solve_s", "ra_s", "mappings_blocked"):
                self.assertIn(key, entry)
            if variant not in ("v1", "c03_d12") or model == "a0":
                for key in ("primary_variables", "solver_variables", "total_clauses",
                            "total_literals", "encode_s"):
                    self.assertIn(key, entry)
            if variant in ("s2_only", "v2_all", "v2_cd19"):
                self.assertIn("occ_vars", entry)

        witness_path = trial_dir / "placement-witness.json"
        self.assertTrue(witness_path.is_file())
        val_argv = [
            sys.executable, "-I", "-S", "-B", str(SUPERVISOR_DIR / "stage6_validator.py"),
            *shared, "--witness", str(witness_path),
        ]
        val_proc = subprocess.run(val_argv, cwd=trial_dir, capture_output=True, text=True, check=False)
        self.assertEqual(val_proc.returncode, 0, f"validator failed:\n{val_proc.stderr}")
        verdict = json.loads(val_proc.stdout)
        expected_status = "VALID_PRE_RA_WITNESS" if model == "a0" else "VALID_M_ABSTRACT_RA_WITNESS"
        self.assertEqual(verdict["status"], expected_status)
        self.assertEqual(verdict["ii"], 3)
        return result, verdict

    def test_adapter_has_no_shebang(self):
        self.assertNotEqual((SUPERVISOR_DIR / "stage6_v2_adapter.py").read_bytes()[:2], b"#!")

    def test_tiny_graph_oracle_parity_all_variants(self):
        # 2-PE graph where A0 has min II=2, while R=0 on A1 forces II=3 or II_LIMIT under tight cap.
        tiny_cases = [
            (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)], {0: {1}, 1: {0}}, 4, None),
            (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)], {0: {1}, 1: {0}}, 4, 0),
            (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)], {0: {1}, 1: {0}}, 4, 1),
            (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("C", "A", 1)], {0: set()}, 2, None),
        ]
        for nodes, edges, links, max_ii, regs in tiny_cases:
            oracle_ii = _brute_force_min_ii(nodes, edges, links, max_ii, registers=regs)
            model = "a0" if regs is None else "a1"
            problem = SimpleNamespace(nodes=list(nodes), edges=list(edges), neighbors=links)
            # Test all candidate V2 variants (c03_d12, s1_only, s2_only, v2_all, v2_cegar, v2_cd19).
            for variant in V2_VARIANTS:
                if variant == "v1":
                    continue
                args = SimpleNamespace(
                    variant=variant, model=model, registers=regs, max_ii=max_ii,
                    ra_timeout=5.0 if regs is not None else None,
                )
                with self.subTest(variant=variant, model=model, regs=regs, max_ii=max_ii):
                    report, witness = solve_problem(problem, args)
                    if oracle_ii is None:
                        self.assertEqual(report["status"], "II_LIMIT", report)
                        self.assertIsNone(witness)
                    else:
                        self.assertEqual(report["status"], "MAPPED", report)
                        self.assertEqual(report["ii"], oracle_ii)
                        self.assertEqual(witness["ii"], oracle_ii)
                        mapping = {slot["node"]: (slot["pe"], slot["time"]) for slot in witness["placements"]}
                        valid, reasons = validate_mapping(nodes, edges, links, oracle_ii, mapping)
                        self.assertTrue(valid, reasons)

    def test_all_seven_variants_bit_count1_a0_and_a1_end_to_end(self):
        for variant in V2_VARIANTS:
            for model, regs in (("a0", None), ("a1", 4)):
                with self.subTest(variant=variant, model=model, registers=regs):
                    self._run_adapter_and_validator(variant, model, registers=regs, max_ii=6)


class DraftV2RowsAndReleaseTests(unittest.TestCase):
    def test_parse_variants_and_trial_count_formula(self):
        self.assertIsNone(parse_variants(None))
        self.assertEqual(parse_variants(["v1,v2_all", "s1_only"]), ("v1", "v2_all", "s1_only"))
        with self.assertRaises(ValueError):
            parse_variants(["not_a_variant"])

    def test_draft_bind_seal_supervisor_check_only(self):
        with TemporaryDirectory() as tmp:
            bundle = Path(tmp)
            interpreter = bundle / "python-elf-fixture"
            interpreter.write_bytes(b"\x7fELF synthetic python interpreter\n")
            arch = bundle / "architecture.json"
            arch.write_text(json.dumps(ARCHITECTURE))
            deps = bundle / "deps"
            deps.mkdir()
            (deps / "placeholder.py").write_text("# deps root\n")

            orig_path = Path("/tmp/stage6-sat-mapit-original")
            base_path = Path.home() / ".codex/worktrees/stage4/SAT-MapIt-Research"
            if not (orig_path.is_dir() and base_path.is_dir() and PROVENANCE_CSV.is_file()):
                self.skipTest("Requires pinned Original and Stage 4 baseline checkouts on host")

            adapter_rev = revision(REPO_ROOT)
            cand_rev = revision(REPO_ROOT)
            real_check_output = subprocess.check_output

            def fake_check_output(cmd, *a, **kw):
                if (isinstance(cmd, list) and len(cmd) >= 5 and cmd[3] == "show"
                        and cmd[4].startswith(f"{adapter_rev}:docs/overnight/supervisor/")):
                    name = cmd[4].split("/")[-1]
                    return (SUPERVISOR_DIR / name).read_bytes()
                return real_check_output(cmd, *a, **kw)

            # 1. Verify repeats=1 (126 trials) and repeats=2 (198 trials) and --variants subset.
            draft_path = bundle / "draft.json"
            for repeats, expected_count, variants in (
                (2, 18 * (4 * 2 + 3), None),
                (1, 18 * 2, ["v1", "v2_all"]),
            ):
                sub_bundle = bundle / f"sub_{repeats}_{len(variants or [])}"
                sub_bundle.mkdir()
                out = sub_bundle / "draft.json"
                args = SimpleNamespace(
                    python=interpreter, architecture=arch, oracle_root=ORACLE_ROOT,
                    baseline_root=base_path, candidate_root=REPO_ROOT,
                    candidate_revision=cand_rev, adapter_revision=adapter_rev,
                    original_root=orig_path, provenance=PROVENANCE_CSV,
                    dependency_root=[deps], output=out,
                    timeout=120, validator_timeout=15, ra_timeout=10.0,
                    cap=10, repeats=repeats, order_seed=20261215, variants=variants,
                )
                with patch("draft_stage6_v2_rows.subprocess.check_output", side_effect=fake_check_output):
                    rows = make_rows(args)
                self.assertEqual(len(rows), expected_count)
                self.assertEqual(len({r["trial_id"] for r in rows}), expected_count)

            # 2. Full round-1 draft -> bind -> seal -> supervisor CHECK_ONLY pipeline (126 trials).
            draft_args = SimpleNamespace(
                python=interpreter, architecture=arch, oracle_root=ORACLE_ROOT,
                baseline_root=base_path, candidate_root=REPO_ROOT,
                candidate_revision=cand_rev, adapter_revision=adapter_rev,
                original_root=orig_path, provenance=PROVENANCE_CSV,
                dependency_root=[deps], output=draft_path,
                timeout=120, validator_timeout=15, ra_timeout=10.0,
                cap=10, repeats=1, order_seed=20261215, variants=None,
            )
            with patch("draft_stage6_v2_rows.subprocess.check_output", side_effect=fake_check_output):
                trials = make_rows(draft_args)
            self.assertEqual(len(trials), 18 * len(V2_ALL_VARIANTS))

            for row in trials:
                validate_invocation(row, row["verified_files"], row["verified_trees"])
                validate_argv_paths(row["argv"], row["verified_files"], row["verified_trees"])
                if row["candidate_id"] == "v1":
                    self.assertEqual(row["adapter_invocation"]["mapper_revision"], BASELINE_REVISION)
                else:
                    self.assertEqual(row["adapter_invocation"]["mapper_revision"], cand_rev)

            atomic_json(draft_path, {
                "status": "DRAFT_NO_APPROVAL", "trials": trials,
                "runner_revision": adapter_rev,
                "runner_sha256": sha256(SUPERVISOR_DIR / "supervisor.py"),
            })

            row_review = bundle / "row_review.json"
            atomic_json(row_review, {
                "scope": "STAGE6_ROW_COMPARABILITY", "decision": "APPROVED",
                "rows_sha256": sha256(draft_path),
                "reviewer": "independent reviewer", "review_id": "v2-row-review-01",
            })
            plan_path = bundle / "plan.json"
            now = datetime.now(timezone.utc)
            end = now.replace(microsecond=0)
            from datetime import timedelta
            start_iso = (end - timedelta(minutes=5)).isoformat()
            end_iso = (end + timedelta(minutes=120)).isoformat()
            bind_rows(draft_path, row_review, plan_path, SimpleNamespace(
                start=start_iso, end=end_iso, author="candidate author", cpu=0,
            ))

            evidence = bundle / "review_evidence.log"
            evidence.write_text("stage6 v2 test evidence\n")
            certs = bundle / "reviews"
            certs.mkdir()
            plan_sha = sha256(plan_path)
            for gate in GATES:
                cert = {
                    "schema_version": 1, "scope": STAGE6_SCOPE, "gate": gate,
                    "plan_sha256": plan_sha, "decision": "APPROVED",
                    "reviewer": "independent reviewer",
                    "artifacts": [{"path": evidence.name, "sha256": sha256(evidence)}],
                }
                if gate in {"G2", "G4"}:
                    cert.update(score=96, high=0, critical=0)
                atomic_json(certs / f"{gate}.json", cert)

            release_path = bundle / "release.json"
            release_sha = seal(plan_path, certs, release_path, now=end)

            check_proc = subprocess.run(
                [sys.executable, str(SUPERVISOR_DIR / "supervisor.py"),
                 str(release_path), "--release-sha256", release_sha],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(check_proc.returncode, 0, check_proc.stderr)
            verdict = json.loads(check_proc.stdout)
            self.assertEqual(verdict["status"], "CHECK_ONLY")
            self.assertEqual(verdict["trials"], 126)

    def test_p2_1_v2_cegar_a0_unresolved_does_not_advance_lb(self):
        import stage6_v2_adapter as adapter

        nodes = ("n0",)
        edges = ()
        links = {0: set()}
        with patch(
            "src.cgra_encoding_stage6.solve_lazy_c3_cegar",
            return_value=(None, None, {"next_var": 2, "clauses": 1, "literals": 1, "solve_s": 0.01}),
        ):
            report, witness = adapter._solve_v2_family(
                nodes, edges, links, "a0", 0, max_ii=3, ra_timeout=5.0, variant="v2_cegar",
            )
        self.assertIsNone(witness)
        self.assertEqual(report["status"], "UNKNOWN")
        self.assertEqual(report["failure_reason"], "SAT_UNRESOLVED")
        self.assertEqual(report["examined_ii"], [1])
        self.assertEqual(report["lb"], 1)


if __name__ == "__main__":
    unittest.main()

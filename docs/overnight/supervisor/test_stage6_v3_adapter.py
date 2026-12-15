"""V3 adapter end-to-end: adapter -> witness file -> independent stage6_validator (same as V2)."""
import json, subprocess, sys, unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SUP = Path(__file__).resolve().parent
REPO = SUP.parents[2]
ORACLE = REPO / "docs/overnight/independent_review/remediation"
sys.path.insert(0, str(SUP)); sys.path.insert(0, str(REPO))
from stage6_inputs import ARCHITECTURE, ROLES
from stage6_v3_adapter import V3_VARIANTS
from test_stage6_v2_adapter import BIT_COUNT1_FILES, _dependency_roots


class V3AdapterEndToEnd(unittest.TestCase):
    def test_all_v3_variants_pass_independent_validator(self):
        deps = [a for r in _dependency_roots() for a in ("--dependency-root", str(r))]
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "arch.json").write_text(json.dumps(ARCHITECTURE))
            bm = work / "BitCount"; bm.mkdir()
            for role, content in BIT_COUNT1_FILES.items():
                (bm / f"bit_count1_{role}").write_text(content)
            roles = [p for r in ROLES for p in ("--" + r.replace("_", "-"), str(bm / f"bit_count1_{r}"))]
            for variant in V3_VARIANTS:
                for model, regs in (("a0", None), ("a1", 4)):
                    with self.subTest(variant=variant, model=model):
                        d = work / f"{variant}-{model}"; d.mkdir()
                        common = ["--architecture", str(work / "arch.json"), "--oracle-root", str(ORACLE),
                                  "--model", model, "--max-ii", "6", *roles]
                        if regs: common += ["--registers", str(regs)]
                        extra = ["--ra-timeout", "10"] if regs else []
                        subprocess.run([sys.executable, "-B", str(SUP / "stage6_v3_adapter.py"), *common,
                                        "--mapper-root", str(REPO), *deps, "--trial-id", "t", "--variant", variant,
                                        *extra], cwd=d, check=True, capture_output=True, text=True)
                        rep = json.loads((d / "adapter-result.json").read_text())
                        self.assertEqual(rep["status"], "MAPPED", rep)
                        self.assertEqual(rep["measurement_scope"], "input_load_to_adapter_output")
                        out = subprocess.run([sys.executable, "-B", str(SUP / "stage6_validator.py"), *common,
                                              "--witness", str(d / "placement-witness.json")],
                                             check=True, capture_output=True, text=True).stdout
                        res = json.loads(out)
                        self.assertEqual(res["status"], "VALID_M_ABSTRACT_RA_WITNESS" if regs else "VALID_PRE_RA_WITNESS")
                        self.assertEqual(res["ii"], rep["ii"])
                        self.assertEqual(rep["runtime_feature_trace"]["policy_override"], V3_VARIANTS[variant])

    def test_timeout_and_unknown_propagate_without_becoming_unsat(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from stage6_v3_adapter import solve_problem_v3
        problem = SimpleNamespace(nodes=["A", "B"], edges=[("A", "B", 0)], neighbors={0: {1}, 1: {0}})
        for status_in, status_out in (("TIMEOUT", "TIMEOUT"), ("UNKNOWN", "UNKNOWN")):
            args = SimpleNamespace(variant="v3_adaptive", model="a1", registers=4, max_ii=4, ra_timeout=1.0)
            with patch("src.cgra_v3_research.solve_v3_adaptive_min_ii", return_value={"status": status_in, "certified_lb": 2, "runtime_feature_trace": {}}):
                rep, wit = solve_problem_v3(problem, args)
                self.assertEqual(rep["status"], status_out)
                self.assertIsNone(wit)


if __name__ == "__main__":
    unittest.main()

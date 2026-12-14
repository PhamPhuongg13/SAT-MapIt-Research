"""Offline checks for Original (4c2b0945) vs Research Stage 4 full-RA contract."""

from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from check_ra_witness import ROLES, check_ra_witness, load_ra_problem
import map_original_ra

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[2]
LITE = Path(os.environ.get("SAT_MAPIT_LITE_DIR", RESEARCH.parent / "upstream-lite"))


@contextmanager
def chdir(path):
    previous = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


class OriginalRAContractTests(unittest.TestCase):
    def test_all_42_legacy_artifacts_and_scope_checks(self):
        contract = json.loads((HERE / "original_ra_candidate.json").read_text())
        arch = HERE / contract["architecture"]["file"]
        rev = "65f042e4f1e8cf488b366cbc58a5daeea9a308f4"
        with tempfile.TemporaryDirectory() as tmp:
            for row in contract["rows"]:
                files = {}
                for role in ROLES:
                    art = row["artifacts"][role]
                    raw = subprocess.check_output(
                        ["git", "-C", str(LITE), "show", f"{rev}:{art['path']}"]
                    )
                    p = Path(tmp) / f"{row['id']}_{role}"
                    p.write_bytes(raw)
                    files[role] = p
                with self.subTest(row=row["id"]):
                    problem = load_ra_problem(contract, row["id"], arch, files)
                    self.assertEqual(len(problem[0]), row["artifacts"]["nodes"]["records"])
                    self.assertEqual(len(problem[1]), row["artifacts"]["edges"]["records"])
            mutated = dict(contract, runtime_comparable=True)
            with self.assertRaisesRegex(ValueError, "runtime_comparable"):
                load_ra_problem(mutated, "bit-count1", arch, files)

    def test_check_ra_witness_for_original_and_research(self):
        torus = {i: {((i // 4 + dr) % 4) * 4 + (i % 4 + dc) % 4
                     for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))} for i in range(16)}
        problem = ([0, 1], [(0, 1, 0)], torus)
        orig_w = {
            "ii": 2, "register_count": 4,
            "placements": [{"node": 0, "pe": 0, "cycle": 0, "time": 0},
                           {"node": 1, "pe": 1, "cycle": 1, "time": 1}],
            "register_allocation_returned": True,
            "assembly_returned": True,
            "instructions": [
                {"node": 0, "pe": 0, "cycle": 0, "registers": [0, -1, -1, -1]},
                {"node": 1, "pe": 1, "cycle": 1, "registers": [-1, "RCL", -1, -1]},
            ],
        }
        with patch.object(sys, "path", sys.path.copy()):
            res = check_ra_witness(problem, orig_w, 50, 4, "original", RESEARCH)
        self.assertEqual(res, {"status": "VALID_PRE_RA_WITNESS", "ra_scope": "original_partial_ra_and_assembly", "ii": 2})

        bad_reg = deepcopy(orig_w)
        bad_reg["instructions"][0]["registers"][0] = 4  # out of range for R=4
        with patch.object(sys, "path", sys.path.copy()), self.assertRaisesRegex(ValueError, "out of range"):
            check_ra_witness(problem, bad_reg, 50, 4, "original", RESEARCH)

        no_asm = deepcopy(orig_w)
        no_asm["assembly_returned"] = False
        with patch.object(sys, "path", sys.path.copy()), self.assertRaisesRegex(ValueError, "assembly"):
            check_ra_witness(problem, no_asm, 50, 4, "original", RESEARCH)

        # Research Stage 4 RA roundtrip (mocking pysat only during import of register_allocator_verified if needed)
        horizon = 2
        res_w = {
            "ii": 2, "register_count": 4, "horizon": horizon,
            "placements": [{"node": 0, "pe": 0, "cycle": 0, "time": 0},
                           {"node": 1, "pe": 1, "cycle": 1, "time": 1}],
            "folded_mapping": {"0": [0, 0, 0], "1": [1, 1, 0]},
        }
        fake_ra = Mock(
            STATUS_PROVEN_FEASIBLE="PROVEN_FEASIBLE",
            register_allocation=Mock(return_value={"model": "M_abstract", "status": "PROVEN_FEASIBLE", "proven_feasible": True}),
        )
        with patch.dict(sys.modules, {"src.register_allocator_verified": fake_ra}), \
             patch.object(sys, "path", sys.path.copy()):
            res2 = check_ra_witness(problem, res_w, 50, 4, "research-stage4-ra", RESEARCH)
        self.assertEqual(res2, {"status": "VALID_PRE_RA_WITNESS", "ra_scope": "M_abstract_full_ra_proven_feasible", "ii": 2})

    def test_original_ra_fail_closed_when_generate_mapping_exits(self):
        dfg = Mock()
        mapper = Mock(II=2, schedule={0: [0]}, kernel={0: {0: 0}})
        mapper.getKernel.return_value = mapper.kernel
        mapper.generateMapping.side_effect = SystemExit(0)
        parser = Mock(getDFG=Mock(return_value=dfg))
        fake_main = Mock(Mapper=Mock(return_value=mapper), Parser=Mock(return_value=parser),
                         generateInstructions=Mock(return_value={0: []}))
        file_map = {r: Path(f"f_{r}") for r in ROLES}
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp), \
             patch.dict(sys.modules, {"main": fake_main}), \
             patch.object(sys, "path", sys.path.copy()):
            with self.assertRaises(SystemExit):
                map_original_ra.original_ra_mapping(Path("orig"), file_map, 4, "bit-count1", "t1")
            report = json.loads(Path("adapter-result.json").read_text())
            self.assertEqual(report["status"], "UNKNOWN")
            self.assertIn("RegisterAllocator", report["reason"])
            self.assertFalse(Path("placement-witness.json").exists())


if __name__ == "__main__":
    unittest.main()

"""Offline checks against Lite git blobs and archived smoke witnesses."""

from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from check_contract import check_witness, load_problem
import map_candidate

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


class ContractTests(unittest.TestCase):
    def test_inputs_and_archived_witness(self):
        contract = json.loads((HERE / "candidate.json").read_text())
        arch = HERE / contract["architecture"]["file"]
        rev = contract["author"]["revision"]
        problems = {}
        with tempfile.TemporaryDirectory() as tmp:
            for row in contract["rows"]:
                files = {}
                for role, artifact in row["artifacts"].items():
                    raw = subprocess.check_output(
                        ["git", "-C", str(LITE), "show", f"{rev}:{artifact['path']}"]
                    )
                    files[role] = Path(tmp) / role
                    files[role].write_bytes(raw)
                with self.subTest(row=row["id"]):
                    problems[row["id"]] = load_problem(
                        contract, row["id"], arch, files["nodes"], files["edges"]
                    )
                    self.check_lite_input(files["edges"], problems[row["id"]])
            files["edges"].write_bytes(b"0 1 0 2\n")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                load_problem(contract, row["id"], arch, files["nodes"], files["edges"])

        contract_v2 = json.loads((HERE / "candidate_v2.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            for row in contract_v2["rows"]:
                files = {}
                for role, artifact in row["artifacts"].items():
                    raw = subprocess.check_output(
                        ["git", "-C", str(LITE), "show", f"{rev}:{artifact['path']}"]
                    )
                    files[role] = Path(tmp) / role
                    files[role].write_bytes(raw)
                with self.subTest(v2_row=row["id"]):
                    prob = load_problem(contract_v2, row["id"], arch, files["nodes"], files["edges"])
                    self.check_lite_input(files["edges"], prob)

        logs = RESEARCH / "docs/cgra_environment_setup/logs/remediation/final"
        archives = sorted(logs.glob("review-lite.*/validation.json"))
        self.assertEqual(len(archives), 2)
        problem = problems[contract["first_pilot_row"]]
        for path in archives:
            with self.subTest(witness=path.parent.name):
                archived = json.loads(path.read_text())
                self.assertEqual(check_witness(problem, archived, 50, RESEARCH)["ii"], 2)

                duplicate = deepcopy(archived)
                duplicate["placements"].append(duplicate["placements"][0])
                with self.assertRaisesRegex(ValueError, "duplicate witness node"):
                    check_witness(problem, duplicate, 50, RESEARCH)

                illegal = deepcopy(archived)
                illegal["placements"][0]["pe"] = 16
                with self.assertRaisesRegex(ValueError, "unknown_pe"):
                    check_witness(problem, illegal, 50, RESEARCH)


    def check_lite_input(self, edge_file, problem):
        # A fresh interpreter exercises only the pinned parser, with its class-level graph state.
        command = """
import json
import sys
sys.path.insert(0, sys.argv[1])
from Parser import Parser

parser = Parser()
parser.parseEdgeFile(sys.argv[2])
graph = parser.getDFG()
print(json.dumps([[node.id for node in graph.nodes],
                  [[e.source.id, e.destination.id, e.distance, e.latency] for e in graph.edges]]))
"""
        raw = subprocess.check_output(
            ["git", "-C", str(LITE), "rev-parse", "HEAD"], text=True
        )
        self.assertEqual(raw.strip(), "65f042e4f1e8cf488b366cbc58a5daeea9a308f4")
        subprocess.run(["git", "-C", str(LITE), "diff", "--quiet", "HEAD", "--", "Mapper"],
                       check=True)
        parsed = subprocess.check_output(
            ["python3", "-I", "-S", "-B", "-c", command, str(LITE.resolve() / "Mapper"),
             str(edge_file)], text=True
        )
        nodes, edges = json.loads(parsed)
        self.assertEqual(nodes, problem[0])
        self.assertEqual(edges, [[*edge, 1] for edge in problem[1]])


class WitnessTests(unittest.TestCase):
    def test_invalid_witnesses_raise_value_error(self):
        problem = ([1, 2], [(1, 2, 0)], {0: {1}, 1: {0}})
        source = {"node": 1, "pe": 0, "cycle": 0, "time": 0}
        destination = {"node": 2, "pe": 1, "cycle": 1, "time": 1}
        valid = {"ii": 2, "placements": [source, destination]}
        with patch.object(sys, "path", sys.path.copy()):
            self.assertEqual(check_witness(problem, valid, 50, RESEARCH),
                             {"status": "VALID_PRE_RA_WITNESS", "ii": 2})
            for invalid, reason in (
                (dict(valid, placements=[dict(source, time=-2), destination]), "absolute time"),
                (dict(valid, placements=[dict(source, cycle=1), destination]), "invalid cycle"),
                (dict(valid, placements=[dict(source, pe=False), destination]), "must be integers"),
                (dict(valid, ii=True), "outside the accepted range"),
                (dict(valid, ii=0), "outside the accepted range"),
                (dict(valid, ii=51), "outside the accepted range"),
                (dict(valid, placements=[source]), "missing"),
                (dict(valid, placements=[source, dict(destination, time=3)]), "timing"),
                ([], "witness must be an object"),
                ({}, "outside the accepted range"),
                ({"ii": 2}, "placements must be a list"),
                (dict(valid, placements={}), "placements must be a list"),
                (dict(valid, placements=[0]), "witness slot must contain"),
                (dict(valid, placements=[{"node": 1, "pe": 0, "cycle": 0}]), "witness slot must contain"),
            ):
                with self.subTest(witness=invalid), self.assertRaisesRegex(ValueError, reason):
                    check_witness(problem, invalid, 50, RESEARCH)

    def test_unknown_row_raises_value_error_before_reading_inputs(self):
        base = {
            "cohort": "INDEPENDENT_EVALUATION",
            "paper_input_verified": False,
            "date_eligibility": "BLOCKED",
            "pathseeker_eligibility": "BLOCKED",
            "runtime_comparable": False,
            "reviewable_metric": "validated achieved II on dual-success pairs",
            "rows": [{"id": "known"}],
        }
        with self.assertRaisesRegex(ValueError, "unknown or ambiguous row_id: unknown"):
            load_problem(base, "unknown", None, None, None)
        for field, bad_val in (
            ("cohort", "DATE_INPUT_RESEARCH_VM"),
            ("paper_input_verified", True),
            ("date_eligibility", "ELIGIBLE"),
            ("pathseeker_eligibility", "ELIGIBLE"),
            ("runtime_comparable", True),
            ("reviewable_metric", "runtime"),
        ):
            mutated = dict(base, **{field: bad_val})
            with self.subTest(field=field), self.assertRaises(ValueError):
                load_problem(mutated, "known", None, None, None)


class AdapterTests(unittest.TestCase):
    def test_lite_mapping_extracts_schedule_and_kernel(self):
        mapper = Mock(II=2, schedule={3: [7]}, kernel={1: {4: 7}})
        mapper_type = Mock(return_value=mapper)
        parser = Mock()
        modules = {"Mapper": Mock(Mapper=mapper_type), "Parser": Mock(Parser=Mock(return_value=parser))}
        edges = Path("input.edges")
        with patch.dict(sys.modules, modules), patch.object(sys, "path", sys.path.copy()):
            witness = map_candidate.lite_mapping(Path("lite"), edges, "row")
        parser.parseEdgeFile.assert_called_once_with(str(edges))
        mapper_type.assert_called_once_with(4, 4, parser.getDFG.return_value, "row")
        mapper.findMapping.assert_called_once_with({})
        self.assertEqual(witness, {"ii": 2, "placements": [{"node": 7, "pe": 4, "cycle": 1, "time": 3}]})

    def test_research_mapping_stops_at_first_sat_and_reports_exhaustion(self):
        problem = ([7], [], {4: set()})
        solve = Mock(side_effect=[{"sat": False}, {"sat": True, "mapping": {7: (4, 3)}}])
        modules = {"src.cgra_fixed_ii_verified": Mock(solve_fixed_ii=solve)}
        with patch.dict(sys.modules, modules), patch.object(sys, "path", sys.path.copy()):
            witness = map_candidate.research_mapping(Path("research"), problem, 3, "solver")
            self.assertEqual(witness, {"ii": 2, "placements": [{"node": 7, "pe": 4, "cycle": 1, "time": 3}]})
            self.assertEqual(solve.call_args_list, [call(*problem, ii, solver_name="solver") for ii in (1, 2)])
            solve.reset_mock(side_effect=True)
            solve.return_value = {"sat": False}
            self.assertIsNone(map_candidate.research_mapping(Path("research"), problem, 2, "solver"))
            self.assertEqual(solve.call_args_list, [call(*problem, ii, solver_name="solver") for ii in (1, 2)])

    def test_research_stage4_mapping_starts_at_mii_and_returns_metrics(self):
        problem = ([7], [], {4: set()})
        solver_instance = Mock()
        solver_instance.solve.side_effect = [False, True]
        solver_instance.get_model.return_value = [1]
        solver_cm = Mock(__enter__=Mock(return_value=solver_instance), __exit__=Mock(return_value=False))
        modules = {
            "pysat.solvers": Mock(Solver=Mock(return_value=solver_cm)),
            "src.cgra_min_ii_verified": Mock(
                compute_mii=Mock(return_value=2),
                get_selected_literals=Mock(return_value=[1]),
            ),
            "src.minimum_ii_domain": Mock(
                offset_time_domains=Mock(return_value=({7: (0, 2)}, 2)),
                build_offset_problem=Mock(return_value={"var_info": {1: (7, 4, 0, 0)}, "clauses": [[1]]}),
            ),
            "src.cgra_fixed_ii_verified": Mock(decode_mapping=Mock(return_value={7: (4, 3)})),
        }
        with patch.dict(sys.modules, modules), patch.object(sys, "path", sys.path.copy()):
            witness, metrics = map_candidate.research_stage4_mapping(Path("research"), problem, 5, "g3")
        self.assertEqual(witness, {"ii": 3, "placements": [{"node": 7, "pe": 4, "cycle": 0, "time": 3}]})
        self.assertEqual(metrics["mii"], 2)
        self.assertEqual(metrics["placement_vars"], 1)
        self.assertEqual(metrics["sat_calls"], 2)
        self.assertEqual(metrics["unsat_calls"], 1)
        self.assertEqual(metrics["examined_ii"], [2, 3])

    def test_research_stage4_zero_distance_cycle_and_real_domain_roundtrip(self):
        torus = {i: {((i // 4 + dr) % 4) * 4 + (i % 4 + dc) % 4
                     for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))} for i in range(16)}
        cyclic = ([0, 1], [(0, 1, 0), (1, 0, 0)], torus)
        fake_pysat = Mock()
        fake_pysolvers = Mock(error=RuntimeError)
        with patch.dict(sys.modules, {"pysat": fake_pysat, "pysat.solvers": fake_pysat, "pysolvers": fake_pysolvers}), \
             patch.object(sys, "path", sys.path.copy()):
            witness, metrics = map_candidate.research_stage4_mapping(RESEARCH, cyclic, 5, "g3")
        self.assertIsNone(witness)
        self.assertEqual(metrics["status"], "PROVEN_INFEASIBLE")
        self.assertEqual(metrics["proof_scope"], "M_abstract_zero_distance_cycle")

        # Real Stage 4 domain + encoder + decoder with an UNKNOWN solver response
        unknown_solver = Mock()
        unknown_solver.solve.return_value = None
        unknown_cm = Mock(__enter__=Mock(return_value=unknown_solver), __exit__=Mock(return_value=False))
        with patch.dict(sys.modules, {"pysat": Mock(), "pysat.solvers": Mock(Solver=Mock(return_value=unknown_cm)),
                                      "pysolvers": fake_pysolvers}), \
             patch.object(sys, "path", sys.path.copy()):
            witness_u, metrics_u = map_candidate.research_stage4_mapping(
                RESEARCH, ([0, 1], [(0, 1, 0)], torus), 3, "g3"
            )
        self.assertIsNone(witness_u)
        self.assertEqual(metrics_u["status"], "UNKNOWN")
        self.assertEqual(metrics_u["examined_ii"], [1])
        self.assertGreater(metrics_u["placement_vars"], 0)
        self.assertGreater(metrics_u["clauses"], 0)

        # Real Stage 4 encoder + decoder + check_witness end-to-end on a 2-node chain
        from itertools import product
        with patch.object(sys, "path", [str(RESEARCH), *sys.path]):
            from src.minimum_ii_domain import build_offset_problem, offset_time_domains
        links = {0: {1}, 1: {0}}
        nodes_2, edges_2 = [0, 1], [(0, 1, 0)]
        domains, horizon = offset_time_domains(nodes_2, edges_2, 1)
        encoded = build_offset_problem(nodes_2, edges_2, links, 1, domains, horizon)
        nvars = max(abs(lit) for c in encoded["clauses"] for lit in c)
        sat_model = next(
            [i for i, b in enumerate(bits, 1) if b]
            for bits in product((False, True), repeat=nvars)
            if all(any(bits[abs(lit) - 1] == (lit > 0) for lit in clause) for clause in encoded["clauses"])
        )
        sat_solver = Mock()
        sat_solver.solve.return_value = True
        sat_solver.get_model.return_value = sat_model
        sat_cm = Mock(__enter__=Mock(return_value=sat_solver), __exit__=Mock(return_value=False))
        with patch.dict(sys.modules, {"pysat": Mock(), "pysat.solvers": Mock(Solver=Mock(return_value=sat_cm)),
                                      "pysolvers": fake_pysolvers}), \
             patch.object(sys, "path", sys.path.copy()):
            witness_ok, metrics_ok = map_candidate.research_stage4_mapping(
                RESEARCH, (nodes_2, edges_2, links), 3, "g3"
            )
            self.assertEqual(check_witness((nodes_2, edges_2, links), witness_ok, 3, RESEARCH),
                             {"status": "VALID_PRE_RA_WITNESS", "ii": 1})
        self.assertEqual(metrics_ok["mii"], 1)
        self.assertEqual(metrics_ok["ub"], 1)

    def test_adapter_cli_writes_json_for_mapping_and_ii_limit(self):
        witness = {"ii": 2, "placements": [{"node": 7, "pe": 4, "cycle": 1, "time": 3}]}
        problem = ([7], [], {4: set()})
        for tool, returned, status, details in (
            ("lite", witness, "MAPPED", {"ii": 2}),
            ("research", witness, "MAPPED", {"ii": 2}),
            ("research", None, "II_LIMIT", {"reason": "Research exhausted the configured II range"}),
            ("lite", dict(witness, ii=51), "II_LIMIT",
             {"reason": "Lite emitted a witness above the acceptance cap", "observed_ii": 51}),
        ):
            argv = ["map_candidate.py", "--candidate", "candidate.json", "--row", "row",
                    "--architecture", "arch.json", "--nodes", "nodes", "--edges", "edges",
                    "--tool", tool, "--mapper-root", "mapper", "--dependency-root", "deps",
                    "--trial-id", "trial"]
            with self.subTest(tool=tool, status=status), tempfile.TemporaryDirectory() as tmp, chdir(tmp), \
                 patch.object(sys, "argv", argv), patch.object(sys, "path", sys.path.copy()), \
                 patch.object(map_candidate, "load_problem", return_value=problem), \
                 patch.object(map_candidate, f"{tool}_mapping", return_value=returned) as mapping:
                Path("candidate.json").write_text(json.dumps({"maximum_accepted_ii": 50,
                                                              "research": {"solver": "solver"}}))
                map_candidate.main()
                self.assertIn("deps", sys.path)
                args = (Path("edges"), "row") if tool == "lite" else (problem, 50, "solver")
                mapping.assert_called_once_with(Path("mapper"), *args)
                report = json.loads(Path("adapter-result.json").read_text())
                self.assertEqual(report, {"status": status, "trial_id": "trial",
                                          "validation": "NOT_EVALUATED", **details})
                placement = Path("placement-witness.json")
                if status == "MAPPED":
                    self.assertEqual(json.loads(placement.read_text()), returned)
                else:
                    self.assertFalse(placement.exists())


if __name__ == "__main__":
    unittest.main()

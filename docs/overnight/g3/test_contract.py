"""Offline checks against Lite git blobs and archived smoke witnesses."""

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from check_contract import check_witness, load_problem

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[2]
LITE = Path(os.environ.get("SAT_MAPIT_LITE_DIR", RESEARCH.parent / "upstream-lite"))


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


if __name__ == "__main__":
    unittest.main()

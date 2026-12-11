"""Reproduce CE-004-B node-order sensitivity from the review description."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from src.cgra_min_ii_verified import solve_minimum_ii


OFFICIAL = "82c30993b087fb1b836f7e5d485bcc6db04b6fe7"
EDGES = [(0, 1, 0), (1, 2, 1), (2, 0, 1)]
DRIVER = """
import json
import sys
from mapper import Mapper
from parser import Parser

parser = Parser()
parser.parseNodeFile(sys.argv[1])
parser.parseEdgeFile(sys.argv[2])
dfg = parser.getDFG()
trace = {
    "parsed_order": [node.id for node in dfg.nodes],
    "parsed_edges": [(e.source.id, e.destination.id, e.distance) for e in dfg.edges],
}
original = dfg.getPathDelay

def observe(scc):
    trace["scc_order"] = [node.id for node in scc]
    trace["path_delay"] = original(scc)
    trace["latencies_after"] = {node.id: node.latency for node in scc}
    return trace["path_delay"]

dfg.getPathDelay = observe
mapper = Mapper(3, 1, 0, dfg, "stage4_closure")
trace["starting_ii"] = mapper.getStartingII()
trace["res_ii"] = mapper.ResII
trace["rec_ii"] = mapper.RecII
print(json.dumps(trace))
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_checkout", type=Path)
    root = parser.parse_args().official_checkout.resolve()
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"],
                                     text=True).strip()
    assert commit == OFFICIAL, commit
    assert not subprocess.check_output(
        ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no", "--", "mapper"],
        text=True,
    ), "Pinned mapper files must be clean"
    print(f"Official checkout {commit}")
    links = {node: {0, 1, 2} - {node} for node in range(3)}
    with TemporaryDirectory() as directory:
        node_file = Path(directory) / "nodes"
        edge_file = Path(directory) / "edges"
        edge_file.write_text("".join(f"{u} {v} {d} 1\n" for u, v, d in EDGES))
        cases = [((0, 1, 2), [2, 1, 0], 3, 3), ((2, 0, 1), [1, 0, 2], 0, 1)]
        for order, scc_order, rec_ii, start in cases:
            node_file.write_text("".join(
                f"{n} instruction {'phi' if n == 0 else 'add'} 0 -1 -1 -1\n" for n in order
            ))
            # Fresh processes isolate the official DFG's mutable class state.
            output = subprocess.check_output(
                [sys.executable, "-c", DRIVER, str(node_file), str(edge_file)],
                cwd=root / "mapper", text=True, timeout=10,
            )
            print(output, end="")
            actual = json.loads(output.splitlines()[-1])
            assert actual["parsed_order"] == list(order)
            assert actual["parsed_edges"] == [list(edge) for edge in EDGES]
            assert actual["scc_order"] == scc_order
            assert actual["path_delay"] == actual["rec_ii"] == rec_ii
            assert actual["res_ii"] == 1
            assert actual["starting_ii"] == start
            verified = solve_minimum_ii(order, EDGES, links, 0, max_II=2)
            assert verified["minimum_ii"] == 2
            print(f"Stage 4 minimum II = 2 for node order {list(order)}")


if __name__ == "__main__":
    main()

"""Offline input and witness checks for the pinned pre-RA G3 cohort."""

import argparse
import hashlib
import json
from pathlib import Path
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned_bytes(path, digest):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == digest, f"SHA-256 mismatch: {path}")
    return raw


def validate_contract_scope(candidate):
    require(isinstance(candidate, dict), "candidate contract must be an object")
    require(candidate.get("cohort") == "INDEPENDENT_EVALUATION",
            "contract cohort must be INDEPENDENT_EVALUATION")
    require(candidate.get("paper_input_verified") is False,
            "paper_input_verified must remain false")
    require(candidate.get("date_eligibility") == "BLOCKED",
            "date_eligibility must remain BLOCKED")
    require(candidate.get("pathseeker_eligibility") == "BLOCKED",
            "pathseeker_eligibility must remain BLOCKED")
    require(candidate.get("runtime_comparable") is False,
            "runtime_comparable must remain false")
    require(candidate.get("reviewable_metric") == "validated achieved II on dual-success pairs",
            "reviewable_metric must remain validated achieved II on dual-success pairs")


def load_problem(candidate, row_id, architecture, node_file, edge_file):
    validate_contract_scope(candidate)
    matching_rows = [row for row in candidate["rows"] if row["id"] == row_id]
    require(len(matching_rows) == 1, f"unknown or ambiguous row_id: {row_id}")
    row = matching_rows[0]
    config = json.loads(pinned_bytes(architecture, candidate["architecture"]["sha256"]))
    raw_nodes = pinned_bytes(node_file, row["artifacts"]["nodes"]["sha256"]).splitlines()
    raw_edges = pinned_bytes(edge_file, row["artifacts"]["edges"]["sha256"]).splitlines()
    inventory = [int(line.split()[0]) for line in raw_nodes]
    records = [tuple(map(int, line.split(b" "))) for line in raw_edges]
    require(len(inventory) == len(set(inventory)) == row["artifacts"]["nodes"]["records"],
            "duplicate node or node count mismatch")
    require(len(records) == row["artifacts"]["edges"]["records"], "edge count mismatch")
    require(all(len(edge) == 4 and edge[2] in (0, 1) and edge[3] == 1 for edge in records),
            "edge schema outside the pre-RA contract")
    require(len({edge[:2] for edge in records}) == len(records), "duplicate ordered edge pair")
    nodes = list(dict.fromkeys(node for edge in records for node in edge[:2]))
    require(set(nodes) == set(inventory), "Lite endpoint set differs from node inventory")
    rows, cols = config["rows"], config["cols"]
    require((rows, cols) == (4, 4), "the candidate is pinned to a 4x4 torus")
    neighbors = {
        row * cols + col: {
            ((row + dr) % rows) * cols + (col + dc) % cols
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
        }
        for row in range(rows) for col in range(cols)
    }
    return nodes, [edge[:3] for edge in records], neighbors


def check_witness(problem, witness, max_ii, reference_root):
    require(isinstance(witness, dict), "witness must be an object")
    ii = witness.get("ii")
    require(type(ii) is int and 1 <= ii <= max_ii, "II outside the accepted range")
    slots = witness.get("placements")
    require(isinstance(slots, list), "witness placements must be a list")
    placements = {}
    keys = ("node", "pe", "cycle", "time")
    for slot in slots:
        require(isinstance(slot, dict) and all(key in slot for key in keys),
                "witness slot must contain node, pe, cycle and time")
        node, pe, cycle, time = (slot[key] for key in keys)
        require(all(type(value) is int for value in (node, pe, cycle, time)),
                "witness fields must be integers")
        require(node not in placements, "duplicate witness node")
        require(time >= 0 and cycle == time % ii, "invalid cycle or absolute time")
        placements[node] = (pe, time)

    sys.path.insert(0, str(reference_root))
    from src.fixed_ii_reference import validate_mapping

    valid, reasons = validate_mapping(*problem, ii, placements)
    require(valid, f"invalid abstract placement: {reasons}")
    return {"status": "VALID_PRE_RA_WITNESS", "ii": ii}


def problem_arguments(parser):
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--row", required=True)
    parser.add_argument("--architecture", type=Path, required=True)
    parser.add_argument("--nodes", type=Path, required=True)
    parser.add_argument("--edges", type=Path, required=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    problem_arguments(parser)
    parser.add_argument("--witness", type=Path)
    parser.add_argument("--reference-root", type=Path)
    args = parser.parse_args()
    candidate = json.loads(args.candidate.read_text())
    problem = load_problem(candidate, args.row, args.architecture, args.nodes, args.edges)
    if args.witness is None:
        print(json.dumps({"status": "VALID_INPUT", "nodes": len(problem[0]), "edges": len(problem[1])}))
    else:
        require(args.reference_root is not None, "witness checking requires the pinned reference root")
        verdict = check_witness(problem, json.loads(args.witness.read_text()),
                                candidate["maximum_accepted_ii"], args.reference_root)
        print(json.dumps(verdict))


if __name__ == "__main__":
    main()

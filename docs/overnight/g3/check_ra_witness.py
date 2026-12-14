"""Offline input and full-RA witness checks for Original (4c2b0945) vs Research Stage 4."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


ROLES = ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants")
REG_NAME = re.compile(r"R(\d+)\Z")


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


def load_ra_problem(candidate, row_id, architecture, file_map, register_count=None):
    validate_contract_scope(candidate)
    if register_count is not None:
        allowed_r = candidate.get("register_counts")
        require(type(register_count) is int and isinstance(allowed_r, list) and register_count in allowed_r,
                f"register_count {register_count} outside contract {allowed_r}")
    matching = [row for row in candidate["rows"] if row["id"] == row_id]
    require(len(matching) == 1, f"unknown or ambiguous row_id: {row_id}")
    row = matching[0]
    config = json.loads(pinned_bytes(architecture, candidate["architecture"]["sha256"]))
    for role in ROLES:
        require(role in file_map and file_map[role] is not None, f"missing artifact path for {role}")
        raw = pinned_bytes(Path(file_map[role]), row["artifacts"][role]["sha256"])
        if role in ("nodes", "edges"):
            lines = raw.splitlines()
            require(len(lines) == row["artifacts"][role]["records"], f"{role} record count mismatch")
    raw_nodes = Path(file_map["nodes"]).read_bytes().splitlines()
    raw_edges = Path(file_map["edges"]).read_bytes().splitlines()
    inventory = [int(line.split()[0]) for line in raw_nodes]
    records = [tuple(map(int, line.split(b" "))) for line in raw_edges]
    require(len(inventory) == len(set(inventory)) == row["artifacts"]["nodes"]["records"],
            "duplicate node or node count mismatch")
    require(all(len(edge) == 4 and edge[2] in (0, 1) and edge[3] == 1 for edge in records),
            "edge schema outside contract")
    require(len({edge[:2] for edge in records}) == len(records), "duplicate ordered edge pair")
    nodes = list(dict.fromkeys(node for edge in records for node in edge[:2]))
    require(set(nodes) == set(inventory), "endpoint set differs from node inventory")
    rows, cols = config["rows"], config["cols"]
    require((rows, cols) == (4, 4), "candidate is pinned to 4x4 torus")
    neighbors = {
        r * cols + c: {
            ((r + dr) % rows) * cols + (c + dc) % cols
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
        }
        for r in range(rows) for c in range(cols)
    }
    return nodes, [edge[:3] for edge in records], neighbors


def check_ra_witness(problem, witness, max_ii, register_count, mode, reference_root):
    require(isinstance(witness, dict), "witness must be an object")
    ii = witness.get("ii")
    require(type(ii) is int and 1 <= ii <= max_ii, "II outside the accepted range")
    require(witness.get("register_count") == register_count, "witness register_count mismatch")
    slots = witness.get("placements")
    require(isinstance(slots, list), "witness placements must be a list")
    placements = {}
    keys = ("node", "pe", "cycle", "time")
    for slot in slots:
        require(isinstance(slot, dict) and all(k in slot for k in keys),
                "witness slot must contain node, pe, cycle and time")
        node, pe, cycle, time = (slot[k] for k in keys)
        require(all(type(v) is int for v in (node, pe, cycle, time)),
                "witness fields must be integers")
        require(node not in placements, "duplicate witness node")
        require(time >= 0 and cycle == time % ii, "invalid cycle or absolute time")
        placements[node] = (pe, time)

    sys.path.insert(0, str(reference_root))
    from src.fixed_ii_reference import validate_mapping

    valid, reasons = validate_mapping(*problem, ii, placements)
    require(valid, f"invalid abstract placement: {reasons}")

    if mode == "original":
        require(witness.get("register_allocation_returned") is True,
                "Original register allocation did not return")
        require(witness.get("assembly_returned") is True,
                "Original assembly emission did not return")
        instructions = witness.get("instructions")
        require(isinstance(instructions, list), "Original witness missing instructions list")
        expected = {(s["node"], s["pe"], s["cycle"]) for s in slots}
        got = set()
        for inst in instructions:
            require(isinstance(inst, dict), "instruction entry must be an object")
            n, pe, c = inst.get("node"), inst.get("pe"), inst.get("cycle")
            require(all(type(v) is int for v in (n, pe, c)), "instruction coords must be ints")
            regs = inst.get("registers")
            require(isinstance(regs, list) and len(regs) == 4, "registers must have length 4")
            for r in regs:
                require(type(r) in (int, str), "register entry must be int or str")
                if type(r) is int:
                    require(-1 <= r < register_count, f"integer register {r} out of range [-1, {register_count})")
                else:
                    m = REG_NAME.fullmatch(r)
                    if m is not None:
                        require(0 <= int(m.group(1)) < register_count,
                                f"named register {r} out of range [0, {register_count})")
            got.add((n, pe, c))
        require(len(instructions) == len(expected) and got == expected,
                "instruction objects disagree with placement kernel")
        ra_scope = "original_partial_ra_and_assembly"
    elif mode == "research-stage4-ra":
        from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, register_allocation
        nodes, edges, connections = problem
        folded_raw = witness.get("folded_mapping")
        horizon = witness.get("horizon")
        require(isinstance(folded_raw, dict) and type(horizon) is int and horizon > 0,
                "Research RA witness missing folded_mapping or horizon")
        folded = {}
        for k, v in folded_raw.items():
            nid = int(k)
            require(isinstance(v, list) and len(v) == 3 and all(type(x) is int for x in v),
                    "invalid folded_mapping entry")
            folded[nid] = tuple(v)
        require(set(folded) == set(nodes), "folded_mapping node coverage mismatch")
        for n in nodes:
            pe, t = placements[n]
            require(folded[n] == (pe, (t - horizon) % ii, (horizon - 1 - t) // ii),
                    "folded_mapping disagrees with absolute placements")
        alloc = register_allocation(folded, edges, ii, register_count, nodes=nodes, connections=connections)
        require(alloc.get("model") == "M_abstract"
                and alloc.get("status") == STATUS_PROVEN_FEASIBLE
                and alloc.get("proven_feasible") is True,
                f"independent M_abstract RA verification failed: {alloc.get('status')}")
        ra_scope = "M_abstract_full_ra_proven_feasible"
    else:
        raise ValueError(f"unsupported RA validation mode: {mode}")

    # Status string matches supervisor.py validate_witness contract; ra_scope distinguishes full-RA scope.
    return {"status": "VALID_PRE_RA_WITNESS", "ra_scope": ra_scope, "ii": ii}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--row", required=True)
    parser.add_argument("--architecture", type=Path, required=True)
    for role in ROLES:
        parser.add_argument(f"--{role.replace('_', '-')}", type=Path, required=True)
    parser.add_argument("--registers", type=int, required=True)
    parser.add_argument("--mode", choices=("original", "research-stage4-ra"), required=True)
    parser.add_argument("--witness", type=Path, required=True)
    parser.add_argument("--reference-root", type=Path, required=True)
    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
    args = parser.parse_args()

    candidate = json.loads(args.candidate.read_text())
    file_map = {role: getattr(args, role) for role in ROLES}
    problem = load_ra_problem(candidate, args.row, args.architecture, file_map, register_count=args.registers)
    sys.path.extend(str(root) for root in args.dependency_root)
    verdict = check_ra_witness(
        problem, json.loads(args.witness.read_text()),
        candidate["maximum_accepted_ii"], args.registers, args.mode, args.reference_root,
    )
    print(json.dumps(verdict))


if __name__ == "__main__":
    main()

"""Check a supported subset of Original assembly against the native DFG and witness."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

REMEDIATION = Path(__file__).resolve().parents[4] / "docs/overnight/independent_review/remediation"
sys.path.insert(0, str(REMEDIATION))

from strict_ra_validator import ValidationError, load_problem_from_dir, validate_strict_witness


INVERTED_BRANCH = {"beq": "BNE", "bne": "BEQ", "blt": "BGE", "bge": "BLT",
                   "ble": "BGT", "bgt": "BLE"}
ALU = {"add": {"ADD", "SADD"}, "and": {"LAND"}}


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def assembly(log, count):
    """Read the first complete assembly table before the pretty-printed grids."""
    start = re.search(r"(?m)^Kernel:\s*(\d+)\s*-\s*(\d+)\s*$", log)
    require(start is not None, "kernel range absent")
    blocks = {}
    lines = iter(log[start.end():].strip().splitlines())
    for line in lines:
        header = re.fullmatch(r"T\s*=\s*(\d+)\s*", line)
        if not header:
            continue
        cycle = int(header[1])
        if cycle in blocks:
            break
        block = [next(lines, "").replace(",", " ").split() for _ in range(count)]
        require(all(block), f"missing instruction at cycle {cycle}")
        blocks[cycle] = block
    return int(start[1]), blocks


def check_binding(native, prefix, witness, log, registers):
    problem = load_problem_from_dir(native, prefix)
    validate_strict_witness(problem, witness, registers, "original", stdout_log_text=log)
    start, ops = assembly(log, len(problem.neighbors))
    constants = {int(parts[0]): int(parts[2])
                 for line in (native / f"{prefix}_constants").read_text().splitlines()
                 if (parts := line.split())}
    operands = {int(parts[0]): tuple(map(int, parts[2:4]))
                for line in (native / f"{prefix}_nodes").read_text().splitlines()
                if (parts := line.split())}
    site = {inst["node"]: inst for inst in witness["instructions"]}
    init_loads = Counter()
    for index, instructions in ops.items():
        for pe, (mnemonic, *args) in enumerate(instructions):
            for arg in args:
                match = re.fullmatch(r"R(\d+)", arg)
                require(match is None or int(match[1]) < registers,
                        f"out-of-range R on PE {pe}, cycle {index}: {arg}")
            if index < start and mnemonic == "LWD":
                require(len(args) == 1, "LWD arity unsupported")
                init_loads[pe, args[0]] += 1

    required_loads = set()
    for livein, node in problem.livein_edges:
        inst = site[node]
        pe, raw = inst["pe"], inst["registers"]
        require(livein in operands[node], f"unknown live-in operand binding for node {node}")
        token = raw[1 + operands[node].index(livein)]
        require(isinstance(token, str) and re.fullmatch(r"R\d+", token),
                f"unsupported live-in destination for node {node}: {token}")
        required_loads.add((pe, token))
    require(required_loads.issubset(init_loads), "missing declared live-in load on target PE/register")

    checked = 0
    for node, inst in site.items():
        op = problem.opcodes[node]
        if op == "phi":
            continue  # Original materializes phi copies using initialization and runtime operands.
        mnemonic, *args = ops[start + inst["cycle"]][inst["pe"]]
        ordered = []
        for source, token in zip(operands[node], inst["registers"][1:3], strict=True):
            ordered.append(str(constants[source]) if source in constants else str(token))
        if op in INVERTED_BRANCH:
            require(mnemonic == INVERTED_BRANCH[op], f"wrong lowered branch polarity for node {node}")
            require(args == ordered + [str(start)], f"wrong branch operand or target for node {node}")
        elif op in ALU:
            require(mnemonic in ALU[op], f"unsupported arithmetic lowering for node {node}")
            require(args[1:] == ordered, f"wrong ordered operand or immediate for node {node}")
        else:
            raise ValidationError(f"unsupported opcode in binding probe: {op}")
        checked += 1
    return {"scope": "PHYSICAL_PARTIAL", "kernel_bindings": checked, "livein_load_bindings": len(required_loads)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    witness = json.loads((args.capture / "placement-witness.json").read_text())
    log = (args.capture / "stdout.log").read_text()
    def probe(text):
        return check_binding(args.native, "bit_count1", witness, text, witness["register_count"])
    print(json.dumps(probe(log)))
    mutations = (
        ("register_bound", "LWD R1", "LWD R999"),
        ("livein_coverage", "LWD R1", "NOP"),
        ("immediate", "SADD ROUT, ROUT, 1", "SADD ROUT, ROUT, 999"),
        ("ordered_source", "SADD ROUT, ROUT, 1", "SADD ROUT, ZERO, 1"),
        ("branch_polarity", "BNE RCR, R0, 1", "BEQ RCR, R0, 1"),
        ("ordered_swap", "LAND ROUT, ROUT, R0", "LAND ROUT, R0, ROUT"),
    )
    for label, original, replacement in mutations:
        assert log.count(original + "\n") == 1, label
        try:
            probe(log.replace(original + "\n", replacement + "\n", 1))
        except ValidationError as error:
            print(json.dumps({"case": label, "rejected": True, "reason": str(error)}))
        else:
            raise AssertionError(f"mutation accepted: {label}")


if __name__ == "__main__":
    main()

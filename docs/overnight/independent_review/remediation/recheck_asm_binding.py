#!/usr/bin/env python3
"""Targeted independent re-review probes; run against immutable recorded bit-count1.
Usage: python docs/overnight/independent_review/remediation/recheck_asm_binding.py --benchmark-dir /path/to/Original/benchmarks/BitCount
Expected after a sound full-physical checker: each mutation REJECTED.
This script is a proposed executable fixture, not a record of an executed test.
"""
from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strict_ra_validator import load_problem_from_dir, validate_strict_witness, ValidationError

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--benchmark-dir", type=Path, required=True)
    args = p.parse_args()
    repo = Path(__file__).resolve().parents[4]
    raw = repo / "docs/overnight/results/raw/q-034a13a78cd6af8397bd58961f84143eef4c9163679caf2d657ee43fd3d561f3/prod_ra1-bit-count1-original-R4-r01"
    problem = load_problem_from_dir(args.benchmark_dir, "bit_count1")
    witness = json.loads((raw / "placement-witness.json").read_text())
    log = (raw / "stdout.log").read_text()
    original = validate_strict_witness(problem, witness, 4, "original", stdout_log_text=log)
    cases = [
        ("init_out_of_range_register", "LWD R1\n", "LWD R999\n"),
        ("init_missing_one_of_two_livein_loads", "LWD R1\n", "NOP\n"),
        ("kernel_wrong_immediate", "SADD ROUT, ROUT, 1\n", "SADD ROUT, ROUT, 999\n"),
        ("kernel_wrong_same_pe_source", "SADD ROUT, ROUT, 1\n", "SADD ROUT, ZERO, 1\n"),
        ("kernel_wrong_branch_polarity", "BNE RCR, R0, 1\n", "BEQ RCR, R0, 1\n"),
    ]
    results = []
    for label, before, after in cases:
        assert before in log, (label, "recorded source line absent")
        mutated = log.replace(before, after, 1)
        try:
            verdict = validate_strict_witness(problem, witness, 4, "original", stdout_log_text=mutated)
            results.append({"case": label, "accepted": True, "verdict": verdict})
        except ValidationError as exc:
            results.append({"case": label, "accepted": False, "reason": str(exc)})
    print(json.dumps({"baseline": original, "mutations": results}, indent=2))
    return int(any(r["accepted"] for r in results))

if __name__ == "__main__":
    sys.exit(main())

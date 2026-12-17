"""Shared production input contract for the Stage 6 common six-kernel cohort."""

import json
from pathlib import Path
import sys


ROLES = ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants")
ARCHITECTURE = {
    "rows": 4, "cols": 4, "pe_numbering": "row_major_zero_based",
    "four_neighbor_wraparound": True, "slots_per_pe_per_cycle": 1, "edge_latency_cycles": 1,
    "same_pe_storage": "abstract_unbounded", "read_before_write": True,
}
BENCHMARKS = (
    ("bit-count1", "BitCount/bit_count1"),
    ("reverse-bits1", "ReverseBits/ReverseBits1"),
    ("gsm1", "GSM/gsm1"),
    ("stringsearch1", "StringSearch/stringsearch1"),
    ("sha-transform1", "SHA1/sha_transform1"),
    ("sha11", "SHA2/sha11"),
)
VARIANTS = {
    "v1": ("v1", "v1"),
    "c03": ("offset", "v1"),
    "d12": ("v1", "support"),
    "combined": ("offset", "support"),
}


def add_input_arguments(parser):
    parser.add_argument("--architecture", type=Path, required=True)
    for role in ROLES:
        parser.add_argument("--" + role.replace("_", "-"), type=Path, required=True)
    parser.add_argument("--oracle-root", type=Path, required=True)
    parser.add_argument("--model", choices=("a0", "a1"), required=True)
    parser.add_argument("--registers", type=int)
    parser.add_argument("--max-ii", type=int, required=True)


def load_problem(args):
    architecture = json.loads(args.architecture.read_text())
    expected = dict(ARCHITECTURE)
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from src.cgra_physical_stage6 import torus_connections
    expected["connections"] = {str(pe): sorted(neighbors)
                               for pe, neighbors in sorted(torus_connections(4, 4).items())}
    if architecture not in (ARCHITECTURE, expected):
        raise ValueError("unsupported architecture")
    if args.max_ii < 1 or args.model == "a0" and args.registers is not None:
        raise ValueError("invalid analysis cap or A0 register argument")
    if args.model == "a1" and (args.registers is None or args.registers < 0):
        raise ValueError("A1 requires a non-negative integer register count")
    directory = args.nodes.parent
    prefix = args.nodes.name.removesuffix("_nodes")
    if not prefix or not args.nodes.name.endswith("_nodes"):
        raise ValueError("invalid native nodes path")
    for role in ROLES:
        path = getattr(args, role)
        intended = directory / f"{prefix}_{role}"
        if path != intended or path.is_symlink() or not path.is_file():
            raise ValueError(f"{role} is not the exact native role file")
        # The independent reader accepts case-insensitive names. Refuse an ambiguous directory.
        hits = [other.name for other in directory.iterdir() if other.name.casefold() == intended.name.casefold()]
        if hits != [intended.name]:
            raise ValueError(f"ambiguous native {role} role")
    sys.path.insert(0, str(args.oracle_root))
    from strict_ra_validator import load_problem_from_dir

    problem = load_problem_from_dir(directory, prefix)
    nodes = set(problem.nodes)
    if not all(u in nodes and v in nodes for u, v, _ in problem.edges):
        raise ValueError("input edge endpoint absent from node table")
    return problem

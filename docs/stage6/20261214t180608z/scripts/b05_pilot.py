"""Local component pilot. The timed scope is one call to compute_rec_ii."""
import argparse
import csv
import hashlib
import itertools
import subprocess
from pathlib import Path
from time import perf_counter_ns

from src.cgra_min_ii_verified import compute_rec_ii


BENCHMARKS = (
    ("bit-count1", "BitCount/bit_count1"),
    ("reverse-bits1", "ReverseBits/ReverseBits1"),
    ("gsm1", "GSM/gsm1"),
    ("stringsearch1", "StringSearch/stringsearch1"),
    ("sha-transform1", "SHA1/sha_transform1"),
    ("sha11", "SHA2/sha11"),
)
PIN = "4c2b09452f6cfccd708449da9a2630a39fd32833"


def official_graphs(root):
    revision = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
    if revision != PIN:
        raise ValueError("wrong Original revision")
    for label, path in BENCHMARKS:
        prefix = root / "benchmarks" / path
        nodes = tuple(int(line.split()[0]) for line in Path(f"{prefix}_nodes").read_text().splitlines() if line.strip())
        records = [tuple(map(int, line.split())) for line in Path(f"{prefix}_edges").read_text().splitlines() if line.strip()]
        if any(latency != 1 for _, _, _, latency in records):
            raise ValueError("pilot requires unit latency")
        edges = tuple((src, dst, distance) for src, dst, distance, _ in records)
        yield label, nodes, edges


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    graphs = list(official_graphs(args.original))
    for n in (5, 7, 9):
        nodes = tuple(range(n))
        edges = tuple((u, v, 1) for u, v in itertools.permutations(nodes, 2))
        graphs.append((f"complete-directed-{n}", nodes, edges))
    with args.csv.open("x", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(("graph", "nodes", "edges", "input_sha256", "round", "order", "method", "rec_mii", "wall_ns"))
        for label, nodes, edges in graphs:
            digest = hashlib.sha256(repr((nodes, edges)).encode()).hexdigest()
            assert compute_rec_ii(nodes, edges) == compute_rec_ii(nodes, edges, recurrence_method="relaxation")
            for block in range(1, 10):
                methods = ("cycles", "relaxation") if block % 2 else ("relaxation", "cycles")
                for order, method in enumerate(methods, 1):
                    start = perf_counter_ns()
                    bound = compute_rec_ii(nodes, edges, recurrence_method=method)
                    elapsed = perf_counter_ns() - start
                    writer.writerow((label, len(nodes), len(edges), digest, block, order, method, bound, elapsed))


if __name__ == "__main__":
    main()

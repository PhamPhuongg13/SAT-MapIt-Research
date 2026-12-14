"""Validate the seven native roles in every common-cohort Original input."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

from b05_pilot import BENCHMARKS, PIN


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sha = subprocess.check_output(["git", "-C", args.original, "rev-parse", "HEAD"], text=True).strip()
    if sha != PIN:
        raise RuntimeError(sha)
    path = Path(__file__).resolve().parents[4] / "docs/overnight/results/benchmark_provenance.csv"
    with path.open() as file:
        index = list(csv.DictReader(file))
    verified = []
    for graph, suffix in BENCHMARKS:
        prefix = "benchmarks/" + suffix + "_"
        matching = [row for row in index if row["revision"] == "65f042e4f1e8cf488b366cbc58a5daeea9a308f4" and
                    any(s.startswith(prefix) for s in json.loads(row["raw_paths"] or "[]"))]
        if len(matching) != 1:
            raise RuntimeError((graph, len(matching)))
        hashes = {role: digest for role, digest in json.loads(matching[0]["raw_hashes"]).items() if role != "loop_graph.dot"}
        if len(hashes) != 7:
            raise RuntimeError((graph, len(hashes)))
        for role, digest in hashes.items():
            name = prefix + role
            actual = hashlib.sha256((args.original / name).read_bytes()).hexdigest()
            if digest != actual:
                raise RuntimeError((graph, role, digest, actual))
            verified.append((graph, role, name, PIN, actual))
    with args.output.open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("graph", "role", "native_path", "revision", "sha256"))
        writer.writerows(verified)
    print("Verified", len(verified), "native role hashes")


if __name__ == "__main__":
    main()

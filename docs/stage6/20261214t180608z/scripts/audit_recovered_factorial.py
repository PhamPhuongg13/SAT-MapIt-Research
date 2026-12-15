"""Verify transfer lineage and independently simulate saved A1 witnesses."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from a1_factorial_diagnostic import VARIANTS, torus_links
from b05_pilot import BENCHMARKS, PIN, official_graphs
from src.fixed_ii_reference import validate_mapping
from tests.register_allocation.simulator import simulate_allocation

EXPECTED_SHA = "3cd2fd0710eb856562c7811b02fea1064f1953d8"
EXPECTED = {
    "bit-count1": ("v1", "c03", "d12", "combined"),
    "reverse-bits1": ("v1", "c03", "d12", "combined"),
    "stringsearch1": ("v1", "combined"),
    "sha11": ("v1", "combined"),
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(original, batch):
    require((batch / "candidate.sha").read_text().strip() == EXPECTED_SHA, "wrong batch SHA")
    specs = {name: (nodes, edges) for name, nodes, edges in official_graphs(original)}
    architecture = torus_links()
    for graph, variants in EXPECTED.items():
        nodes, edges = specs[graph]
        for variant in variants:
            folder = batch / f"{graph}-{variant}"
            names = {line.split(maxsplit=1)[1] for line in (folder / "SHA256SUMS").read_text().splitlines()}
            expected_files = {"run.log", "start", "terminal"}
            if (folder / "result.json").exists():
                expected_files.add("result.json")
            require(names == expected_files, f"incomplete checksum manifest: {folder.name}")
            for line in (folder / "SHA256SUMS").read_text().splitlines():
                sha, name = line.split(maxsplit=1)
                require(digest(folder / name) == sha, f"digest mismatch: {folder.name}/{name}")
            terminal = dict(line.split("=", 1) for line in (folder / "terminal").read_text().splitlines())
            log = (folder / "run.log").read_text()
            require("memory.max=8589934592 memory.swap.max=0 pids.max=64" in log, "cgroup evidence absent")
            base = {"graph": graph, "variant": variant, "terminal": terminal["state"], "cap_s": terminal["cap_s"]}
            if "result.json" not in names:
                require(terminal["state"] == "TIMEOUT" and "result: timeout" in log, "unexpected missing result")
                yield base
                continue
            record = json.loads((folder / "result.json").read_text())
            native = original / "benchmarks" / dict(BENCHMARKS)[graph]
            raw_hashes = {role: digest(Path(f"{native}_{role}")) for role in ("nodes", "edges")}
            require(record["raw_input_sha256"] == raw_hashes and record["original_revision"] == PIN, "input lineage")
            require(record["candidate_revision"] == EXPECTED_SHA and record["graph"] == graph, "candidate lineage")
            require((record["domain_policy"], record["c3_encoding"]) == VARIANTS[variant], "variant lineage")
            require(record["variant"] == variant and record["cpu_affinity"] == [0], "variant or affinity mismatch")
            proof = record["witness"]
            ii = record["minimum_ii"]
            placements = {int(key): tuple(value) for key, value in proof["placements"].items()}
            alloc = proof["allocation"]
            assignments = {tuple(row["edge"]): {k: v for k, v in row.items() if k != "edge"}
                           for row in alloc["assignments"]}
            outregs = {int(k): v for k, v in alloc["outregs"].items()}
            require(validate_mapping(nodes, edges, architecture, ii, placements)[0], f"invalid placement {folder.name}")
            report = simulate_allocation(nodes, edges, architecture, ii, proof["register_count"],
                                         placements, assignments, outregs, convention="absolute")
            require(report.valid_steady_state, f"invalid A1 allocation {folder.name}: {report}")
            yield {**base, "ii": ii, "wall_s": record["observed_wall_s"], "rss_bytes": record["peak_rss_bytes"],
                   "witness": "A1_STEADY_STATE_VALID"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "batch", "csv"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    rows = list(audit(args.original, args.batch))
    with args.csv.open("w") as stream:
        writer = csv.DictWriter(stream, ["graph", "variant", "terminal", "cap_s", "ii", "wall_s",
                                         "rss_bytes", "witness"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Verified {len(rows)} recovered trials, {sum('witness' in r for r in rows)} A1 witnesses")


if __name__ == "__main__":
    main()

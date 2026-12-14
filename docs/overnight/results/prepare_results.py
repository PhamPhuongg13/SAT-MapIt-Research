"""Extract the reviewed Stage 5A snapshot and prepare workbook and CSV rows."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess

REPO = "https://github.com/PhamPhuongg13/SAT-MapIt-Research"
CLOSURE = "c8343553d1029b19d668d798c1c1b8c3abd0776c"
REVIEWED = "b034ac5d31b0089cce417699fc9a1a08b6cb2293"
ENV = "6700048d2b7d597d9f98631a5532988383aacdd1"
BASELINE = "120fe154d80eab7caf987bde697bdff957aae1ff"
START = "2026-12-14T02:00:29Z"
DEADLINE = "2026-12-14T06:30:29Z"
STAGE = "docs/05_paper_reproduction"
SAMPLE = "https://docs.google.com/spreadsheets/d/1kjYyijnKWSyOoYZlb2Vy-v7TptAxPYqY6DvuhjEoXcA/edit"
PAPER = "https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=5"
CCF = "https://github.com/MPSLab-ASU/ccf"
NO_RESULTS = "NOT_RUN. No approved measured trials at this checkpoint."
NO_PAIRS = "BLOCKED. No independently approved graph and comparison contract produces a matched pair."
CLOSURE_URL = f"{REPO}/blob/{CLOSURE}/{STAGE}/STAGE5A_CLOSURE_REPORT.md"


def pinned(repo, revision, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"{revision}:{path}"])


def digest(value):
    return hashlib.sha256(value).hexdigest()


def words(text):
    return text.split()


def dump_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def candidate_rows(manifest):
    benchmarks = {b["id"]: b for b in manifest["benchmarks"]}
    by_prefix = {p: b["id"] for b in benchmarks.values() for p in b["candidate_artifact_prefixes"]}
    by_path = {p: b["id"] for b in benchmarks.values() for p in b["ccf_candidate_node_paths"]}

    def candidate(benchmark_id, candidate_id, official, provenance, **kwargs):
        record = benchmarks.get(benchmark_id, {})
        clue = record.get("jetc_2024_clue", {})
        return {
            "benchmark_id": benchmark_id,
            "paper_label": record.get("id"),
            "jetc_suite_clue": clue.get("suite"),
            "candidate_id": candidate_id,
            "official_source": official,
            "jetc_published_nodes": clue.get("nodes"),
            "jetc_published_edges": clue.get("edges"),
            "jetc_published_loc": clue.get("source_loc"),
            "paper_locator": record.get("date_source_locator"),
            "paper_url": record.get("date_source_url"),
            "exact_DATE_input": "UNVERIFIED",
            "paper_link_evidence": "None for run identity",
            "semantic_equivalence": "UNVERIFIED",
            "provenance_tier": provenance,
            "author_confirmation": "NOT_RECORDED",
            "review_scope": "Stage 5A research audit, 94/100",
            "review_url": CLOSURE_URL,
            "decision": "BLOCKED",
            "remaining_gap": record.get("input_blocker", "No link to a DATE 2023 run."),
            **kwargs,
        }

    rows = [candidate(
        key, f"DATE/{key}", None, "BLOCKED",
        remaining_gap=b["input_blocker"],
    ) for key, b in benchmarks.items()]
    lite = manifest["pins"]["lite"]
    frontend = manifest["pins"]["historical_ir_frontend"]
    for item in manifest["official_public_dfg_candidates"]:
        prefix = item["prefix"]
        benchmark_id = by_prefix.get(prefix) or ("reverse_bits" if "ReverseBits" in prefix else "sqrt")
        rows.append(candidate(
            benchmark_id, prefix, True, "OFFICIAL_PUBLIC_NOT_PAPER_VERIFIED",
            repo_url=lite["url"], revision=lite["commit"],
            raw_paths=json.dumps([f"{prefix}_{key}" for key in item["files"]], ensure_ascii=False),
            source_url=item["source_url"], source_file=item["source_path"], source_function=item["function"],
            loop_selector=f"line {item['loop_source_line']}" if item["loop_source_line"] is not None else None,
            compiler_note=f"Checked-in historical IR clue: clang {frontend['clang_version']}, target {frontend['target']}.",
            raw_nodes=item["node_records"], raw_edges=item["edge_records"],
            raw_hashes=json.dumps({k: v["sha256"] for k, v in item["files"].items()}, sort_keys=True),
            historical_tree=item["historical_tree"], source_sha256=item["source_sha256"],
            llvm_ir_path=item["llvm_ir_path"], llvm_ir_sha256=item["llvm_ir_sha256"],
            transformation_trace="No transformation applied.",
        ))
    for item in manifest["ccf_historical_dfg_candidates"]:
        node, edge = item["node"], item["edge"]
        rows.append(candidate(
            item["benchmark_family"], node["path"], True, "OFFICIAL_PUBLIC_NOT_PAPER_VERIFIED",
            repo_url=CCF, revision=item["source_commit"], raw_paths=json.dumps([node["path"], edge["path"]]),
            source_url=node["source_url"], raw_nodes=node["records"], raw_edges=edge["records"],
            normalized_nodes=item["normalized_nonconstant_nodes"],
            normalized_edges=item["normalized_edges_between_nonconstant_nodes"],
            raw_hashes=json.dumps({"nodes": node["sha256"], "edges": edge["sha256"]}),
            transformation_trace="Count projection only: opcode 30 constants excluded and induced edges counted.",
        ))
    for pair in manifest["additional_ccf_pairs"]:
        rows.append(candidate(
            by_path.get(pair["node"], "bitcount"), pair["node"], True, "OFFICIAL_PUBLIC_NOT_PAPER_VERIFIED",
            repo_url=CCF, revision=pair["revision"], raw_paths=json.dumps([pair["node"], pair["edge"]]),
            source_url=f"{CCF}/blob/{pair['revision']}/{pair['node']}",
            raw_nodes=pair["nodes"], raw_edges=pair["edges"],
            normalized_nodes=pair["nonconstant_nodes"], normalized_edges=pair["induced_edges"],
            raw_hashes=json.dumps({"nodes": pair["nodes_sha256"], "edges": pair["edges_sha256"]}),
            transformation_trace="Count projection only: opcode 30 constants excluded and induced edges counted.",
        ))
    assert len({item["candidate_id"] for item in rows}) == len(rows)
    return rows


def make_tables(repo, out, as_of):
    work = []

    def add(name, title, note, headers, rows=(), **kwargs):
        header = words(headers) if isinstance(headers, str) else headers
        rows = list(rows)
        assert all(len(row) == len(header) for row in rows), name
        work.append(dict(name=name, title=title, note=note, headers=header, rows=rows, **kwargs))

    source_csv = pinned(repo, CLOSURE, f"{STAGE}/PAPER_REFERENCE_RESULTS.csv")
    source_manifest = pinned(repo, CLOSURE, f"{STAGE}/benchmark_manifest.json")
    closure = pinned(repo, CLOSURE, f"{STAGE}/STAGE5A_CLOSURE_REPORT.md")
    env_report = pinned(repo, ENV, "docs/cgra_environment_setup/ENVIRONMENT_SETUP_REPORT.md")
    env_manifest = pinned(repo, ENV, "docs/cgra_environment_setup/environment/ENVIRONMENT_MANIFEST.txt")
    manifest = json.loads(source_manifest)
    inputs = csv.DictReader(io.StringIO(source_csv.decode()))
    published = list(inputs)
    assert len(published) == 44
    keys = {(row["benchmark_id"], f"{row['cgra_rows']}x{row['cgra_cols']}") for row in published}
    configurations = manifest["configurations"]
    assert len(keys) == 44 and keys == {(r["benchmark_id"], r["architecture_id"]) for r in configurations}
    assert {r["result_group"] for r in published} == {"PUBLISHED_DATE_2023"}
    assert {r["classification"] for r in configurations} == {"BLOCKED"}
    p_rows = candidate_rows(manifest)
    p_headers = words(
        "benchmark_id paper_label jetc_suite_clue candidate_id official_source repo_url revision raw_paths source_url "
        "source_file source_function loop_selector compiler_note raw_nodes raw_edges normalized_nodes normalized_edges "
        "jetc_published_nodes jetc_published_edges jetc_published_loc raw_hashes normalized_digest transformation_trace "
        "paper_locator paper_url paper_link_evidence semantic_equivalence provenance_tier author_confirmation "
        "exact_DATE_input review_scope review_url decision remaining_gap historical_tree source_sha256 llvm_ir_path llvm_ir_sha256"
    )

    dashboard = [
        ("Snapshot UTC", as_of, "As of workbook generation."),
        ("Window", "14 Dec 2026 09:00:29–13:30:29 ICT", "02:00:29Z to 06:30:29Z. Final 20 minutes reserved for stop and checkpoint."),
        ("Overnight ID", "sat-mapit-20261214", "Reporting window. Trial run IDs are assigned only when a trial starts."),
        ("Stage 5A audit", "APPROVED / 94 of 100", "Scope limited to research audit. See 18_Review_Gates."),
        ("Environment review", "PASS / 92 of 100", "Independent static review of exact commit 6700048 recommended acceptance for G2 with zero HIGH/CRITICAL. This closes environment scope only; one MEDIUM trust-anchor limitation remains."),
        ("Published DATE rows", len(published), "Source: 02_Published_DATE_2023."),
        ("DATE configurations blocked", len(configurations), "One blocker row per paper configuration in 14_Blockers."),
        ("DATE input graphs verified", sum(row["exact_DATE_input"] == "YES" for row in p_rows), "Source: 01_Benchmark_Provenance."),
        ("DATE rows eligible for new runs", 0, "Paper-input and comparison approvals are absent."),
        ("Approved measured trials started", 0, "No qualifying trials in 11_Raw_Trials."),
        ("Approved measured trials validated", 0, "No qualifying trials in 12_Witness_Validation."),
        ("Eligible matched II pairs", 0, "See 05_Comparison_II."),
        ("Eligible matched runtime pairs", 0, "See 06_Comparison_Runtime."),
        ("PathSeeker", "BLOCKED", "No authenticated runnable author revision and entry point."),
    ]
    add("00_Dashboard", "SAT-MapIt benchmark status", "Published DATE results are available. No new comparison trial is eligible.",
        "measure value interpretation", dashboard)
    add("01_Benchmark_Provenance", "Benchmark input provenance",
        "The 11 published input records are unresolved. Public graph candidates carry repository pins and hashes for follow-up.",
        p_headers, [[row.get(key) for key in p_headers] for row in p_rows], csv_name="benchmark_provenance.csv")

    integers = {"cgra_rows", "cgra_cols", "pdf_page", "soa_ii", "sat_mapit_ii"}
    numeric = integers | {key for key in inputs.fieldnames if key.endswith("_s_printed")}

    def parse(key, value):
        if not value:
            return None
        if key in integers:
            return int(value)
        if key in numeric:
            return float(value)
        return value

    widths = [[len(row[key].partition(".")[2]) if key in numeric and row[key] and "." in row[key] else None
               for key in inputs.fieldnames] for row in published]
    add("02_Published_DATE_2023", "Published DATE 2023 reference",
        "Historical numbers and statuses as printed. The SoA series combines RAMP and PathSeeker. A censored datum stays censored.",
        inputs.fieldnames, [[parse(key, row[key]) for key in inputs.fieldnames] for row in published],
        decimals=widths)
    (out / "published_date_2023.csv").write_bytes(source_csv)

    mapper_records = [
        ("Original March 2023", manifest["pins"]["original_historical_graphs"]["commit"], "NOT_RUN", "Historical setup smoke only."),
        ("Original HEAD", manifest["pins"]["original_head"]["commit"], "NOT_RUN", "Historical setup smoke on native fixture only."),
        ("Lite", manifest["pins"]["lite"]["commit"], "NOT_RUN", "Historical setup smoke at placement scope."),
        ("RAMP v1.00", manifest["pins"]["ccf_v1.00"]["commit"], "NOT_RUN", "Historical setup smoke only."),
        ("RAMP v2.0", manifest["pins"]["ccf_v2.0"]["commit"], "NOT_RUN", "Historical setup smoke only."),
        ("PathSeeker", None, "BLOCKED", "Authenticated author revision and entry point missing."),
    ]
    add("03_Author_Reproduction", "Author implementations", NO_RESULTS,
        "mapper revision state remaining_gap cohort candidate_id architecture trial_policy scope valid_trials achieved_ii median_time_s",
        [tuple(row) + (None,) * 8 for row in mapper_records])
    add("04_Research_Results", "Accepted Research algorithm", NO_RESULTS,
        "revision status model lower_bound upper_bound proof_status witness_scope witness_sha256 runtime_s",
        [(BASELINE, "NOT_RUN", "M_abstract", None, None, None, None, None, None)])

    ii_groups = [
        ("Graph and architecture", words("cohort candidate_id contract_id nodes edges rows cols registers RecMII ResMII proven_lb")),
        *[(method, [f"{prefix}_{item}" for item in words("II LB UB status vars clauses SAT_calls validated_trials total_trials median_s IQR_s")])
          for method, prefix in [("Author", "author"), ("Research", "research")]],
        ("Matched comparison", words("author_minus_research_cycles improvement_pct eligible reason")),
    ]
    time_groups = [
        ("Graph and architecture", words("cohort candidate_id contract_id rows cols registers achieved_ii_stratum")),
        *[(method, [f"{prefix}_{item}" for item in words("median_s IQR_s successes trials all_attempt_time_s censored")])
          for method, prefix in [("Author", "author"), ("Research", "research")]],
        ("Matched comparison", words("author_div_research_speedup eligible reason")),
    ]
    for name, title, groups, outfile in [
        ("05_Comparison_II", "Matched initiation interval", ii_groups, "comparison_ii.csv"),
        ("06_Comparison_Runtime", "Matched mapping time", time_groups, "comparison_runtime.csv"),
    ]:
        add(name, title, NO_PAIRS, [field for _, fields in groups for field in fields],
            groups=[[group, len(fields)] for group, fields in groups], csv_name=outfile)

    add("07_Optimality", "Optimality bounds and proof scope", NO_RESULTS,
        "run_id mapper model proof_domain RecMII ResMII initial_lb final_lb valid_ub gap_cycles gap_pct fixed_II_outcomes proof_evidence first_feasible_s best_feasible_s proof_s termination")
    add("08_SAT_Metrics", "Solver counters and timing", NO_RESULTS,
        "run_id mapper metric_scope variables constraints CNF_clauses SAT_calls UNSAT_calls UNKNOWN_calls encoding_s solve_s register_allocation_s peak_rss_KiB")
    add("09_Ablation_Study", "Ablation study", "NOT_RUN. No independently approved ablation variant.",
        "variant_sha factor hypothesis input_id contract_id seed result evidence")
    add("10_Register_Allocation", "Register allocation by attempt", NO_RESULTS,
        "run_id attempt_id mapper II placement_sha256 witness_sha256 RA_status registers coloring_failure retries block_reason RA_time_s final_II proof_scope")
    raw = (
        "run_id attempt_id cohort candidate_id graph_sha256 mapper revision binary_sha256 adapter_sha256 architecture "
        "adjacency_sha256 R OR model contract_id config_sha256 seed seed_policy trial_index trial_order timeout_s command "
        "vm_identity environment_sha256 started_utc ended_utc exit_code status II LB UB variables clauses SAT_calls "
        "wall_s cpu_s peak_rss_KiB encoding_s solve_s RA_s time_to_incumbent_s time_to_proof_s stop_reason stdout_path "
        "stdout_sha256 stderr_path stderr_sha256 witness_path witness_sha256 validation_status ii_eligible runtime_eligible manifest_url"
    )
    add("11_Raw_Trials", "Measured trial records", NO_RESULTS, raw, csv_name="raw_trials.csv")
    (out / "raw_trials.jsonl").write_text("", encoding="utf-8")
    add("12_Witness_Validation", "Witness validation by property", NO_RESULTS,
        "run_id validator_sha scope node_coverage uniqueness PE_occupancy dependency_timing routing registers allocation output_integrity optimality_proof validation_status witness_sha256 error reviewer",
        csv_name="witness_validation.csv")
    evidence_url = f"{REPO}/blob/{ENV}/docs/cgra_environment_setup/environment/ENVIRONMENT_MANIFEST.txt"
    env = [
        ("Recorded setup host", "cgra", "Historical setup snapshot", evidence_url),
        ("Recorded OS", "Ubuntu 22.04.5 LTS", "Historical setup snapshot", evidence_url),
        ("Recorded processor", "Intel Xeon Platinum 8581C", "Historical setup snapshot", evidence_url),
        ("Recorded vCPU", 8, "Historical setup snapshot", evidence_url),
        ("Recorded memory", "15 GiB", "Historical setup snapshot", evidence_url),
        ("Recorded compiler", "GCC 11.4", "Historical setup snapshot", evidence_url),
        ("Recorded Python", "3.10.12", "Historical setup snapshot", evidence_url),
        ("Recorded pip", "22.0.2", "Historical setup snapshot", evidence_url),
        ("Pinned Research revision", BASELINE, "Accepted source pin", f"{REPO}/commit/{BASELINE}"),
        ("Measured environment enforcement", "NOT_RUN", "No approved workloads in this data snapshot", None),
    ]
    add("13_Environment", "Recorded compute environment",
        "The historical setup manifest provides context. Each measured trial will carry its own current manifest.",
        "field value scope evidence_url", env)

    benchmark_map = {row["id"]: row for row in manifest["benchmarks"]}
    blocked = [
        ("DATE", row["benchmark_id"], row["architecture_id"], "All DATE methods", "II and runtime", "BLOCKED",
         ", ".join(row["blockers"]), benchmark_map[row["benchmark_id"]]["input_blocker"],
         "Research audit", "Verify run-linked graph, author revisions, hardware and protocol.", CLOSURE_URL)
        for row in configurations
    ]
    blocked += [
        ("COMMON_VM", None, None, "PathSeeker", "II and runtime", "BLOCKED",
         "AUTHOR_IMPLEMENTATION", "No authenticated runnable author revision and entry point.",
         "Research audit", "Obtain author artifact and authenticate its revision.", CLOSURE_URL),
        ("COMMON_VM", None, None, "Author + Research", "II and runtime", "BLOCKED",
         "COMPARISON_CONTRACT", "No independently approved matched graph and output contract.",
         "Engineering / research review", "Approve a row-specific input, architecture and measurement contract.", CLOSURE_URL),
    ]
    add("14_Blockers", "Configuration and baseline blockers", "All 44 DATE configurations are blocked.",
        "scope benchmark_id architecture tool metric status blocked_by evidence_gap owner next_action evidence_url",
        blocked, csv_name="blocked_rows.csv")
    evidence = [
        ("date-2023", "Publication", PAPER, None, manifest["paper"].get("pdf_sha256"), None, None, None, "Stage 5A", "PUBLISHED"),
        ("date-transcription", "Reviewed CSV", f"{REPO}/blob/{CLOSURE}/{STAGE}/PAPER_REFERENCE_RESULTS.csv",
         CLOSURE, digest(source_csv), None, None, None, "Stage 5A", "AUDIT_APPROVED"),
        ("stage5a-manifest", "Reviewed graph manifest", f"{REPO}/blob/{CLOSURE}/{STAGE}/benchmark_manifest.json",
         CLOSURE, digest(source_manifest), None, None, None, "Stage 5A", "AUDIT_APPROVED"),
        ("stage5a-closure", "Independent review closeout", CLOSURE_URL,
         CLOSURE, digest(closure), None, None, None, "Stage 5A", "AUDIT_APPROVED"),
        ("current-env-report", "VM smoke evidence", manifest["vm_setup_evidence"]["source"],
         ENV, digest(env_report), None, None, None, "G2", "PENDING_FORMAL_RECORDING"),
        ("initial-env-manifest", "Recorded dependency and host manifest", evidence_url,
         ENV, digest(env_manifest), None, None, None, "G2", "HISTORICAL"),
        ("workbook-reference", "Read-only layout reference", SAMPLE,
         None, None, None, None, None, "Reporting", "READ_ONLY"),
    ]
    add("15_Evidence_Index", "Evidence sources and hashes", "Publication, research audit and environment evidence remain separately scoped.",
        "evidence_id type url revision sha256 license run_or_candidate retrieved_utc review_gate verification", evidence)
    add("16_Run_Queue", "Approved production queue",
        "No trials released. Hard deadline 14 Dec 2026 13:30:29 ICT; flush reserve starts 13:10:29. See 14_Blockers.",
        "trial_id order cohort candidate_id mapper status deadline_utc reason")
    dictionary = [
        ("Blank", None, "Unobserved, unavailable or inapplicable. Read the scope and status alongside the field."),
        ("Zero", "Count", "An observed absence for the stated population, such as zero released trials."),
        ("II", "Cycles", "Initiation interval. Smaller is better only under an equivalent contract."),
        ("Author minus Research", "Cycles", "Positive means the Research implementation achieves a smaller II on a valid matched pair."),
        ("II improvement", "%", "100 × (author II − Research II) ÷ author II on a valid matched pair with a positive author II."),
        ("Speedup", "Ratio", "Author time ÷ Research time, for matched contracts and positive measured runtimes."),
        ("Runtime", "Seconds", "End-to-end mapping wall time in the new VM cohort. Historical printed runtime stays in 02_Published_DATE_2023."),
        ("Runtime IQR", "Seconds", "75th minus 25th percentile for the defined eligible samples."),
        ("Peak RSS", "KiB", "Reported maximum resident memory under the trial instrumentation."),
        ("LB and UB", "Cycles", "Lower and upper bounds scoped to the recorded model and proof or witness."),
        ("Optimality gap", "Cycles or %", "UB − LB. Relative gap is 100 × (UB − LB) ÷ UB when bounds are valid and UB is positive."),
        ("TIMEOUT", None, "Censored by the time budget. Infeasibility is unproven."),
        ("II_LIMIT_REACHED", None, "Search stopped at the II cap. Infeasibility beyond the cap is unproven."),
        ("BLOCKED", None, "A required provenance, compatibility or review gate is open."),
        ("NOT_RUN", None, "No measured process was started for the stated record."),
        ("PUBLISHED_DATE_2023", None, "Published reference data copied from the approved transcription."),
        ("AUTHOR_COMMON_VM", None, "New author-implementation measurements on the designated VM."),
        ("RESEARCH_COMMON_VM", None, "New accepted Research measurements on the designated VM."),
        ("INDEPENDENT_EVALUATION", None, "For public graph inputs without DATE run identity. Comparisons still require a matched contract."),
        ("Raw graph hashes", "SHA-256", "Hashes from the approved manifest. Role names map to the listed raw paths."),
        ("Normalized counts", "Nodes / edges", "Only the manifest projection when shown. This count projection leaves graph-level equivalence unresolved."),
    ]
    add("17_Data_Dictionary", "Metric and status definitions", "Use the cohort, eligibility and proof scope with every numeric result.",
        "field unit definition", dictionary)
    reviews = [
        ("Stage 5A", REVIEWED, "Independent reviewer", "APPROVED", 94, "Research audit only",
         "No DATE-input release or PathSeeker release.", CLOSURE_URL),
        ("G0", None, "Engineering operator", "PASS", None, "VM, access and execution conditions",
         "Use the current engineering status ledger for the access outcome.", None),
        ("G2", ENV, "Independent environment reviewer", "PASS_G2_SCOPE", 92, "Environment remediation",
         "Independent static review recommends acceptance with zero HIGH/CRITICAL. VM runner suite passed 33/33 on cgra. MEDIUM trust-anchor/test-hash limitation remains; this does not release benchmark execution.", f"{REPO}/commit/{ENV}"),
        ("G3", None, "Independent reviewer", "BLOCKED", None, "Matched input and comparison contract",
         "No approved matched pair.", None),
        ("G4", "7a28625c3f79db7cc23b9515c4800d24c72d8081", "Independent reviewer", "CHANGES_REQUIRED", 81, "Runner candidate review",
         "Review found one HIGH and one MEDIUM. Follow-up candidate addresses both and passed 36/36 schema tests on cgra; fresh review is pending. No production dispatch is qualified, independent witness validation is absent, and cgroup hard limits are unavailable.", f"{REPO}/blob/codex/overnight-benchmark/docs/overnight/RUNNER_INDEPENDENT_REVIEW.md"),
        ("G5", None, "Independent reviewer", "BLOCKED_NOT_RUN", None, "VM pilot",
         "G2 formal recording, G3 contract, G4 review and delegated hard resource controls are required before pilot launch.", None),
        ("G6", None, "Engineering operator", "NOT_RUN", None, "Measured trials",
         "No reviewed queue was released.", None),
    ]
    add("18_Review_Gates", "Review decisions by scope",
        "Each verdict applies to the specific revision and scope shown.",
        "gate input_sha reviewer decision score scope remaining_limit evidence_url", reviews)

    for table in work:
        if filename := table.get("csv_name"):
            dump_csv(out / filename, table["headers"], table["rows"])
    return work


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_repo", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    tables = make_tables(args.source_repo, args.output, args.as_of)
    args.model.write_text(json.dumps(tables, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

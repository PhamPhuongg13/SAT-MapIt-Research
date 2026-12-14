"""Extract Stage 5A snapshot plus real VM G5/G6 trial artifacts into workbook and CSV exports."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess

from ingest_trials import load_queue_records, quartile_iqr


REPO = "https://github.com/PhamPhuongg13/SAT-MapIt-Research"
CLOSURE = "c8343553d1029b19d668d798c1c1b8c3abd0776c"
REVIEWED = "b034ac5d31b0089cce417699fc9a1a08b6cb2293"
ENV = "6700048d2b7d597d9f98631a5532988383aacdd1"
BASELINE = "120fe154d80eab7caf987bde697bdff957aae1ff"
G3_REV = "2ff14ea4fb17499456f41cbb01a164a24f0e197e"
G4_REV = "42ac76853289a967f179b985f5ccf3e116ab0be0"
G3_V2_REV = "caa6426717dd48e3a8141fc13b390eee6d1ad2b5"
START = "2026-12-14T02:00:29Z"
DEADLINE = "2026-12-14T06:30:29Z"
STAGE = "docs/05_paper_reproduction"
SAMPLE = "https://docs.google.com/spreadsheets/d/1kjYyijnKWSyOoYZlb2Vy-v7TptAxPYqY6DvuhjEoXcA/edit"
PAPER = "https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=5"
CCF = "https://github.com/MPSLab-ASU/ccf"
CLOSURE_URL = f"{REPO}/blob/{CLOSURE}/{STAGE}/STAGE5A_CLOSURE_REPORT.md"

GRAPH_METRICS = {
    "stringsearch1": {"nodes": 15, "edges": 17, "RecMII": 2, "ResMII": 1},
    "bit-count1": {"nodes": 6, "edges": 7, "RecMII": 3, "ResMII": 1},
    "reverse-bits1": {"nodes": 9, "edges": 10, "RecMII": 3, "ResMII": 1},
    "gsm1": {"nodes": 14, "edges": 20, "RecMII": 3, "ResMII": 1},
    "sha-transform1": {"nodes": 25, "edges": 29, "RecMII": 2, "ResMII": 2},
    "sha11": {"nodes": 25, "edges": 33, "RecMII": 8, "ResMII": 2},
}
ELIGIBLE_V2_PREFIXES = {
    "benchmarks/StringSearch/stringsearch1",
    "benchmarks/BitCount/bit_count1",
    "benchmarks/ReverseBits/ReverseBits1",
    "benchmarks/GSM/gsm1",
    "benchmarks/SHA1/sha_transform1",
    "benchmarks/SHA2/sha11",
}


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


def infer_decimals(headers, rows, float_fields=None):
    float_fields = float_fields or set()
    widths = []
    for row in rows:
        w = []
        for idx, val in enumerate(row):
            h = headers[idx]
            if isinstance(val, float):
                w.append(3 if h in float_fields or h.endswith("_s") or h.endswith("_pct") else 2)
            else:
                w.append(None)
        widths.append(w)
    return widths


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
        eligible_v2 = prefix in ELIGIBLE_V2_PREFIXES
        extra = {}
        if eligible_v2:
            extra = {
                "review_scope": "Stage 5A 94/100 + G3 v2 Codex 96/100 (INDEPENDENT_EVALUATION only)",
                "decision": "ELIGIBLE_INDEPENDENT_EVALUATION (DATE BLOCKED)",
                "remaining_gap": "Eligible for INDEPENDENT_EVALUATION pre-RA vs Lite only; no DATE 2023 run identity.",
            }
        elif "isqrt321" in prefix:
            extra = {
                "review_scope": "G3 v2 Codex 96/100 (EXCLUDED)",
                "decision": "EXCLUDED_MULTIGRAPH_EDGE",
                "remaining_gap": "Contains duplicate ordered edge pair (dup=1); excluded by pre-RA unique-edge contract.",
            }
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
            **extra,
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


def summarize_comparisons(records):
    """Build 05_Comparison_II and 06_Comparison_Runtime rows across pre-RA and full-RA cohorts."""
    by_group = {}
    for rec in records:
        if rec["status"] == "NOT_RUN" and rec["phase"] != "production":
            continue
        author_key = "original" if str(rec.get("contract_id") or "").startswith("original-") else "lite"
        key = (rec["cohort"], rec["candidate_id"], rec["contract_id"], rec["R"], author_key)
        by_group.setdefault(key, {author_key: [], "research": []})
        if rec["mapper"] in (author_key, "research"):
            by_group[key][rec["mapper"]].append(rec)

    ii_rows = []
    rt_rows = []
    matched_eligible_pairs = 0
    wins = ties = losses = 0

    for (cohort, cand_id, contract_id, reg_count, author_key), tools in sorted(
        by_group.items(), key=lambda kv: (kv[0][0], kv[0][1] or "", kv[0][2] or "", -1 if kv[0][3] is None else kv[0][3], kv[0][4])
    ):
        gm = GRAPH_METRICS.get(cand_id, {"nodes": None, "edges": None, "RecMII": None, "ResMII": None})
        proven_lb = max(1, gm["RecMII"] or 1, gm["ResMII"] or 1) if gm["RecMII"] is not None else None
        author_label = "Original" if author_key == "original" else "Lite"

        stats = {}
        for m in (author_key, "research"):
            recs = tools[m]
            valid_recs = [r for r in recs if r["validation_status"] == "VALID_PRE_RA_WITNESS" and r["II"] is not None]
            executed_recs = [r for r in recs if r["status"] != "NOT_RUN"]
            censored_count = sum(1 for r in executed_recs if r["status"] in {"OOM", "TIMEOUT", "II_LIMIT"})
            iis = [r["II"] for r in valid_recs]
            ii_med, _ = quartile_iqr(iis)
            ii_val = int(round(ii_med)) if ii_med is not None else None
            success_walls = [r["wall_s"] for r in valid_recs if r["wall_s"] is not None]
            all_walls = [r["wall_s"] for r in executed_recs if r["wall_s"] is not None]
            med_s, iqr_s = quartile_iqr(success_walls)
            lbs = [r["LB"] for r in executed_recs if r["LB"] is not None]
            ubs = [r["UB"] for r in executed_recs if r["UB"] is not None]
            vars_list = [r["variables"] for r in valid_recs if r["variables"] is not None]
            clauses_list = [r["clauses"] for r in valid_recs if r["clauses"] is not None]
            calls_list = [r["SAT_calls"] for r in valid_recs if r["SAT_calls"] is not None]
            statuses = sorted({r["status"] for r in executed_recs}) or ["NOT_RUN"]
            stats[m] = {
                "II": ii_val,
                "LB": min(lbs) if lbs else None,
                "UB": max(ubs) if ubs else ii_val,
                "status": "/".join(statuses),
                "vars": vars_list[0] if vars_list else None,
                "clauses": clauses_list[0] if clauses_list else None,
                "SAT_calls": calls_list[0] if calls_list else None,
                "validated": len(valid_recs),
                "total": len(recs),
                "executed": len(executed_recs),
                "med_s": round(med_s, 3) if med_s is not None else None,
                "iqr_s": round(iqr_s, 3) if iqr_s is not None else None,
                "all_time_s": round(sum(all_walls), 3) if all_walls else None,
                "censored": censored_count,
            }

        a, r = stats[author_key], stats["research"]
        dual_valid = a["validated"] > 0 and r["validated"] > 0 and a["II"] is not None and r["II"] is not None
        is_prod = "production" in cohort
        scope_label = "full-RA" if author_key == "original" else "pre-RA"
        if dual_valid:
            delta = a["II"] - r["II"]
            pct = round(100.0 * delta / a["II"], 2) if a["II"] > 0 else None
            elig = True
            reason = f"Dual-validated {scope_label} achieved II ({a['validated']} {author_label}, {r['validated']} Research trials)"
            if is_prod:
                matched_eligible_pairs += 1
                if delta > 0:
                    wins += 1
                elif delta == 0:
                    ties += 1
                else:
                    losses += 1
        else:
            delta = None
            pct = None
            elig = False
            reason = f"Missing dual-validated pair ({author_label} valid={a['validated']}/{a['total']} [{a['status']}], Research valid={r['validated']}/{r['total']} [{r['status']}])"

        ii_rows.append([
            cohort, cand_id, contract_id, gm["nodes"], gm["edges"], 4, 4, reg_count, gm["RecMII"], gm["ResMII"], proven_lb,
            a["II"], None, a["UB"], a["status"], a["vars"], a["clauses"], a["SAT_calls"], a["validated"], a["total"], a["med_s"], a["iqr_s"],
            r["II"], r["LB"], r["UB"], r["status"], r["vars"], r["clauses"], r["SAT_calls"], r["validated"], r["total"], r["med_s"], r["iqr_s"],
            delta, pct, elig, reason,
        ])

        stratum = (f"{author_label} II={a['II']} vs Research II={r['II']}" if dual_valid else f"Unpaired ({a['status']} vs {r['status']})")
        rt_reason = (
            "runtime_comparable=false in full-RA contract (Original Z3+KMS partial physical RA vs Research PySAT g3 M_abstract full RA)"
            if author_key == "original"
            else "runtime_comparable=false in pre-RA contract (different search algorithms: Lite Z3+KMS vs Research PySAT g3 M_abstract)"
        )
        rt_rows.append([
            cohort, cand_id, contract_id, 4, 4, reg_count, stratum,
            a["med_s"], a["iqr_s"], a["validated"], a["executed"], a["all_time_s"], a["censored"],
            r["med_s"], r["iqr_s"], r["validated"], r["executed"], r["all_time_s"], r["censored"],
            None, False, rt_reason,
        ])

    summary = {
        "matched_eligible_pairs": matched_eligible_pairs,
        "wins": wins,
        "ties": ties,
        "losses": losses,
    }
    return ii_rows, rt_rows, summary


def make_tables(repo, out, as_of, raw_root=None):
    work = []

    def add(name, title, note, headers, rows=(), **kwargs):
        header = words(headers) if isinstance(headers, str) else headers
        rows = list(rows)
        assert all(len(row) == len(header) for row in rows), (name, len(header))
        if "decimals" not in kwargs and rows:
            kwargs["decimals"] = infer_decimals(header, rows, kwargs.pop("float_fields", set()))
        else:
            kwargs.pop("float_fields", None)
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

    p_rows = candidate_rows(manifest)
    p_headers = words(
        "benchmark_id paper_label jetc_suite_clue candidate_id official_source repo_url revision raw_paths source_url "
        "source_file source_function loop_selector compiler_note raw_nodes raw_edges normalized_nodes normalized_edges "
        "jetc_published_nodes jetc_published_edges jetc_published_loc raw_hashes normalized_digest transformation_trace "
        "paper_locator paper_url paper_link_evidence semantic_equivalence provenance_tier author_confirmation "
        "exact_DATE_input review_scope review_url decision remaining_gap historical_tree source_sha256 llvm_ir_path llvm_ir_sha256"
    )

    records = load_queue_records(raw_root) if raw_root else []
    prod_records = [r for r in records if r["phase"] == "production"]
    pilot_records = [r for r in records if r["phase"] == "pilot"]
    prod_started = [r for r in prod_records if r["status"] != "NOT_RUN"]
    prod_validated = [r for r in prod_records if r["validation_status"] == "VALID_PRE_RA_WITNESS"]
    pilot_started = [r for r in pilot_records if r["status"] != "NOT_RUN"]
    pilot_validated = [r for r in pilot_records if r["validation_status"] == "VALID_PRE_RA_WITNESS"]

    ii_rows, rt_rows, cmp_summary = summarize_comparisons(records)

    dashboard = [
        ("Snapshot UTC", as_of, "As of workbook generation."),
        ("Window", "14 Dec 2026 09:00:29–13:30:29 ICT", "02:00:29Z to 06:30:29Z. Final 20 minutes reserved for stop and checkpoint."),
        ("Overnight ID", "sat-mapit-20261214", "4.5-hour quota-efficient research orchestrator run."),
        ("Stage 5A audit", "APPROVED / 94 of 100", "Scope limited to research audit. All 44 DATE rows remain BLOCKED."),
        ("G2 Environment review", "PASS / 92 of 100", "Commit 6700048; delegated cgroup v2 user@1002.service/app.slice verified on cgra."),
        ("G3 Comparison contract", "APPROVED / 93 (v1), 96 (v2), 100 (Full-RA)", "INDEPENDENT_EVALUATION pre-RA (Codex 96/100) and Original Full-RA R=4,10 (Codex 100/100)."),
        ("G4 Runner/supervisor", "APPROVED / 95 of 100", "Commit 42ac7685 with external witness validation; 47/47 VM tests + 8/8+3/3 contract tests."),
        ("G5 Pilot", "PASS", f"{len(pilot_started)} pilot attempts executed, {len(pilot_validated)} VALID_PRE_RA_WITNESS (Stage 2 OOM recorded separately)."),
        ("Published DATE rows", len(published), "Source: 02_Published_DATE_2023 (untouched reference)."),
        ("DATE configurations blocked", len(configurations), "One blocker row per paper configuration in 14_Blockers."),
        ("DATE input graphs verified", sum(row["exact_DATE_input"] == "YES" for row in p_rows), "Zero verified DATE inputs."),
        ("Production trials started (INDEPENDENT_EVALUATION)", len(prod_started), f"Total queued production rows: {len(prod_records)}; NOT_RUN: {len(prod_records) - len(prod_started)}."),
        ("Production trials validated", len(prod_validated), "Independently verified by check_contract.py (pre-RA) and check_ra_witness.py (full-RA)."),
        ("Eligible matched II pairs (production)", cmp_summary["matched_eligible_pairs"],
         f"Research vs Author II across pre-RA (Lite) & full-RA (Original R=4/10) groups (win/tie/loss): {cmp_summary['wins']}/{cmp_summary['ties']}/{cmp_summary['losses']}."),
        ("Eligible matched runtime pairs", 0, "runtime_comparable=false across pre-RA and full-RA contracts (different search/RA algorithms)."),
        ("PathSeeker", "BLOCKED", "No authenticated runnable author revision and entry point."),
    ]
    add("00_Dashboard", "SAT-MapIt benchmark status",
        "All 44 DATE configs and PathSeeker remain BLOCKED. New measurements belong strictly to INDEPENDENT_EVALUATION.",
        "measure value interpretation", dashboard)
    add("01_Benchmark_Provenance", "Benchmark input provenance",
        "All 11 published DATE inputs are unresolved. Six official Lite fixtures are eligible strictly for INDEPENDENT_EVALUATION.",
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
        "Historical numbers and statuses as printed. Never mixed into new common-VM ratios.",
        inputs.fieldnames, [[parse(key, row[key]) for key in inputs.fieldnames] for row in published],
        decimals=widths)
    (out / "published_date_2023.csv").write_bytes(source_csv)

    # 03_Author_Reproduction
    has_original = any(r["mapper"] == "original" and r["status"] != "NOT_RUN" for r in records)
    author_rows = [
        *([] if has_original else [("Original March 2023", manifest["pins"]["original_historical_graphs"]["commit"], "NOT_RUN", "Historical setup smoke only.", None, None, None, None, None, None, None, None)]),
        ("Original HEAD", manifest["pins"]["original_head"]["commit"], "NOT_RUN", "Historical setup smoke on native fixture only.", None, None, None, None, None, None, None, None),
        ("RAMP v1.00", manifest["pins"]["ccf_v1.00"]["commit"], "NOT_RUN", "Historical setup smoke only.", None, None, None, None, None, None, None, None),
        ("RAMP v2.0", manifest["pins"]["ccf_v2.0"]["commit"], "NOT_RUN", "Historical setup smoke only.", None, None, None, None, None, None, None, None),
        ("PathSeeker", None, "BLOCKED", "Authenticated author revision and entry point missing.", None, None, None, None, None, None, None, None),
    ]
    by_author = {}
    for rec in records:
        if rec["mapper"] in ("lite", "original") and rec["status"] != "NOT_RUN":
            by_author.setdefault((rec["mapper"], rec["cohort"], rec["candidate_id"], rec["R"]), []).append(rec)
    for (mapper, cohort, cand_id, reg_count), grp in sorted(
        by_author.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2] or "", -1 if kv[0][3] is None else kv[0][3])
    ):
        valid = [r for r in grp if r["validation_status"] == "VALID_PRE_RA_WITNESS"]
        ii_med, _ = quartile_iqr([r["II"] for r in valid if r["II"] is not None])
        t_med, _ = quartile_iqr([r["wall_s"] for r in valid if r["wall_s"] is not None])
        if mapper == "original":
            author_rows.append((
                "Original March 2023", manifest["pins"]["original_historical_graphs"]["commit"],
                "MAPPED" if len(valid) == len(grp) else "/".join(sorted({r["status"] for r in grp})),
                f"Not a DATE input; R={reg_count} physical RA+assembly.",
                cohort, cand_id, f"4x4 torus (R={reg_count})", "600s / II<=50", "Original full-RA",
                len(valid), int(round(ii_med)) if ii_med is not None else None,
                round(t_med, 3) if t_med is not None else None,
            ))
        else:
            author_rows.append((
                "Lite", manifest["pins"]["lite"]["commit"],
                "MAPPED" if len(valid) == len(grp) else "/".join(sorted({r["status"] for r in grp})),
                "Not a DATE input; pre-RA placement only.",
                cohort, cand_id, "4x4 torus", "4000s / II<=50", "M_abstract pre-RA",
                len(valid), int(round(ii_med)) if ii_med is not None else None,
                round(t_med, 3) if t_med is not None else None,
            ))
    add("03_Author_Reproduction", "Author implementations",
        "All new Lite and Original runs belong strictly to INDEPENDENT_EVALUATION. RAMP/PathSeeker remain unexecuted or BLOCKED.",
        "mapper revision state remaining_gap cohort candidate_id architecture trial_policy scope valid_trials achieved_ii median_time_s",
        author_rows, float_fields={"median_time_s"})

    # 04_Research_Results
    res_rows = []
    by_res = {}
    for rec in records:
        if rec["mapper"] == "research" and rec["status"] != "NOT_RUN":
            by_res.setdefault((rec["cohort"], rec["candidate_id"], rec["cli_tool"], rec["R"]), []).append(rec)
    for (cohort, cand_id, tool, reg_count), grp in sorted(
        by_res.items(), key=lambda kv: (kv[0][0], kv[0][1] or "", kv[0][2] or "", -1 if kv[0][3] is None else kv[0][3])
    ):
        valid = [r for r in grp if r["validation_status"] == "VALID_PRE_RA_WITNESS"]
        lbs = [r["LB"] for r in grp if r["LB"] is not None]
        ubs = [r["UB"] for r in grp if r["UB"] is not None]
        t_med, _ = quartile_iqr([r["wall_s"] for r in valid if r["wall_s"] is not None])
        if t_med is None:
            t_med, _ = quartile_iqr([r["wall_s"] for r in grp if r["wall_s"] is not None])
        statuses = "/".join(sorted({r["status"] for r in grp}))
        proofs = "/".join(sorted({r["proof_scope"] or r["status"] for r in grp}))
        w_sha = valid[0]["witness_sha256"] if valid else None
        reg_tag = f" (R={reg_count})" if reg_count is not None else ""
        res_rows.append((
            BASELINE, statuses, f"M_abstract ({tool}){reg_tag}",
            min(lbs) if lbs else None, max(ubs) if ubs else None,
            proofs, f"{cand_id}{reg_tag} | {cohort} ({len(valid)}/{len(grp)} valid)", w_sha,
            round(t_med, 3) if t_med is not None else None,
        ))
    if not res_rows:
        res_rows.append((BASELINE, "NOT_RUN", "M_abstract", None, None, None, None, None, None))
    add("04_Research_Results", "Accepted Research algorithm",
        "Stage 4 accepted source (120fe154) unmodified. Stage 2 pilot OOM and Stage 4 runs kept strictly separated.",
        "revision status model lower_bound upper_bound proof_status witness_scope witness_sha256 runtime_s",
        res_rows, float_fields={"runtime_s"})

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
    add("05_Comparison_II", "Matched initiation interval",
        "Paired validated achieved II under INDEPENDENT_EVALUATION pre-RA contract. Pilot and production cohorts separated.",
        [field for _, fields in ii_groups for field in fields], ii_rows,
        groups=[[group, len(fields)] for group, fields in ii_groups],
        csv_name="comparison_ii.csv", float_fields={"author_median_s", "author_IQR_s", "research_median_s", "research_IQR_s", "improvement_pct"})
    add("06_Comparison_Runtime", "Matched mapping time",
        "Measured wall times reported transparently; speedup ratios intentionally blank because runtime_comparable=false.",
        [field for _, fields in time_groups for field in fields], rt_rows,
        groups=[[group, len(fields)] for group, fields in time_groups],
        csv_name="comparison_runtime.csv",
        float_fields={"author_median_s", "author_IQR_s", "author_all_attempt_time_s", "research_median_s", "research_IQR_s", "research_all_attempt_time_s"})

    # 07_Optimality
    opt_rows = []
    for r in records:
        if r["status"] == "NOT_RUN":
            continue
        gm = GRAPH_METRICS.get(r["candidate_id"], {})
        lb, ub = r["LB"], r["UB"]
        gap = (ub - lb) if (lb is not None and ub is not None) else None
        gap_pct = round(100.0 * gap / ub, 2) if (gap is not None and ub and ub > 0) else None
        opt_rows.append([
            r["run_id"], r["cli_tool"], r["model"],
            r["proof_scope"] or ("Unproven upper bound only" if r["mapper"] == "lite" else r["status"]),
            gm.get("RecMII"), gm.get("ResMII"), r["mii"], lb, ub, gap, gap_pct,
            json.dumps(r["examined_ii"]) if r["examined_ii"] else None,
            r["witness_sha256"], None, None, round(r["wall_s"], 3) if r["wall_s"] is not None else None,
            r["stop_reason"] or r["status"],
        ])
    add("07_Optimality", "Optimality bounds and proof scope",
        "SAT != optimal; OOM/timeout != UNSAT. Lite does not certify lower bounds.",
        "run_id mapper model proof_domain RecMII ResMII initial_lb final_lb valid_ub gap_cycles gap_pct fixed_II_outcomes proof_evidence first_feasible_s best_feasible_s proof_s termination",
        opt_rows, float_fields={"gap_pct", "proof_s"})

    # 08_SAT_Metrics
    sat_rows = []
    for r in records:
        if r["status"] == "NOT_RUN":
            continue
        sat_rows.append([
            r["run_id"], r["cli_tool"],
            "PySAT g3 M_abstract CNF" if r["mapper"] == "research" else "Z3 SMT (counters uninstrumented)",
            r["variables"], None, r["clauses"], r["SAT_calls"], r["unsat_calls"],
            1 if r["status"] == "UNKNOWN" else (0 if r["mapper"] == "research" and r["SAT_calls"] is not None else None),
            None,
            round(r["sat_time_s"], 3) if r.get("sat_time_s") is not None else (round(r["wall_s"], 3) if r["wall_s"] is not None else None),
            round(r["ra_time_s"], 3) if r.get("ra_time_s") is not None else None,
            r["peak_rss_KiB"],
        ])
    add("08_SAT_Metrics", "Solver counters and timing",
        "Lite/Original Z3 counters remain blank/uninstrumented (never fabricated as zero). Peak RSS from cgroup memory.peak.",
        "run_id mapper metric_scope variables constraints CNF_clauses SAT_calls UNSAT_calls UNKNOWN_calls encoding_s solve_s register_allocation_s peak_rss_KiB",
        sat_rows, float_fields={"solve_s", "register_allocation_s"})

    add("09_Ablation_Study", "Ablation study", "NOT_RUN. No independently approved ablation variant.",
        "variant_sha factor hypothesis input_id contract_id seed result evidence")
    ra_rows = []
    for r in records:
        if r.get("is_full_ra") and r["status"] != "NOT_RUN":
            ra_rows.append([
                r["run_id"], r["attempt_id"], r["cli_tool"], r["II"],
                r["witness_sha256"], r["witness_sha256"],
                r.get("ra_status") or r["status"], r["R"],
                r["stop_reason"] if r["status"] != "MAPPED" else None,
                r.get("mappings_tested"),
                r["stop_reason"] if r["status"] in ("OOM", "TIMEOUT", "II_LIMIT", "UNKNOWN") else None,
                round(r["ra_time_s"], 3) if r.get("ra_time_s") is not None else None,
                r["II"], r["proof_scope"] or r["model"],
            ])
    add("10_Register_Allocation", "Register allocation by attempt",
        "Pre-RA trials have RA out of scope; full-RA trials (Original 4c2b0945 vs Research Stage 4 M_abstract at R in {4, 10}) are listed here.",
        "run_id attempt_id mapper II placement_sha256 witness_sha256 RA_status registers coloring_failure retries block_reason RA_time_s final_II proof_scope",
        ra_rows, float_fields={"RA_time_s"})

    # 11_Raw_Trials
    raw_headers = words(
        "run_id attempt_id cohort candidate_id graph_sha256 mapper revision binary_sha256 adapter_sha256 architecture "
        "adjacency_sha256 R OR model contract_id config_sha256 seed seed_policy trial_index trial_order timeout_s command "
        "vm_identity environment_sha256 started_utc ended_utc exit_code status II LB UB variables clauses SAT_calls "
        "wall_s cpu_s peak_rss_KiB encoding_s solve_s RA_s time_to_incumbent_s time_to_proof_s stop_reason stdout_path "
        "stdout_sha256 stderr_path stderr_sha256 witness_path witness_sha256 validation_status ii_eligible runtime_eligible manifest_url"
    )
    raw_rows = []
    for r in records:
        raw_rows.append([
            r["run_id"], r["attempt_id"], r["cohort"], r["candidate_id"], r["graph_sha256"],
            r["cli_tool"], r["revision"], r["binary_sha256"], r["adapter_sha256"], r["architecture"],
            r["adjacency_sha256"], r["R"], r["OR"], r["model"], r["contract_id"], r["config_sha256"],
            r["seed"], r["seed_policy"], r["trial_order"], r["trial_order"], r["timeout_s"], r["command"],
            r["vm_identity"], r["environment_sha256"], r["started_utc"], r["ended_utc"], r["exit_code"], r["status"],
            r["II"], r["LB"], r["UB"], r["variables"], r["clauses"], r["SAT_calls"],
            round(r["wall_s"], 3) if r["wall_s"] is not None else None,
            round(r["cpu_s"], 3) if r["cpu_s"] is not None else None,
            r["peak_rss_KiB"], None,
            round(r["sat_time_s"], 3) if r.get("sat_time_s") is not None else None,
            round(r["ra_time_s"], 3) if r.get("ra_time_s") is not None else None,
            None, None, r["stop_reason"],
            f"raw/{r['run_id']}/stdout.log" if r["stdout_sha256"] else None, r["stdout_sha256"],
            f"raw/{r['run_id']}/stderr.log" if r["stderr_sha256"] else None, r["stderr_sha256"],
            f"raw/{r['run_id']}/placement-witness.json" if r["witness_sha256"] else None, r["witness_sha256"],
            r["validation_status"], r["ii_eligible"], r["runtime_eligible"], r["manifest_rel"],
        ])
    add("11_Raw_Trials", "Measured trial records",
        "Complete immutable trial ledger across pilot and production releases on cgra (including NOT_RUN and OOM).",
        raw_headers, raw_rows, csv_name="raw_trials.csv", float_fields={"wall_s", "cpu_s", "solve_s", "RA_s"})
    (out / "raw_trials.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8"
    )

    # 12_Witness_Validation
    val_rows = []
    for r in records:
        if r["witness_sha256"] is None and r["validation_status"] == "NOT_EVALUATED":
            continue
        passed = r["validation_status"] == "VALID_PRE_RA_WITNESS"
        verdict = "PASS" if passed else ("FAIL" if r["validation_status"] == "INVALID_WITNESS" else "NOT_EVALUATED")
        if r.get("is_full_ra"):
            reg_col = verdict
            alloc_col = verdict
            opt_col = "M_abstract RA + min-II check" if r["mapper"] == "research" else "Physical registers + assembly return check"
            checker = "check_ra_witness.py"
        else:
            reg_col = "OUT_OF_SCOPE (pre-RA)"
            alloc_col = "OUT_OF_SCOPE (pre-RA)"
            opt_col = "M_abstract fixed-II check" if r["mapper"] == "research" else "N/A"
            checker = "check_contract.py (e49ed4de)"
        val_rows.append([
            r["run_id"], r["validator_sha256"], r.get("validator_scope") or "pre-RA M_abstract (Stage 2 fixed_ii_reference)",
            verdict, verdict, verdict, verdict,
            "OUT_OF_SCOPE (direct links)", reg_col, alloc_col,
            verdict, opt_col,
            r["validation_status"], r["witness_sha256"], r["stop_reason"], checker,
        ])
    add("12_Witness_Validation", "Witness validation by property",
        "Independent external validation via pinned check_contract.py (pre-RA) and check_ra_witness.py (full-RA).",
        "run_id validator_sha scope node_coverage uniqueness PE_occupancy dependency_timing routing registers allocation output_integrity optimality_proof validation_status witness_sha256 error reviewer",
        val_rows, csv_name="witness_validation.csv")

    evidence_url = f"{REPO}/blob/{ENV}/docs/cgra_environment_setup/environment/ENVIRONMENT_MANIFEST.txt"
    env = [
        ("Recorded setup host", "cgra", "VM host", evidence_url),
        ("Recorded OS", "Ubuntu 22.04.5 LTS (kernel 6.8.0-1077-gcp)", "VM host", evidence_url),
        ("Recorded processor", "Intel Xeon Platinum 8581C", "VM host", evidence_url),
        ("Recorded vCPU", 8, "VM host", evidence_url),
        ("Recorded memory", "15 GiB (0 swap)", "VM host", evidence_url),
        ("Pinned Research revision", BASELINE, "Accepted Stage 4 source pin (src/ unmodified)", f"{REPO}/commit/{BASELINE}"),
        ("Pinned Lite revision", manifest["pins"]["lite"]["commit"], "Author public pre-RA baseline", manifest["pins"]["lite"]["url"]),
        ("Delegated cgroup v2 controls", "user@1002.service/app.slice: memory.max=8 GiB, memory.swap.max=0, pids.max=64, cpu_id=0",
         "Verified on cgra via systemd user delegation + sched_setaffinity", None),
        ("Runner & validator revisions", f"supervisor={G4_REV[:8]}, adapter/validator=e49ed4de", "Independent reviews 95/100 and 96/100", None),
    ]
    add("13_Environment", "Recorded compute environment",
        "Measured trials enforced under single-vCPU pinning and delegated 8 GiB cgroup v2 hard memory limit.",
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
        ("INDEPENDENT_EVALUATION", "sqrt", "4x4 torus", "Lite + Research", "II", "EXCLUDED",
         "DUPLICATE_ORDERED_EDGE", "isqrt321 contains duplicate ordered edge pair (dup=1); excluded by pre-RA unique-edge contract.",
         "G3 review", "Requires multigraph contract extension if evaluated separately.", None),
    ]
    add("14_Blockers", "Configuration and baseline blockers",
        "All 44 DATE configurations, PathSeeker, and isqrt321 remain blocked/excluded.",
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
         ENV, digest(env_report), None, None, None, "G2", "PASS_G2_SCOPE"),
        ("initial-env-manifest", "Recorded dependency and host manifest", evidence_url,
         ENV, digest(env_manifest), None, None, None, "G2", "HISTORICAL"),
        ("g3-review", "G3 v1 contract review (93/100)", f"{REPO}/blob/{G4_REV}/docs/overnight/g3/G3_INDEPENDENT_REVIEW.md",
         G3_REV, None, None, "v1 rows", None, "G3", "APPROVED"),
        ("g3-v2-codex-review", "G3 v2 + Stage 4 Codex review (96/100)", f"{REPO}/blob/agy/overnight-20261214/docs/overnight/G3_V2_CODEX_INDEPENDENT_REVIEW.md",
         G3_V2_REV, None, None, "v2 6 rows", None, "G3", "APPROVED"),
        ("g3-ra-codex-review", "G3 Full-RA Original vs Stage 4 Codex review (100/100)", f"{REPO}/blob/agy/overnight-20261214/docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW_V4.md",
         "02a5d164f87adfe7464a13f1c4ccb61572ba2814", None, None, "original_ra_candidate (R=4,10)", None, "G3-RA", "APPROVED"),
        ("g4-review", "G4 supervisor + validator review (95/100)", f"{REPO}/blob/agy/overnight-20261214/docs/overnight/RUNNER_INDEPENDENT_REVIEW.md",
         G4_REV, None, None, "supervisor.py", None, "G4", "APPROVED"),
        ("workbook-reference", "Read-only layout reference", SAMPLE,
         None, None, None, None, None, "Reporting", "READ_ONLY"),
    ]
    add("15_Evidence_Index", "Evidence sources and hashes", "Publication, research audit, engineering gates, and trial evidence.",
        "evidence_id type url revision sha256 license run_or_candidate retrieved_utc review_gate verification", evidence)

    queue_rows = [
        [r["attempt_id"], r["trial_order"], r["cohort"], r["candidate_id"], r["cli_tool"], r["status"], DEADLINE,
         r["stop_reason"] or ("Completed" if r["status"] != "NOT_RUN" else "Halted before dispatch (prior OOM or deadline)")]
        for r in records
    ]
    add("16_Run_Queue", "Executed and remaining queue",
        "Hard deadline 14 Dec 2026 13:30:29 ICT; flush reserve starts 13:10:29 ICT.",
        "trial_id order cohort candidate_id mapper status deadline_utc reason", queue_rows)

    dictionary = [
        ("Blank", None, "Unobserved, unavailable or inapplicable. Read the scope and status alongside the field."),
        ("Zero", "Count", "An observed absence for the stated population, such as zero verified DATE inputs."),
        ("II", "Cycles", "Initiation interval. Smaller is better only under an equivalent contract."),
        ("Author minus Research", "Cycles", "Positive means Research achieves a smaller II on a dual-validated pair."),
        ("II improvement", "%", "100 × (author II − Research II) ÷ author II on a valid matched pair."),
        ("Speedup", "Ratio", "Intentionally blank when runtime_comparable=false."),
        ("Runtime", "Seconds", "Measured end-to-end execution_wall_seconds inside cgroup on cgra."),
        ("Peak RSS", "KiB", "Derived from Linux cgroup v2 memory.peak // 1024."),
        ("OOM", None, "Killed cleanly by cgroup memory.max=8 GiB (memory.swap.max=0)."),
        ("INDEPENDENT_EVALUATION", None, "Public Lite DFGs without DATE 2023 run identity."),
    ]
    add("17_Data_Dictionary", "Metric and status definitions", "Use the cohort, eligibility and proof scope with every numeric result.",
        "field unit definition", dictionary)

    reviews = [
        ("Stage 5A", REVIEWED, "Independent reviewer", "APPROVED", 94, "Research audit only", "No DATE-input or PathSeeker release.", CLOSURE_URL),
        ("G0", None, "AGY Master Orchestrator", "APPROVED", None, "VM, access, delegated cgroup v2", "Verified user@1002.service/app.slice on cgra.", None),
        ("G2", ENV, "Independent environment reviewer", "PASS_G2_SCOPE", 92, "Environment remediation", "33/33 VM tests passed.", f"{REPO}/commit/{ENV}"),
        ("G3 v1", G3_REV, "Independent AGY G3 Reviewer", "APPROVED", 93, "Pre-RA contract (3 rows)", "runtime_comparable=false; paper_input_verified=false.", None),
        ("G3 v2", G3_V2_REV, "Independent Codex Reviewer (gpt-6.2-sol)", "APPROVED", 96, "Stage 4 pre-RA + 6 rows", "243 reference checks + real roundtrip; isqrt321 excluded.", None),
        ("G3 Full-RA", "02a5d16", "Independent Codex Reviewer (gpt-6.2-sol)", "APPROVED", 100, "Original 4c2b0945 vs Stage 4 RA (R=4,10)", "42 legacy artifacts verified; 3/3 unittest OK.", None),
        ("G4", G4_REV, "Independent AGY G4 Reviewer", "APPROVED", 95, "Supervisor + external witness validator", "47/47 VM tests passed on cgra.", None),
        ("G5", "00b6aa3e", "AGY Independent Pilot Verifier", "PASS", None, "Live VM pilot on stringsearch1", "Both Lite and Research Stage 4 validated II=2; Stage 2 OOM preserved.", None),
        ("G6", None, "AGY Master Orchestrator", "EXECUTED", None, "INDEPENDENT_EVALUATION queue on cgra", "See 11_Raw_Trials and 16_Run_Queue for completed vs OOM/NOT_RUN.", None),
    ]
    add("18_Review_Gates", "Review decisions by scope",
        "Each verdict applies to the exact pinned revision and scope shown.",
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
    parser.add_argument("--raw-root", type=Path, default=None)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    raw_root = args.raw_root if args.raw_root is not None else (args.output / "raw")
    tables = make_tables(args.source_repo, args.output, args.as_of, raw_root=raw_root)
    args.model.write_text(json.dumps(tables, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

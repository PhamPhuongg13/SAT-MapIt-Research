"""WP20: Seeded, reproducible structural benchmark suite generator (Families A-D)."""

import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs/master_research/20261217t0736z/wp20_suite"


def make_grid(rows, cols, *, torus=False, king=False, directed_asym=False):
    conn = {r * cols + c: set() for r in range(rows) for c in range(cols)}
    deltas = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if king:
        deltas += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    for r in range(rows):
        for c in range(cols):
            u = r * cols + c
            for dr, dc in deltas:
                if torus:
                    nr, nc = (r + dr) % rows, (c + dc) % cols
                else:
                    nr, nc = r + dr, c + dc
                    if not (0 <= nr < rows and 0 <= nc < cols):
                        continue
                v = nr * cols + nc
                if v != u:
                    if directed_asym and (r + c) % 2 == 1 and dr < 0:
                        continue
                    conn[u].add(v)
    return {str(k): sorted(v) for k, v in conn.items()}


def _case(case_id, family, size_tier, nodes, edges, arch_name, connections, model="A1", registers=4):
    return {
        "case_id": case_id,
        "family": family,
        "size_tier": size_tier,
        "nodes": list(nodes),
        "edges": [list(e) for e in edges],
        "architecture": {"name": arch_name, "connections": connections},
        "model": model,
        "register_count": registers,
    }


def build_suite(seed=20261217):
    rng = random.Random(seed)
    t2 = make_grid(2, 2, torus=True)
    m3 = make_grid(3, 3, torus=False)
    t4 = make_grid(4, 4, torus=True)
    k4 = make_grid(4, 4, torus=True, king=True)
    da4 = make_grid(4, 4, torus=True, directed_asym=True)
    t6 = make_grid(6, 6, torus=True)

    cases = []

    # Family A: Fanout (pure-star, connected near-star, multi-hub, shared consumers)
    cases.append(_case("famA_tiny_pure_star_6", "A_fanout", "tiny", range(6), [(0, i, 0) for i in range(1, 6)], "2x2_torus", t2, "A1", 2))
    cases.append(_case("famA_small_multi_hub_14", "A_fanout", "small", range(14),
                       [(0, i, 0) for i in range(1, 7)] + [(7, i, 0) for i in range(8, 13)] + [(6, 13, 0), (12, 13, 0)], "4x4_torus", t4))
    cases.append(_case("famA_med_shared_consumer_24", "A_fanout", "medium", range(24),
                       [(0, i, 0) for i in range(1, 13)] + [(13, i, 0) for i in range(1, 7)] + [(i, 23, 0) for i in range(14, 23)], "4x4_torus", t4))
    cases.append(_case("famA_large_multi_hub_64", "A_fanout", "large", range(64),
                       [(0, i, 0) for i in range(1, 20)] + [(20, i, 0) for i in range(21, 40)] + [(i, i + 1, 0) for i in range(40, 63)] + [(19, 40, 0), (39, 40, 0)], "6x6_torus", t6))

    # Family B: Symmetry (multi-twin groups, repeated chains, repeated motifs, heterogeneous sizes)
    cases.append(_case("famB_tiny_twin_chains_6", "B_symmetry", "tiny", range(6),
                       [(0, 1, 0), (1, 2, 0), (0, 3, 0), (3, 4, 0), (2, 5, 0), (4, 5, 0)], "2x2_torus", t2, "A1", 2))
    cases.append(_case("famB_small_het_twins_16", "B_symmetry", "small", range(16),
                       [(0, i, 0) for i in range(1, 6)] + [(6, i, 0) for i in range(7, 15)] + [(5, 15, 0), (14, 15, 0)], "4x4_torus", t4))
    cases.append(_case("famB_med_king_twins_28", "B_symmetry", "medium", range(28),
                       [(0, i, 0) for i in range(1, 11)] + [(11, i, 0) for i in range(12, 22)] + [(i, 27, 0) for i in range(22, 27)], "4x4_king", k4))
    cases.append(_case("famB_med_asym_arch_24", "B_symmetry", "medium", range(24),
                       [(0, i, 0) for i in range(1, 16)] + [(i, i + 1, 0) for i in range(16, 23)], "4x4_directed_asym", da4))

    # Family C: Adversarial controls (near-twin differing by 1 edge, distance, or non-automorphic random)
    cases.append(_case("famC_tiny_near_twin_diff_edge_5", "C_adversarial", "tiny", range(5),
                       [(0, 1, 0), (0, 2, 0), (0, 3, 0), (1, 4, 0)], "2x2_torus", t2, "A1", 2))
    cases.append(_case("famC_tiny_near_twin_diff_dist_5", "C_adversarial", "tiny", range(5),
                       [(0, 1, 0), (0, 2, 0), (0, 3, 1), (1, 4, 0), (2, 4, 0), (3, 4, 0)], "2x2_torus", t2, "A0", None))
    rand_edges = [(i, i + 1, 0) for i in range(15)]
    for _ in range(12):
        u, v = sorted(rng.sample(range(16), 2))
        if (u, v, 0) not in rand_edges:
            rand_edges.append((u, v, rng.choice([0, 0, 1])))
    cases.append(_case("famC_small_random_nontwin_16", "C_adversarial", "small", range(16), rand_edges, "3x3_mesh", m3))
    # Relabeled copy of famA_tiny_pure_star_6
    perm = {0: 5, 1: 4, 2: 3, 3: 2, 4: 1, 5: 0}
    cases.append(_case("famC_tiny_relabeled_star_6", "C_adversarial", "tiny", range(6),
                       [(perm[u], perm[v], d) for u, v, d in [(0, i, 0) for i in range(1, 6)]], "2x2_torus", t2, "A1", 2))

    # Family D: Temporal & RA (recurrence-heavy, register-pressure, long preservation, sparse recurrence)
    cases.append(_case("famD_tiny_cycle_self_4", "D_temporal_ra", "tiny", range(4),
                       [(0, 1, 0), (1, 2, 0), (2, 3, 0), (3, 0, 1), (1, 1, 1)], "2x2_torus", t2, "A1", 1))
    cases.append(_case("famD_small_reg_pressure_12", "D_temporal_ra", "small", range(12),
                       [(0, i, 0) for i in range(1, 8)] + [(i, 11, 0) for i in range(1, 8)] + [(8, 9, 0), (9, 10, 0), (10, 8, 1)], "3x3_mesh", m3, "A1", 1))
    cases.append(_case("famD_med_recurrence_20", "D_temporal_ra", "medium", range(20),
                       [(i, (i + 1) % 20, 1 if i == 19 else 0) for i in range(20)], "4x4_torus", t4))
    cases.append(_case("famD_med_dense_scc_24", "D_temporal_ra", "medium", range(24),
                       [(i, (i + 1) % 24, 1 if i == 23 else 0) for i in range(24)] + [(i, (i + 3) % 24, 1 if i + 3 >= 24 else 0) for i in range(0, 24, 2)], "4x4_torus", t4))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    for c in cases:
        p = OUT_DIR / f"{c['case_id']}.json"
        txt = json.dumps(c, indent=2) + "\n"
        p.write_text(txt)
        sha = hashlib.sha256(txt.encode()).hexdigest()
        manifest.append({
            "case_id": c["case_id"],
            "family": c["family"],
            "size_tier": c["size_tier"],
            "nodes": len(c["nodes"]),
            "edges": len(c["edges"]),
            "arch": c["architecture"]["name"],
            "model": c["model"],
            "registers": c["register_count"],
            "sha256": sha,
            "path": str(p.relative_to(ROOT)),
        })
    (OUT_DIR / "MANIFEST.json").write_text(json.dumps({"seed": seed, "count": len(manifest), "cases": manifest}, indent=2) + "\n")
    print(f"Generated {len(manifest)} WP20 benchmark cases in {OUT_DIR}")


if __name__ == "__main__":
    build_suite()

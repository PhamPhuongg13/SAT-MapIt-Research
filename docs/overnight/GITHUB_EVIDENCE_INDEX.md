# GitHub & VM Evidence Index (`2026-12-14`)

- **Repository:** `https://github.com/PhamPhuongg13/SAT-MapIt-Research`
- **Active Orchestration Branch:** `agy/overnight-20261214`
- **Accepted Stage 4 Source Pin (`src/`, `tests/` unmodified):** `120fe154d80eab7caf987bde697bdff957aae1ff` (Stage 4 accepted implementation `e35462f9ba4d458ac224666489dc3434b60a2dec`)
- **Stage 5A Audit Closure:** `c8343553d1029b19d668d798c1c1b8c3abd0776c` (`94/100 APPROVED` research audit)
- **Pinned Author Repositories:**
  - `SAT-MapIt Original` (`https://github.com/CristianTirelli/SAT-MapIt`): `4c2b09452f6cfccd708449da9a2630a39fd32833`
  - `SAT-MapIt-Lite` (`https://github.com/CristianTirelli/SAT-MapIt-Lite`): `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`

---

## Review Gates & Independent Audits

| Gate | Commit / Artifact | Reviewer | Score & Verdict | Evidence Path |
|---|---|---|---|---|
| G0 VM & Access | `user@1002.service/app.slice` | AGY Orchestrator | `APPROVED` (delegated cgroup v2, 8 GiB, `0` swap) | `docs/overnight/evidence/cgroup-preflight-delegated-2026-12-14.txt` |
| G2 Environment | `6700048d2b7d597d9f98631a5532988383aacdd1` | Independent Reviewer | `92/100 PASS_G2_SCOPE` (33/33 VM tests) | `docs/cgra_environment_setup/ENVIRONMENT_SETUP_REPORT.md` |
| G3 Pre-RA v1 | `2ff14ea` / `6a50e8a` | AGY `research` Subagent | `93/100 APPROVED` | `docs/overnight/g3/G3_INDEPENDENT_REVIEW.md` |
| G3 Pre-RA v2 | `caa6426` (`candidate_v2.json`) | Codex CLI (`gpt-6.2-sol`) | `96/100 APPROVED` (8/8 contract tests, 243 ref checks) | `docs/overnight/G3_V2_CODEX_INDEPENDENT_REVIEW.md` |
| G3 Full-RA | `02a5d164f87adfe7464a13f1c4ccb61572ba2814` | Codex CLI (`gpt-6.2-sol`) | `100/100 APPROVED` (3/3 contract tests, 42 legacy files verified) | `docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW_V4.md` |
| G4 Supervisor | `42ac76853289a967f179b985f5ccf3e116ab0be0` | AGY `research` Subagent | `95/100 APPROVED` (47/47 supervisor tests) | `docs/overnight/RUNNER_INDEPENDENT_REVIEW.md` |
| G5 Pilot | `q-00b6aa3e` (`pilot_stage4`) + `q-b3c14e05` (`pilot_stage2`) | AGY Orchestrator | `PASS` (Stage 4 II=2 in 1.218s vs Lite II=2 in 3.219s; Stage 2 OOM preserved) | `docs/overnight/PILOT_REPORT.md` |
| G7 Workbook & Final Audit | `docs/overnight/results/` + `FINAL_4H30_REPORT.md` | `audit_workbook.py` + Codex CLI | `audit_workbook.py`: `AUDIT_PASS` (19 sheets); Codex re-audit (`codex-g7-final-audit-v2.md`) | `docs/overnight/evidence/codex-g7-final-audit-v2.md` |

---

## Executed Release Queues on `cgra` (`docs/overnight/results/raw/`)

| Batch ID | Release File | Release SHA-256 Prefix | Cohort | Status Breakdown |
|---|---|---|---|---|
| `pilot_stage2` | `pilot_g5_release.json` | `b3c14e05394e` | `INDEPENDENT_EVALUATION (pilot)` | `1 MAPPED, 1 OOM` |
| `pilot_stage4` | `pilot_g5_stage4_release.json` | `00b6aa3e7bda` | `INDEPENDENT_EVALUATION (pilot)` | `2 MAPPED` |
| `g6_pre_ra_v1` | `prod_g6_lite_research_v1.json` | `d910cf188454` | `INDEPENDENT_EVALUATION (production)` | `60 MAPPED` |
| `g6_pre_ra_v2` | `prod_g6_lite_research_v2.json` | `6685714b946d` | `INDEPENDENT_EVALUATION (production)` | `4 MAPPED, 1 OOM, 55 NOT_RUN` |
| `g6_pre_ra_sha1_r02` | `prod_g6_sha1_r02.json` | `c377a516bffd` | `INDEPENDENT_EVALUATION (production)` | `2 MAPPED` |
| `g6_pre_ra_sha1_r03_r11` | `prod_g6_sha1_r03_r11.json` | `5b82292683ce` | `INDEPENDENT_EVALUATION (production)` | `18 MAPPED` |
| `g6_pre_ra_gsm1_r02_r10` | `prod_g6_gsm1_r02_r10.json` | `9776af25ce44` | `INDEPENDENT_EVALUATION (production)` | `10 MAPPED, 8 NOT_RUN` |
| `g6_ra_small` | `prod_ra_small.json` | `034a13a78cd6` | `INDEPENDENT_EVALUATION (production, full-RA)` | `24 MAPPED` |
| `g6_ra_orig_large` | `prod_ra_orig_large.json` | `c5567c187d35` | `INDEPENDENT_EVALUATION (production, full-RA)` | `8 MAPPED` |
| `g6_ra_res_large` | `prod_ra_res_large.json` | `aa953e0799b7` | `INDEPENDENT_EVALUATION (production, full-RA)` | `1 OOM, 7 NOT_RUN` |
| `g6_ra_ss_r10` | `prod_ra2r_ss10.json` | `1af43767e8d2` | `INDEPENDENT_EVALUATION (production, full-RA)` | `1 OOM` |
| `g6_ra_sha1_r10` | `prod_ra2r_sha1_10.json` | `2cbef9b559d9` | `INDEPENDENT_EVALUATION (production, full-RA)` | `1 MAPPED` |
| `g6_ra_sha1_r04` | `prod_ra2r_sha1_4.json` | `dabaa6bd01c8` | `INDEPENDENT_EVALUATION (production, full-RA)` | `1 MAPPED` |
| `g6_ra_sha1_r02_r03` | `prod_ra_sha1_r02_r03.json` | `6bd03e69b474` | `INDEPENDENT_EVALUATION (production, full-RA)` | `8 MAPPED` |
| `g6_ra_sha11_r10` | `prod_ra2r_sha11_10.json` | `5ef4eaffe0ba` | `INDEPENDENT_EVALUATION (production, full-RA)` | `1 OOM` |
| `g6_ra_sha11_r04` | `prod_ra2r_sha11_4.json` | `e98e5d724fa4` | `INDEPENDENT_EVALUATION (production, full-RA)` | `1 OOM` |

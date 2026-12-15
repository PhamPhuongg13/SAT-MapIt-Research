# Giao thức và kết quả Holdout / Scalability & Cohort mở rộng (`HOLDOUT_PROTOCOL`)

> **Lưu ý phạm vi:** Tất cả số đo dưới đây chạy cục bộ bằng `.venv/bin/python` trên macOS Apple Silicon (`LOCAL_MAC_DIAGNOSTIC`) để kiểm tra mở rộng quy mô đồ thị chưa từng thấy và các cohort chưa nằm trong V2 (`R, H, I/J, M, P_PARTIAL`). Không trộn trực tiếp thời gian wall này với phép đo Linux cgroup v2 trên VM `cgra`.

## 1. Thiết kế Holdout và kiểm tra mở rộng (`HOLDOUT_SCALE`)

- **Tập UNSAT có chu trình nghẽn RecMII:** 5 đồ thị tổng hợp ngẫu nhiên có seed (`101..505`), quy mô `12, 18, 24, 32, 40` nút trên lưới torus `3x3, 4x4, 5x5`.
- **Tập SAT khả thi đa kích thước:** 3 đồ thị tổng hợp có seed (`601, 702, 803`) quy mô `12, 20, 28` nút trên lưới `3x3, 4x4` với khoảng cách hồi quy bảo đảm khả thi tại `II=5`, kiểm chứng ngược mọi witness bằng `validate_mapping` (`c03_d12_ref` bỏ qua ở `>=20` nút SAT vì list Python vượt ngưỡng bộ nhớ).

| Case | Variant | Kết quả | Thời gian (s) | Python Peak (MiB) | Số mệnh đề | Ghi chú |
|---|---|---|---:|---:|---:|---|
| `holdout_unsat_12n_3x3` | `c03_d12_ref` | `UNSAT` | 0.1726 | 2.826 | 45651 | H=15 occ=27 valid=True |
| `holdout_unsat_12n_3x3` | `s2_only` | `UNSAT` | 0.0516 | 0.15 | 15327 | H=15 occ=27 valid=True |
| `holdout_unsat_12n_3x3` | `v2_all` | `UNSAT` | 0.0201 | 0.212 | 12 | H=15 occ=0 valid=True |
| `holdout_unsat_12n_3x3` | `v2_cegar` | `UNSAT` | 0.019 | 0.209 | 12 | H=15 occ=0 valid=True |
| `holdout_unsat_18n_3x3` | `c03_d12_ref` | `UNSAT` | 0.4226 | 6.969 | 121113 | H=21 occ=27 valid=True |
| `holdout_unsat_18n_3x3` | `s2_only` | `UNSAT` | 0.1198 | 0.299 | 30618 | H=21 occ=27 valid=True |
| `holdout_unsat_18n_3x3` | `v2_all` | `UNSAT` | 0.0326 | 0.418 | 18 | H=21 occ=0 valid=True |
| `holdout_unsat_18n_3x3` | `v2_cegar` | `UNSAT` | 0.0301 | 0.414 | 18 | H=21 occ=0 valid=True |
| `holdout_unsat_24n_4x4` | `c03_d12_ref` | `UNSAT` | 1.1689 | 22.36 | 337032 | H=24 occ=48 valid=True |
| `holdout_unsat_24n_4x4` | `s2_only` | `UNSAT` | 0.2792 | 0.932 | 61064 | H=24 occ=48 valid=True |
| `holdout_unsat_24n_4x4` | `v2_all` | `UNSAT` | 0.0771 | 1.072 | 24 | H=24 occ=0 valid=True |
| `holdout_unsat_24n_4x4` | `v2_cegar` | `UNSAT` | 0.0745 | 1.072 | 24 | H=24 occ=0 valid=True |
| `holdout_unsat_32n_4x4` | `c03_d12_ref` | `UNSAT` | 4.3387 | 52.213 | 843168 | H=27 occ=48 valid=True |
| `holdout_unsat_32n_4x4` | `s2_only` | `UNSAT` | 0.6316 | 1.516 | 114944 | H=27 occ=48 valid=True |
| `holdout_unsat_32n_4x4` | `v2_all` | `UNSAT` | 0.1206 | 1.745 | 32 | H=27 occ=0 valid=True |
| `holdout_unsat_32n_4x4` | `v2_cegar` | `UNSAT` | 0.1208 | 1.745 | 32 | H=27 occ=0 valid=True |
| `holdout_unsat_40n_5x5` | `c03_d12_ref` | `UNSAT` | 13.3628 | 158.447 | 2344890 | H=29 occ=75 valid=True |
| `holdout_unsat_40n_5x5` | `s2_only` | `UNSAT` | 2.4909 | 3.266 | 238280 | H=29 occ=75 valid=True |
| `holdout_unsat_40n_5x5` | `v2_all` | `UNSAT` | 0.4137 | 3.872 | 40 | H=29 occ=0 valid=True |
| `holdout_unsat_40n_5x5` | `v2_cegar` | `UNSAT` | 0.2637 | 3.869 | 40 | H=29 occ=0 valid=True |
| `holdout_sat_12n_3x3` | `c03_d12_ref` | `SAT` | 1.1333 | 20.711 | 307155 | H=40 occ=45 valid=True |
| `holdout_sat_12n_3x3` | `s2_only` | `SAT` | 0.4064 | 0.962 | 88110 | H=40 occ=45 valid=True |
| `holdout_sat_12n_3x3` | `v2_all` | `SAT` | 0.3318 | 0.916 | 65709 | H=40 occ=45 valid=True |
| `holdout_sat_12n_3x3` | `v2_cegar` | `SAT` | 0.3065 | 0.565 | 10270 | H=40 occ=0 valid=True |
| `holdout_sat_20n_4x4` | `s2_only` | `SAT` | 2.7722 | 5.539 | 591332 | H=85 occ=80 valid=True |
| `holdout_sat_20n_4x4` | `v2_all` | `SAT` | 2.8351 | 5.509 | 568676 | H=85 occ=80 valid=True |
| `holdout_sat_20n_4x4` | `v2_cegar` | `SAT` | 3.5007 | 5.192 | 80627 | H=85 occ=0 valid=True |
| `holdout_sat_28n_4x4` | `s2_only` | `SAT` | 3.385 | 5.624 | 641900 | H=70 occ=80 valid=True |
| `holdout_sat_28n_4x4` | `v2_all` | `SAT` | 4.5332 | 5.131 | 364844 | H=70 occ=80 valid=True |
| `holdout_sat_28n_4x4` | `v2_cegar` | `SAT` | 3.959 | 5.131 | 52291 | H=70 occ=0 valid=True |

## 2. Kết quả chạy các cohort chuyên biệt (`R, H, I/J, M, G, A-Wave1/2, P_PARTIAL`)

| Cohort | Case | Các mã bao phủ | Trạng thái | Thời gian (s) | Python Peak (MiB) | Ghi chú kiểm chứng |
|---|---|---|---|---:|---:|---|
| `COHORT_R` | `multihop_2x2` | `H03,H07,H08` | `PROVEN_FEASIBLE` | 0.0071 | 0.021 | valid=True |
| `COHORT_R` | `adaptive_routing` | `H09,H10` | `PROVEN_FEASIBLE` | 0.0041 | 0.022 | II=2 |
| `COHORT_R` | `joint_par` | `H01,H02` | `PROVEN_FEASIBLE` | 0.0018 | 0.022 |  |
| `COHORT_R` | `min_hops` | `M05` | `PROVEN_FEASIBLE` | 0.0069 | 0.009 | min_hops=1 |
| `COHORT_R` | `route_congestion` | `H05` | `FEASIBLE` | 0.0154 | 0.003 |  |
| `COHORT_H` | `hetero_pe` | `L04` | `PROVEN_FEASIBLE` | 0.0054 | 0.009 |  |
| `COHORT_H` | `multicycle` | `L05` | `PROVEN_FEASIBLE` | 0.0988 | 0.021 |  |
| `COHORT_H` | `mem_port` | `L06` | `PROVEN_FEASIBLE` | 0.0006 | 0.01 |  |
| `COHORT_H` | `bandwidth` | `L07` | `PROVEN_INFEASIBLE` | 0.0001 | 0.002 |  |
| `COHORT_IJ` | `I01_smt` | `I01` | `PROVEN_FEASIBLE` | 0.0101 | 0.009 | backend=SAT |
| `COHORT_IJ` | `I02_milp` | `I02` | `PROVEN_FEASIBLE` | 0.0174 | 0.01 | backend=Z3_MILP_FALLBACK |
| `COHORT_IJ` | `I03_cp_bt` | `I03` | `PROVEN_FEASIBLE` | 0.0007 | 0.004 | backend=SAT |
| `COHORT_IJ` | `I04_cpsat` | `I04` | `PROVEN_FEASIBLE` | 0.0031 | 0.012 | backend=Z3_PB_CP_FALLBACK |
| `COHORT_IJ` | `I05_pb` | `I05` | `PROVEN_FEASIBLE` | 0.0007 | 0.009 | backend=PYSAT_CARDENC |
| `COHORT_IJ` | `I07_benders` | `I07` | `PROVEN_FEASIBLE` | 0.0006 | 0.009 | backend=SAT |
| `COHORT_IJ` | `I09_matching` | `I09` | `PROVEN_FEASIBLE` | 0.0001 | 0.004 | backend=SAT |
| `COHORT_IJ` | `I10_decoupled` | `I10` | `PROVEN_FEASIBLE` | 0.0002 | 0.006 | backend=SAT |
| `COHORT_IJ` | `J01_greedy` | `J01` | `PROVEN_FEASIBLE` | 0.0009 | 0.012 | backend=Q_HEURISTIC |
| `COHORT_IJ` | `J02_local` | `J02` | `PROVEN_FEASIBLE` | 0.0002 | 0.005 | backend=Q_HEURISTIC |
| `COHORT_IJ` | `J03_lns` | `J03` | `PROVEN_FEASIBLE` | 0.0008 | 0.011 | backend=Q_HEURISTIC |
| `COHORT_M` | `M02_latency` | `M02` | `PROVEN_FEASIBLE` | 0.0006 | 0.009 | lat=11 |
| `COHORT_M` | `M03_makespan` | `M03` | `PROVEN_FEASIBLE` | 0.0005 | 0.009 | ms=3 |
| `COHORT_M` | `M04_min_r` | `M04` | `PROVEN_FEASIBLE` | 0.0011 | 0.01 | min_R=1 |
| `COHORT_M` | `M09_lex` | `M09` | `PROVEN_FEASIBLE` | 0.0012 | 0.012 | opt=(2,0,3) |
| `COHORT_M` | `M10_pareto` | `M10` | `PROVEN_FEASIBLE` | 0.0034 | 0.023 | frontier_pts=1 |
| `COHORT_G` | `G06_ra_priority` | `G06,G07,G11,G12,G13,G14` | `PROVEN_FEASIBLE` | 0.0007 | 0.009 |  |
| `COHORT_G` | `G02_joint_sat_ra` | `G02,G03` | `PROVEN_FEASIBLE` | 0.0008 | 0.008 |  |
| `COHORT_AW12` | `A06_decomp` | `A01,A04,A06,A07,A09` | `SAT` | 0.0012 | 0.035 |  |
| `COHORT_AW12` | `B01_res_mii` | `B01,B03,B06,B07,B08` | `LB_COMPUTED` | 0.0008 | 0.02 |  |
| `COHORT_AW12` | `C05_adap_h` | `C05,C08,C09,C11` | `SAT` | 0.0012 | 0.016 |  |
| `COHORT_AW12` | `D15_factored` | `D03,D04,D05,D08,D15,D16,D18,D19,D20` | `SAT` | 0.0017 | 0.03 |  |
| `COHORT_AW12` | `E05_F03_K05` | `E03,E04,E05,E06,E09,E10,F02,F03,F05,F06,F07,K04,K05,K06,K09` | `PROVEN_FEASIBLE` | 0.0329 | 0.529 |  |
| `COHORT_P` | `L01_L03_branch` | `L01,L02,L03` | `PHYSICAL_PARTIAL_VERIFIED` | 0.0 | 0.0 | 7/7 physical mutations rejected in test_stage6_s4_physical.py |

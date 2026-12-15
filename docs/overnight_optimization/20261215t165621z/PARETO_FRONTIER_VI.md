# Biên Pareto theo runtime, RAM, kiểm chứng và workload

## Phạm vi

Đối chiếu định lượng đồng nhất nhất có đủ runtime, RSS đỉnh và trạng thái validator là các lần chạy Linux cô lập của `sha11` trong `tables/FINALIST_MATCHED_RESULTS.csv` và `raw/cgra_isolated_confirm.json`. Các lần chạy dùng cùng dữ liệu đầu vào; A0 là placement trước RA, A1/R4 kiểm chứng thêm witness RA của mô hình `M_abstract`. Số liệu là một cohort đơn lần chạy, không phải phân bố thống kê.

## So sánh `sha11`

| Candidate | A0 runtime / RSS MiB / witness | A1/R4 runtime / RSS MiB / witness |
|---|---|---|
| O0 | 1.746410 s / 73.535 / `VALID_PRE_RA_WITNESS` | 1.762245 s / 73.535 / `VALID_M_ABSTRACT_RA_WITNESS` |
| O6 | 0.643180 s / 49.289 / `VALID_PRE_RA_WITNESS` | 0.644873 s / 49.285 / `VALID_M_ABSTRACT_RA_WITNESS` |
| O6-Prog | 0.626932 s / 86.113 / `VALID_PRE_RA_WITNESS` | 0.633989 s / 86.113 / `VALID_M_ABSTRACT_RA_WITNESS` |
| O9 | 1.215775 s / 49.035 / `VALID_PRE_RA_WITNESS` | 1.217473 s / 49.035 / `VALID_M_ABSTRACT_RA_WITNESS` |
| O19→O6-Prog (artifact label `o19_o6prog`) | 0.088569 s / 36.477 / `VALID_PRE_RA_WITNESS` | Worker error; không có runtime/RSS/witness hợp lệ |

Trên A0, `o19_o6prog` có runtime và RSS thấp nhất trong các hàng hoàn tất. Trên A1/R4, Stage 6 validator từ chối witness allocation của hàng đó vì lifetime/interference evidence không khớp phép tính độc lập. Do đó hàng này không nằm trong Pareto tập hợp witness hợp lệ cho A1/R4. Trên A0, nó đạt `VALID_PRE_RA_WITNESS`, vốn không bao gồm kiểm chứng RA.

## Diễn giải Pareto

- Với yêu cầu A1/R4 và validator RA thành công, O6 nhanh hơn O0 và O9, dùng RSS thấp hơn O0 và O6-Prog, và là điểm cân bằng runtime/RAM trong các finalist hoàn tất.
- O6-Prog nhanh hơn O6 rất nhẹ ở cohort này (0.633989 so với 0.644873 giây) nhưng RSS cao hơn (86.113 so với 49.285 MiB). Không thể gọi nó trội hơn O6 trên cả hai trục.
- O9 có RSS thấp hơn O6 một chút (49.035 so với 49.285 MiB), nhưng runtime cao hơn (1.217473 so với 0.644873 giây).
- O0 có witness hợp lệ nhưng runtime và RSS đều cao hơn O6 trong cohort này.
- `o19_o6prog` đạt điểm runtime/RSS thấp nhất ở A0, nhưng không có witness RA hợp lệ ở A1/R4.

## Thay đổi theo workload

WP15–16 ghi portfolio exact-temporal→O6-Prog ở 0.023 giây (`sha11`), 0.006 (`long_pres_16`), 0.044 (`high_fanout`) và 1.583 (`scale_24`). Cùng dossier ghi O6 lần lượt 0.254, 0.023, 0.005 và 1.241 giây. Portfolio phù hợp nhất với `sha11` và `long_pres_16`; O6 nhanh hơn ở `high_fanout` và `scale_24`. Các benchmark này không kèm RSS trong bảng dossier nên không ghép RAM vào frontier đa workload.

Với `scale_24` tại WP24, không candidate nào trong O0/O6/O6-Prog/O9 đưa ra witness được validator chấp nhận: 16 lần timeout theo dossier, và các hàng còn lại là `SEARCH_LIMIT_REACHED`; mọi hàng đều thiếu II tối thiểu được chứng minh. Vì vậy không có điểm Pareto có witness cho workload scale trong cohort đó.

## Kết luận sử dụng

O6 là lựa chọn cân bằng runtime/RAM/witness cho `sha11` A1/R4 trong dữ liệu cô lập. Portfolio có lợi thế runtime trên các workload nhỏ nơi temporal assignment được chốt sớm; O6-Prog/portfolio fallback giúp giới hạn tình trạng thrash của decomposition ở scale_24 nhưng không thắng O6 trong mọi cấu hình. `O19` ở đây là tên candidate/nhánh exact temporal trong dossier portfolio; registry tại SHA này đánh dấu O19 là `DEFERRED_BY_BUDGET`, không có đường dẫn triển khai O19 độc lập. Không đưa ra tuyên bố Pareto phổ quát.

Nguồn: `tables/FINALIST_MATCHED_RESULTS.csv`, `raw/cgra_isolated_confirm.json`, `dossiers/WP15_16_PORTFOLIO.md`, `dossiers/WP24_SCALING.md`, `EXTENDED_RESEARCH_REGISTRY.csv`.

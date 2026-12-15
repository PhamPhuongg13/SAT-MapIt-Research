# Master Handoff V2 — Official §8.1 Ranking Protocol & §8.4 Final Audit Rubric

Ghim nguyên văn từ `SAT_MapIt_Stage6_AGY_Master_Handoff_V2_VI.md` (và trọng số đánh giá tổng hợp của owner):

## 1. Trọng số đánh giá & Chính sách xếp hạng (§8.1)

| Dimension | Weight |
|---|---:|
| II quality | 20 |
| Runtime | 20 |
| RAM | 15 |
| Scalability / Success | 15 |
| Correctness | 15 |
| Novelty | 10 |
| Combinability | 5 |
| **Total** | **100** |

### Quy tắc bắt buộc (§8.1):
1. **Correctness Hard Gate:** Invalid witness, unsound pruning, unsupported optimality claim, unreviewed candidate, hoặc khác hợp đồng mô hình (`A0` vs `A1` vs `R` vs `H` vs `P_PARTIAL` vs `Q`) => **không có xếp hạng tổng hợp so sánh trực tiếp (`UNRANKED` hoặc tách cohort)**. Điểm hiệu năng cao **không được bù trừ** cho lỗi correctness.
2. **Tách biệt phạm vi:** Xếp hạng riêng trong từng hợp đồng (`A0`, `A1`, `P`, `R`, `H`, `T`, `Q`) và đúng cohort mục tiêu/tài nguyên; tách rõ engineering optimization, thuật toán mới, measurement-only và control đã có sẵn (`ALREADY_IMPLEMENTED`).
3. **Chính sách thiếu dữ liệu (Missing-Evidence Policy):** Cần đủ phạm vi benchmark và confirmation theo kế hoạch để xếp hạng chính thức; chưa đủ vòng lặp / chưa đủ cohort = **`PROVISIONAL`** kèm tỷ lệ bao phủ rõ ràng; chưa có dữ liệu benchmark = **`UNRANKED`**. Tuyệt đối không tự cho điểm tối đa hoặc tạo điểm giả khi thiếu dữ liệu.
4. **Quy tắc OOM / TIMEOUT / Censoring:** Giữ nguyên `OOM` và `TIMEOUT` trong mẫu số thành công; `OOM -> valid` là thắng lợi về khả năng giải (`success gain`), **không** biến thời gian OOM thành thời gian giải để tính speedup vô hạn.
5. **Chỉ số phụ trợ (Auxiliary Screening Index):** Công thức 50/30/20 chỉ được dùng như chỉ số phụ trợ trên Round-1 screening khi tách tên gọi rõ ràng, không thay thế §8.1 và không dùng phương pháp thắng cuộc làm mốc chuẩn hóa hậu nghiệm cho bảng chính thức.

## 2. Rubric kiểm toán cuối cùng (§8.4 Final Audit & Owner Acceptance)

| Hạng mục kiểm toán | Điểm tối đa |
|---|---:|
| Correctness & proof boundaries | 25 |
| Fair experiment & provenance | 20 |
| Reproducibility & raw evidence | 20 |
| Analysis & ranking honesty | 15 |
| Readable Vietnamese, diagrams & clear tables | 15 |
| Artifact consistency | 5 |
| **Tổng điểm mục tiêu** | **>= 90 / 100** |

- **Điều kiện chặn:** Bất kỳ finding **Critical** hoặc **High** chưa giải quyết đều **chặn `APPROVED`** ngay cả khi tổng điểm > 90.
- Nếu reviewer không thể kiểm tra một thành phần, bắt buộc ghi rõ `NOT_CHECKED`.

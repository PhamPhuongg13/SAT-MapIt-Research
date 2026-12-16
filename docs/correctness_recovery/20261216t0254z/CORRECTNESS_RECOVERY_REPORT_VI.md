# Báo cáo phục hồi tính đúng đắn — REC-WP23-27

## Phạm vi và kết luận

Báo cáo này tách bằng chứng có sẵn trong checkout khỏi những lượt benchmark mới. Mã đã khóa ở `0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f`. Trong lượt mới, O6 trả `PROVEN_FEASIBLE` cho SHA11 ở II=8 và cho `sparse_recurrence-24` ở II=24; đây là kết quả solver trong các lượt chạy cục bộ có giới hạn, không phải kiểm toán độc lập mới. Các timeout và UNKNOWN được giữ nguyên.

## Bằng chứng phục hồi có sẵn trong thư mục

- `DIFFERENTIAL_ORACLE_V3_RESULTS.json` ghi 500 cấu hình, 0 mismatch, 104 SAT, 396 UNSAT, 0 unresolved; chính JSON ghi `pinned_sha` và `execution_sha` là `f4bf7152a76d8b443bbeff2317b5ced824acd751`. SHA-256 artifact: `9502c7ab18379327fa5ac47096ca32ecf603a974e9e4caa4769dc28a40f2ce09`.
- `FULL_REGRESSION_RESULTS.json` ghi lượt sửa hồi quy ở SHA khác, `2031bd4dc3a3b1aee651f2dbf3d5c9a5b4447901`: 1,252 passed, 2 failed, 16 skipped, 98 subtests passed. Artifact SHA-256: `98f5661b56a395ea095dfa6d73e34b4399e12dc83250fd19c5c9aeb6b6a2bfc9`. Đây không phải lượt test trên SHA WP23-27.
- `METAMORPHIC_VALIDATION_RESULTS.json` có SHA-256 `e8db3f78558ae31c96637f9f0059dde64179f9b2d48befcda76aef24e82e0001`; dữ liệu trong đó tiếp tục thuộc provenance SHA được lưu bên trong artifact, không được gán lại cho checkout hiện tại.
- `CERTIFICATION_AUDIT_VI.md` và các test trong `tests/minimum_ii/` là tài liệu/mã có trong checkout; lượt WP23-27 này không chạy pytest. Vì vậy không tuyên bố kiểm thử hồi quy mới đã pass.

## Quan sát đúng đắn từ lượt ablation

- Trong 42 lượt (7 input × 6 cấu hình), các kết quả O6/O6-Prog/O9/exact/adaptive được ghi nguyên trạng ở `CONTROLLED_ABLATION_RESULTS.csv`; toàn bộ trace nằm trong `CONTROLLED_ABLATION_RAW.jsonl`.
- Sáu cấu hình trả II=24 trên sparse recurrence-24; O6/O6-Prog/O9 trả II=8 trên long_preservation-24; O6/O6-Prog/exact/adaptive trả II=8 trên SHA11. O6 trả II=6 trên long_pres_16, II=3 trên high_fanout, II=9 trên scale_24.
- O9 trả `PROVEN_FEASIBLE` II=8 trên long_preservation-24 và SHA11; temporal+O6 trả `UNKNOWN` trên một số case do budget; các trạng thái này không được đổi thành UNSAT.
- O0 chạm hard wall limit trên long_preservation-24, high_fanout-24 và scale_24; bốn case còn lại trả II trong lượt đo. Không thể dùng O0 để lập luận tương đương hoặc khác biệt II trong các input đó.

## Giới hạn khoa học

Đây là phép đo cục bộ một lượt, có hard timeout, không có test mới, không có kiểm chứng witness độc lập mới và không có benchmark cloud. SHA11 sử dụng graph files trong đường dẫn local nêu ở `ABLATION_INPUTS.json`; kiến trúc/register count được quy định bởi runner. `scale_24` là fixture tự tạo. Kết quả profile là instrumentation của đúng đường chạy 16-node sparse recurrence, không phải ước lượng toàn cục. Các tuyên bố chi tiết được gán trạng thái trong `SCIENTIFIC_CLAIM_EVIDENCE_MATRIX.csv`.

# Kế hoạch thực hiện nghiên cứu

Kế hoạch này ưu tiên tái lập và xác minh các kết luận đã có trước khi mở rộng tuyên bố hiệu năng.

1. **Khóa provenance.** Ghi commit, nhánh, interpreter, solver, manifest và checksum cho từng lượt. Phân biệt checkout hiện hành `e3e2879…`, SHA nguồn của các báo cáo continuation `3ed725e…`, và SHA trong cohort overnight. Không trộn các kết quả thành một lần chạy.
2. **Đóng regressions correctness.** Chạy lại focused tests cho WP01–WP07 trên môi trường đích. Triaging 84 lỗi suite theo nhóm; tách lỗi môi trường khỏi lỗi mã chỉ khi có tái hiện đối chứng. Giữ `UNKNOWN`, timeout và worker error riêng khỏi UNSAT.
3. **Tái lập oracle.** Dùng seed `20261216`, 28 DFG xác định và năm cấu hình đã khai trong `DIFFERENTIAL_ORACLE_RESULTS.json`; ghi rõ O19 unavailable tại SHA ghi trong file. Tăng coverage cho zero-distance theo đúng mô hình thời gian tuyệt đối trước khi tuyên bố phạm vi rộng hơn.
4. **Benchmark portfolio/RA.** Dùng cùng cohort, phần cứng, giới hạn, validator độc lập và cấu hình cho O6/O6-Prog/portfolio. Ghi runtime, peak RSS, CNF và trạng thái witness riêng; thêm lặp để có độ phân tán. Không suy hiệu năng từ CNF proxy.
5. **Mở rộng quy mô.** Thực hiện Linux protocol và challenge suite V2 trên checkout được khóa. Tách dev/val/holdout, giữ timeout/UNKNOWN riêng, và chỉ báo RSS/cgroup khi đo được.
6. **Cập nhật kết luận.** Cập nhật Pareto theo workload và mô hình A0/A1. Chỉ đưa vào frontier các hàng có validator phù hợp; giữ kết quả âm và deferred cùng các kết quả thành công.

Không khởi chạy hoặc truy cập VM trong giai đoạn này; quy trình Linux ở trên là kế hoạch, không phải lượt đã thực hiện.

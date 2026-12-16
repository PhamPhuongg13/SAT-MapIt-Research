# WP06 — Ma trận kỹ thuật và đánh giá tính mới

## Phạm vi đối chiếu

SAT-MapIt đã trình bày lập lịch modulo bằng SAT và kernel mobility schedule tại DATE 2023; bài mở rộng về SAT-based exact modulo scheduling mapping được xuất bản tại JETC 2024, DOI `10.1145/3663675`, đồng thời có bản [arXiv:2402.12834](https://arxiv.org/abs/2402.12834). Vì vậy, việc dùng SAT để tìm mapping tối thiểu II hoặc thêm ràng buộc topo không được coi là đóng góp mới của WP06.

Tirelli (2026) trong luận án *Solver-based compilation for coarse-grained reconfigurable arrays and scalable logic synthesis* tổng kết SAT-MapIt và Mono-MapIt. MonoMap/Mono-MapIt đã tách tìm kiếm thời gian và không gian, dùng SMT cho thời gian và monomorphism cho placement; ý tưởng phân rã tổng quát đó đã có trước WP06. Hooker (2007), *Planning and Scheduling by Logic-Based Benders Decomposition*, DOI `10.1287/opre.1060.0371`, đặt LBBD trong nền tảng đã biết. Các nguồn đối chiếu: [DATE 2023 SAT-MapIt](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf), [JETC 2024 / DOI](https://doi.org/10.1145/3663675), [arXiv:2402.12834](https://arxiv.org/abs/2402.12834), [luận án Tirelli 2026](https://folia.unifr.ch/documents/335266/files/2026INF004.pdf), [MonoMap/DATE 2025](https://arxiv.org/abs/2512.02859), [Hooker 2007](https://doi.org/10.1287/opre.1060.0371).

## Ma trận

| Thành phần | Kỹ thuật đã biết | Phần hiện thực WP06 | Đánh giá tính mới hiện tại |
|---|---|---|---|
| A2 — master thời gian, kiểm tra không gian, học core/nogood | LBBD và học từ xung đột là các mẫu tổng quát đã biết; SAT-MapIt cũng giải mapping bằng SAT. | Dùng assumption core của spatial O6 làm no-good trên selector thời gian; có raw, budgeted và fallback O6. | Tích hợp/engineering chuyên biệt cho encoding O6. Chưa có so sánh đủ để tuyên bố phương pháp mới. |
| B — cận sức chứa fanout và dựng sao | Cận sức chứa tài nguyên và construction cho cấu trúc đặc biệt là mô-típ quen thuộc. | Cận theo fanout/bậc topo; dựng chính xác trường hợp sao khoảng cách 0 hoàn chỉnh, còn lại fallback. | Tối ưu cấu trúc chuyên biệt; kết quả WP06 hỗ trợ lợi ích trên sao 24 node, không tổng quát hóa ra DFG khác. |
| B2 — truyền miền lần ghi đè đầu tiên | Domain propagation, matching hai phía và kiểm tra Hall là kỹ thuật nền đã biết. | Điều kiện hỗ trợ đặt theo first-overwrite phase, nhiều delay cạnh, consumer phân biệt và matching slot PE×pha; sau lọc vẫn dùng O6. | Ứng viên đóng góp cục bộ cần khảo sát tài liệu CGRA/RA sâu hơn. Hiện chỉ có bằng chứng soundness bounded; Wave 1 loại 0 literal. |
| C2 — cận II có chứng chỉ | Cận tài nguyên, ràng buộc sai phân, negative cycle và matching là thành phần chuẩn. | Ghép các certificate cục bộ thành cận II tiền tố cho topology/DFG tổng quát và lưu evidence. | Engineering chứng nhận hóa; Wave 1 không loại thêm II trên 14 input. Chưa claim novelty thuật toán. |
| Tổ hợp A2/B/B2/C2 | Ablation factorial là phương pháp đánh giá, không phải thuật toán mới. | Dispatcher bảy mode, 16 ô factorial, runner matched và xác thực witness độc lập. | Đóng góp tái lập/engineering; kết quả hiện tại không xác lập winner toàn cục. |

## Tuyên bố thận trọng

Các artifact WP06 chứng minh mã được tích hợp và chạy trên cohort hữu hạn; chúng không chứng minh tính mới toàn ngành. B2 là ứng viên đáng theo đuổi vì điều kiện hỗ trợ first-overwrite được nêu cụ thể và có kiểm tra vi sai, nhưng cần một khảo sát prior art có phạm vi rõ, formalization đối chiếu và benchmark rộng hơn trước khi viết claim mới. Các kết quả hiệu năng hiện tại không đủ: có timeout đáng kể, số lần lặp mỗi ô là một, và các kernel lớn không phải mọi cấu hình đều hoàn thành.

# Kế hoạch Mathematical Correctness Audit

## Phạm vi và nguyên tắc

Audit chỉ kiểm tra mathematical correctness của formulation và logical encoding trong paper Tirelli et al. (2024), official implementations và reproduction. Không thực hiện optimization, heuristic, minimum-II search, routing hay register allocation. Nguyên tắc xuyên suốt là **Correctness trước Optimization**.

## Nguồn và phiên bản

- Research repository base: `523978670e379bac5c2d11c19b45baa59aee53a8`.
- Audit branch: `research/mathematical-correctness-audit`.
- Paper: arXiv `2402.12834`, 26 trang, metadata title khớp DOI `10.1145/3663675`. Workspace ban đầu không chứa PDF; bản audit copy và PNG render chỉ là temporary artifacts, không commit.
- SAT-MapIt official: `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`.
- SAT-MapIt-Lite official: `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`.

## Formula inventory

| Stage | Đối tượng | Vị trí paper |
|---|---|---|
| A | Eq. (1), Eq. (2), Eq. (3), ASAP, ALAP, MS, KMS | Sections 3.4, 4.1, 4.2; PDF pp. 7-9 |
| B | Eq. (4) C1, Eq. (5) C2; sequential counter; Tseitin | Section 4.2; PDF p. 10 |
| C | Eq. (6), Eq. (18) | Section 4.2; PDF pp. 10, 12 |
| D | Eq. (7), (9), (10), (12), (15) | Section 4.2; PDF pp. 11-12 |
| E | Eq. (11), (13), (14), (16), (17) | Section 4.2; PDF p. 12 |
| F | Eq. (8), `F = C1 ∧ C2 ∧ C3` | Section 4.2; PDF p. 11 |

Equation numbering và ký hiệu đã được kiểm tra bằng cả text extraction lẫn render PNG của PDF pp. 7-12.

## Reference semantics

1. Mapping literal `x[n,p,c,it]` chọn đúng một vị trí cho mỗi DFG node.
2. Resource slot `(p,c)` chứa nhiều nhất một node.
3. Với inverse folding của reproduction:

   $$t=H-(it+1)II+c.$$

   Với edge distance $d$:

   $$\Delta t=t_d+dII-t_s=(it_s-it_d+d)II+c_d-c_s.$$

4. Trong model unit-latency của paper, temporal candidate hợp lệ khi $1\le\Delta t\le II$.
5. Output-register preservation được kiểm tra bằng simulation từng real-time step, không dùng `build_V` làm oracle.

## Trạng thái thực thi

- [x] Kiểm tra workspace, Git state và tạo branch riêng.
- [x] Thu thập commit SHA của hai official repositories.
- [x] Trích xuất paper và kiểm tra trực quan các trang chứa công thức.
- [x] Lập formula inventory.
- [x] Stage A: proof, boundary tests, KMS completeness counterexample.
- [x] Stage B: truth table/CNF projection tests và paper-vs-code cross-check.
- [x] Stage C: derivation từ real time, Eq. (6)/(18) counterexamples và correction.
- [x] Stage D: connectivity/distance, `D_mod = 0`, `II = 1`.
- [x] Stage E: real-time preservation oracle, wrap-around và repeated instances.
- [x] Stage F: exhaustive small composition audit.
- [x] Chạy full regression, lưu JSON/log, hoàn thiện báo cáo Stage A-F và `FINAL_REPORT.md`.

Checkpoint hoàn tất: 98/98 tests PASS; xem `../../../results/test_execution.log` và [FINAL_REPORT.md](FINAL_REPORT.md).

## Round 2 closure checkpoint

- [x] Reproduce official back-edge preservation false UNSAT tại pinned SHA bằng Z3 execution.
- [x] Correct KMS construction khi `II > H` và giới hạn completeness claim.
- [x] Close Eq. (2), (9), (10), (12), (14), gồm self-loop và `II=1`.
- [x] Re-run Group 1 regressions với indexing conventions tách biệt.
- [x] Add 66 extended fixed mappings; tổng differential assignments 130.
- [x] Add clean-checkout requirements và official integration instructions.
- [x] Produce `VERIFIED_FORMULATION.md` và `CLOSURE_REPORT.md`.

Round 2 result: 114/114 tests PASS khi official integration được enable.

## Phát hiện checkpoint

- Paper Eq. (4) hiển thị một tập cặp không đủ để encode at-most-one; official và reproduction dùng mọi cặp literal.
- Paper Eq. (5) hiển thị `V(n,m)` không có predicate same-PE/same-cycle; prose và code dùng intended semantics.
- Paper Eq. (6) dùng `it_s != it_d`; official bổ sung chiều trong convention forward. Reproduction reverse cần `it_s = it_d + 1` ở nhánh wrap.
- Reproduction copy Eq. (18) theo convention forward nhưng không đổi chiều iteration.
- Paper Eq. (17) dùng khoảng tuyến tính và bỏ wrap-around; official xử lý hai đoạn, corrected reproduction dùng modulo interval.
- Reproduction KMS là bijection của time point trong MS nhưng không complete khi `II > schedule length`.

## Assumptions

- Unit-latency cho Eq. (6)-(18), trừ khi tổng quát hóa rõ ràng.
- Edge distance không âm.
- `connections[p]` mô tả hướng truyền source-to-destination; same-PE hợp lệ.
- Register allocation hữu hạn ngoài phạm vi; zeta1 là register-oblivious.
- Test hữu hạn không tự động nâng trạng thái thành `PROVEN_CORRECT`.

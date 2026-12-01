# Stage 2 Final Closure Review

## 1. Provenance và phạm vi

- Reviewed Stage 2 commit: `1fb3df5016a3b3ffd165d94c1c941fdcb3c38a04`.
- Official SAT-MapIt: `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`.
- SAT-MapIt-Lite: `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`.
- Branch: `research/fixed-ii-mapping-correctness`.

Closure giữ nguyên model: fixed `II`, unit latency, homogeneous unit-capacity PEs, non-negative iteration distance, true delay `[1,II]`, direct directed connectivity hoặc same-PE storage, register-oblivious.

## 2. Eq. (18) — kết luận đính chính

### Printed equation

Paper Section 4.2, printed page 8:12:

$$
\begin{cases}
c_d\le c_s,&it_s=it_d,\\
c_d>c_s,&it_s>it_d.
\end{cases}
$$

Table 2, Eq. (3), Figure 3 và satisfying literals lại dùng reverse folding:

$$t=H-(it+1)II+c.$$

Back edge $7\to3$ là phản ví dụ nội tại:

| | Source 7 | Destination 3 |
|---|---:|---:|
| cycle | 0 | 1 |
| iteration | 0 | 1 |
| absolute time | 2 | 0 |

Với `d=1`, `II=3`:

$$\Delta=0+3-2=1.$$

Dependency hợp lệ nhưng printed Eq. (18) từ chối vì `0>1` sai. Stage 1 conclusion “paper Eq. (18) đúng theo forward convention” thiếu đối chiếu với convention thực tế của paper example và được rút lại.

### Convention-specific corrections

Forward, $t=it\cdot II+c$:

$$\Delta=(it_d-it_s+d)II+c_d-c_s,$$

$$
\begin{cases}
it_s=it_d+d,&c_d>c_s,\\
it_s=it_d+d-1,&c_d\le c_s.
\end{cases}
$$

Reverse:

$$\Delta=(it_s-it_d+d)II+c_d-c_s,$$

$$
\begin{cases}
it_s=it_d-d,&c_d>c_s,\\
it_s=it_d+1-d,&c_d\le c_s.
\end{cases}
$$

Official temporal code dùng forward KMS và phù hợp với forward subset. Original/corrected reproduction dùng reverse KMS nhưng copy printed branch nên sai. `cgra_verified.py` đã dùng reverse general relation đúng; closure không sửa baseline.

**Classification:** printed paper `COUNTEREXAMPLE_FOUND`; official forward temporal branch `PROVEN_CORRECT` trong temporal subset; verified relation `CORRECTED_AND_PROVEN`.

## 3. Paper running example — full execution

Test không còn chỉ fold constants hard-code. Nó gọi thực tế:

```text
DFG → build_ASAP_ALAP → build_MS → build_KMS
    → build_var_info → C1/C2/C3 → fixed assignment solve
    → independent absolute-time validator
```

Kết quả:

- tái hiện toàn bộ ASAP/ALAP/MS trong Table 1;
- tái hiện mọi `(node,cycle,iteration)` trong Table 2;
- mọi satisfying literal cuối Section 4.2 thuộc generated candidate domain;
- fixed paper assignment SAT dưới verified constraints;
- decoded Figure 3(b) mapping hợp lệ theo independent validator;
- printed Eq. (18), nếu áp literal, không chấp nhận edge 7→3.

Do đó mapping example là valid, nhưng displayed formula set của paper không tự nhất quán với example.

## 4. Official implementation evidence

Adapter dùng actual official `DFG.node`, `DFG.edge`, `DFG` containers và chỉ cung cấp mandatory star input. Nó gọi trực tiếp:

```text
generateASAP → generateALAP → generateMS → generateKMS(II=2)
→ addConstraint1 → addConstraint2 → addConstraint3 → Z3 check
```

Observed:

- official tự tạo `scheduleLen+1 = H = 2`;
- ASAP/ALAP/MS: `A@0`, bốn consumers `@1`;
- KMS giữ cả bốn consumers tại cycle 1;
- official fixed-II constraints trả UNSAT;
- independent oracle tìm witness tại horizon 3;
- corrected Stage 2 mapper trả SAT tại cùng `II=2`.

Đây là full **schedule-to-constraints fixed-II component pipeline** evidence. Nó không chạy parser/LLVM, automatic II progression, decode/assembly hoặc RA, nên không được gọi là full official toolchain verification.

Lite evidence chỉ gọi pinned `generateKMS` trên supplied MS và tái hiện restricted domain. Không có claim full Lite SAT mapper execution.

## 5. Sufficient horizon implementation review

Implementation khớp proof:

$$b_e=\max(|1-\delta II|,|(1-\delta)II|),$$

$$B_C=\sum_{e\in T_C}b_e,\qquad H^*=\max_C(2B_C+II).$$

`build_complete_time_domain` sinh mọi integer time:

$$t\in[0,H^*-1]$$

cho mọi node. Nó không dùng ASAP/ALAP pruning. Regression bao phủ componentwise translations theo bội số `II`, disconnected components, isolated nodes, distance lớn hơn 1, multiple edges, self-loop, preservation của cross-component resource slots và empty DFG.

ASAP/ALAP với deadline `H*` có thể là hướng giảm domain trong tương lai nhưng chưa được chứng minh hoặc triển khai; closure không tối ưu horizon/CNF/solver.

## 6. Trả lời closure questions

1. **Paper sai ở đâu?** Eq. (4)/(5) set definitions, Eq. (6), Eq. (17), diễn giải Eq. (10), printed Eq. (18) so với reverse example, và global-superset KMS claim thiếu horizon condition.
2. **Official implementation sai ở đâu?** Back-edge preservation bug đã xác nhận; critical-path candidate generation gây false UNSAT trên mandatory example. Official temporal Eq. (18)-shaped branch đúng với forward labels của code.
3. **Original reproduction sai ở đâu?** Eq. (6), Eq. (17), reverse Eq. (18), KMS `II>H`, và critical-path horizon global incompleteness.
4. **Đã sửa/chứng minh gì?** Verified fixed-domain formulation, cyclic preservation, convention-specific timing, sufficient finite horizon, complete time domain, safe decode và independent validation.
5. **Stage 1 cần đính chính gì?** Không được gọi paper Eq. (18) correct: equation forward-shaped không nhất quán với reverse Table 2/running example. Tổng 18 equations, 8 `PROVEN_CORRECT`, 10 `CORRECTED_AND_PROVEN` không đổi; số paper formula/semantic findings tăng từ 5 lên 6.
6. **Fixed-II guarantee ở đâu?** Sound và existence-complete trong stated unit-latency, direct-connectivity, one-period-delay, register-oblivious model.
7. **Bằng chứng còn giới hạn gì?** Không finite RA, routing, multi-cycle latency, delay > II, heterogeneous resources, branch/operation restrictions, minimum-II search hoặc optimization. Official evidence dừng ở schedule-to-constraints component pipeline; Lite dừng ở KMS construction.

## 7. Execution và reproducibility

- Full suite: **149 PASS, 0 FAIL, 0 SKIP**.
- Prior checkpoint: 143 tests; closure thêm 6 regressions.
- Fixed-assignment differential coverage giữ nguyên: 130 Stage 1 + 216 Stage 2.
- Clean-checkout execution: PASS, xem `results/mapping_test_execution.log`.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-audit.txt
git clone https://github.com/CristianTirelli/SAT-MapIt.git /tmp/sat-mapit-official
git -C /tmp/sat-mapit-official checkout --detach 82c30993b087fb1b836f7e5d485bcc6db04b6fe7
git clone https://github.com/CristianTirelli/SAT-MapIt-Lite.git /tmp/sat-mapit-lite
git -C /tmp/sat-mapit-lite checkout --detach 65f042e4f1e8cf488b366cbc58a5daeea9a308f4
SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official \
SAT_MAPIT_LITE_DIR=/tmp/sat-mapit-lite \
.venv/bin/python -m pytest -vv
```

Stage 2 dừng tại closure này và chờ Research Supervisor approval trước Stage 3.

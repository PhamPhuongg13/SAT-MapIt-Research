# Mathematical Correctness Audit - Round 2 Closure Report

## 1. Provenance và scope

- Round 1 checkpoint: `a73add2c0417b7156ae84087cc22e0a87ef2f1e3`.
- Official SAT-MapIt under test: `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`.
- Branch: `research/mathematical-correctness-audit`.
- Scope: mathematical correctness only; không search optimization, pruning, register allocation hay routing algorithm.

Round 1 không được audit lại từ đầu. Các proof hợp lệ được giữ; Round 2 đóng các issue do Research Supervisor chỉ định.

## 2. Task 1 - Official back-edge preservation issue

### Source

Official `mapper/mapper.py:466-485`, branch:

```python
elif it1 > it2 and cs < cd:
    ...
    elif distance > 1:
        for ci in range(cs + 1, II):
            ...
        for ci in range(0, cd):
            ...
```

### Counterexample

- $II=4$, $c_s=0$, $c_d=2$.
- Forward labels: $it_s=1$, $it_d=0$.
- DFG edge distance $\delta=1$.
- Source PE0, destination PE1, direct edge PE0→PE1.

Forward true delay:

$$
\Delta=(it_d-it_s+\delta)II+c_d-c_s
=(0-1+1)4+2-0=2.
$$

Expected open interval contains only cycle 1. Official ranges produce cycles `{1,2,3} ∪ {0,1} = {0,1,2,3}`. Cycle 0 is the source cycle; `cycle_pe_literals[0][PE0]` means source PE is empty, so it contradicts the selected source literal itself.

### End-to-end execution

Test `tests/test_official_backedge_integration.py` loads official source only when `SAT_MAPIT_OFFICIAL_DIR` points to a checkout whose HEAD equals the pinned SHA. Synthetic mobility points are legitimate forward folds:

- target source $t=4\mapsto(c=0,it=1)$;
- target destination $t=2\mapsto(c=2,it=0)$;
- a second ordinary dependency $t=0\to t=1$ on PE1 is also present and satisfied.

C1 and C2 alone are SAT. Official C3 returns encoded=true but Z3 result becomes UNSAT. The equivalent reverse-convention domain with both dependencies is SAT under `cgra_verified.py`.

**Finding:** confirmed official implementation false UNSAT for this fixed domain. Đây là lỗi của nhánh preservation cụ thể, không phải tuyên bố toàn SAT-MapIt algorithm sai.

### Correction

Minimal local correction cho đúng branch này là `range(cs + 1, cd)`. Correction robust hơn và được verified formulation dùng:

$$
\{(c_s+k)\bmod II:1\le k<\Delta\}.
$$

Cách này tự loại source/destination endpoints và đúng cho non-wrap, wrap, full-period, `II=1`.

**Status:** `OFFICIAL_IMPLEMENTATION_ISSUE_CONFIRMED`.

## 3. Task 2 - KMS domain khi II > H

Round 1 reproduction chỉ fold original MS nên hai independent nodes với `H=1, II=2` cùng chỉ có một cycle candidate. Round 2 dùng slack $S=II-H$ và mở rộng mỗi mobility point bằng shifts `0..S` trước folding.

Nếu original $MS(n)=[a,b]$, union shifts bằng `[a,b+S]`, chính là mobility interval khi common deadline tăng từ $H$ lên $II$. Tests xác nhận:

- missing two-cycle candidate được phục hồi;
- `build_var_info` expose cả hai cycles;
- inverse folding khôi phục đúng extended interval;
- khi $II\le H$, result không đổi.

**Claim được chứng minh:** completeness của KMS construction đối với extended MS interval. **Không claim:** global scheduling completeness.

**Status:** `CORRECTED_AND_PROVEN` trong stated construction assumptions.

## 4. Task 3 - Remaining formula issues

### Eq. (2)

RecII hiện được tính trên tổng latency/tổng distance của whole simple recurrence cycle, gồm self-loop. Test hai-node cycle `(latency 2+3, distance 0+1)` cho bound 5; per-edge reasoning sẽ sai. Self-loop latency 5, distance 2 cho bound 3. Zero-distance recurrence bị reject vì không có finite II.

### Eq. (9) và Eq. (10)

True delay và modulo residue là hai đại lượng riêng. Gamma/Zeta classification dùng true delay. Tại `II=1`, valid delay là 1 dù modulo residue 0, nên classification là gamma. Full-period delay có residue 0 nhưng true delay II và dùng zeta nếu II>1.

### Eq. (12)

Temporal candidate set $P_e$, connectivity set $A_e$ và same-PE subset $B_e$ được định nghĩa explicit. Differential test so ba sets với independent oracle.

### Eq. (14)

Same PE được nhận trước khi đọc adjacency, không cần topology self-loop. Test valid same-PE delay-2 mapping dùng distinct cycles và intervening instruction; zeta1 làm mapping SAT trong register-oblivious model. Distinct nodes same PE/same cycle được C2 reject và không được dùng làm Eq. (14) evidence. Self-loop recurrence tại `II=1` cũng được kiểm tra.

## 5. Task 4 - Group 1 regression

| Equation | Regression result |
|---|---|
| (4) | Empty/single/multiple domain và auxiliary projection vẫn PASS |
| (5) | Resource key vẫn là `(PE,cycle)`, khác iteration vẫn conflict |
| (6) | Paper counterexample dùng forward labels; reproduction counterexample dùng reverse labels; cả hai tách biệt và PASS |
| (8) | Edge-wise OR / all-edge conjunction vẫn equivalent với oracle |
| (17) | All cycle pairs `II=1..6`, wrap và full-period vẫn PASS |
| (18) | Ordinary/back general distance relation và C3 integration vẫn PASS |

Không proof hợp lệ nào của Round 1 bị hạ trạng thái.

## 6. Task 5 - Extended differential verification

Round 2 thêm 66 fixed mappings ngoài 64 mappings Round 1, tổng 130 mapping assignments được so CNF-vs-independent semantics. Scenarios bao phủ:

- `II=1`, ordinary và back dependency;
- nhiều KMS iterations;
- ordinary wrap-around;
- full-period delay;
- self-loop recurrence;
- fan-in (multiple producers) và fan-out (multiple consumers);
- directed asymmetric connectivity;
- valid và invalid resource/connectivity/preservation assignments.

Mỗi assignment fix toàn mapping variables; SAT solver chỉ existentially chọn auxiliaries. Equality hai chiều được kiểm tra:

$$F(M)\Rightarrow P(M),\qquad P(M)\Rightarrow F(M).$$

**Result:** mọi comparison PASS trong fixed-domain, unit-latency, register-oblivious scope.

## 7. Task 6 - Reproducibility

### Clean checkout - core suite

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-audit.txt
.venv/bin/python -m pytest -vv
```

Official integration test sẽ skip nếu không có pinned checkout. Để chạy full audit:

```bash
git clone https://github.com/CristianTirelli/SAT-MapIt.git /tmp/sat-mapit-official
git -C /tmp/sat-mapit-official checkout --detach 82c30993b087fb1b836f7e5d485bcc6db04b6fe7
SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m pytest -vv
```

`requirements-audit.txt` chứa `python-sat`, `pytest` và `z3-solver`; `.venv`, caches và official checkout không được commit.

## 8. Execution summary

- Tests collected with official integration enabled: **114**.
- PASS: **114**.
- FAIL: **0**.
- Fixed mappings differentially checked: **130**.
- Official pinned integration: **executed, false UNSAT reproduced**.
- Fresh temporary venv installed only from `requirements-audit.txt`: **114/114 PASS**.
- Log: `results/test_execution.log`.

## 9. Issue classification

| Issue | Classification |
|---|---|
| Eq. (4)/(5)/(6)/(17) displayed definitions | Paper notation/formulation issue |
| Back-edge non-wrap preservation ranges | Official implementation issue |
| Printed Eq. (18) với reverse labels của Table 2 | Paper formulation issue |
| Reverse Eq. (18), old KMS missing candidates | Reproduction issue |
| Unit latency, delay ≤ II, register-oblivious zeta1 | Modeling restriction |

## 10. Final Round 2 status

All requested closure tasks have executable evidence and explicit assumptions. Không merge `main`, không tạo PR, không chuyển sang optimization.

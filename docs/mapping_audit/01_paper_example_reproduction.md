# Tái hiện running example của paper

## Source extraction

- Figure 2(c), printed page 8:6: DFG 11 nodes; red edges là loop-carried dependencies.
- Figure 3, page 8:7: modulo schedule và mapping trên CGRA `2×2`.
- Table 1, page 8:8: ASAP, ALAP, MS.
- Table 2 và Eq. (3), page 8:9: KMS với `II=3`.
- Satisfying literals cuối Section 4.2, page 8:12.

DFG được đọc từ Figure 2(c):

```text
ordinary: 1→10, 10→11, 3→7, 3→5, 5→6, 4→6,
          7→8, 6→8, 8→9, 2→9
back:     10→1, 7→3, 6→4, 9→2   (distance 1)
```

## Table 1

| Node | ASAP | ALAP | MS |
|---|---:|---:|---|
| 1 | 0 | 2 | `{0,1,2}` |
| 2 | 0 | 3 | `{0,1,2,3}` |
| 3 | 0 | 0 | `{0}` |
| 4 | 0 | 1 | `{0,1}` |
| 5 | 1 | 1 | `{1}` |
| 6 | 2 | 2 | `{2}` |
| 7 | 1 | 2 | `{1,2}` |
| 8 | 3 | 3 | `{3}` |
| 9 | 4 | 4 | `{4}` |
| 10 | 1 | 3 | `{1,2,3}` |
| 11 | 2 | 4 | `{2,3,4}` |

Các giá trị khớp Table 1 và unit-latency zero-distance DAG.

## Indexing audit

Paper dùng reverse folding với `H=5`, `II=3`:

$$c=(t-H)\bmod II,\qquad it=\left\lfloor\frac{H-1-t}{II}\right\rfloor,$$

$$t=H-(it+1)II+c.$$

Vì vậy node 3 ở absolute time `t=0` trở thành `(c=1,it=1)`, đúng Table 2 và Eq. (3). Reproduction dùng cùng reverse convention. Official `mapper.py:186-197` dùng forward convention `c=t mod II`, `it=floor(t/II)`; temporal branches của official cũng theo forward labels. Hai representation khác nhau bởi phase/iteration relabeling, không tự thân là correctness issue, nhưng công thức temporal phải đổi theo convention.

## Eq. (18) reconciliation

Printed Eq. (18) có nhánh $c_d>c_s\Rightarrow it_s>it_d$. Back edge $7\to3$ trong chính satisfying assignment có:

$$II=3,\quad(c_s,it_s,t_s)=(0,0,2),\quad(c_d,it_d,t_d)=(1,1,0).$$

$$\Delta=t_d+II-t_s=1.$$

Dependency hợp lệ nhưng printed Eq. (18) từ chối vì `0 > 1` sai. Equation có dạng đúng cho forward labels của official, không đúng cho reverse labels của Table 2. Reverse correction cho `d=1`, nhánh `c_d>c_s`, là `it_s=it_d-1`.

## Paper assignment

Decode 11 literals cuối Section 4.2 cho kết quả:

| Node | PE | Cycle | Iteration | Absolute time |
|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 0 |
| 2 | 0 | 1 | 0 | 3 |
| 3 | 3 | 1 | 1 | 0 |
| 4 | 2 | 2 | 1 | 1 |
| 5 | 3 | 2 | 1 | 1 |
| 6 | 2 | 0 | 0 | 2 |
| 7 | 3 | 0 | 0 | 2 |
| 8 | 2 | 1 | 0 | 3 |
| 9 | 0 | 2 | 0 | 4 |
| 10 | 1 | 2 | 1 | 1 |
| 11 | 1 | 0 | 0 | 2 |

Mapping khớp Figure 3(b). Independent validator xác nhận C1, C2, timing, 2×2 mesh connectivity và preservation. Verified C1/C2/C3 cũng nhận assignment.

## Evidence

- `tests/test_paper_running_example.py`: implementation thực sự chạy `DFG → ASAP/ALAP → MS → KMS → literals → C1/C2/C3`, tái hiện toàn bộ Tables 1–2, xác nhận paper assignment thuộc generated domain và được oracle chấp nhận.
- `tests/test_temporal_constraints.py`: regression cho edge 7→3 xác nhận printed Eq. (18) false rejection và verified relation nhận mapping.
- Status: **PROVEN_CORRECT** cho running example đã extract và stated model.
- Printed Eq. (18): **COUNTEREXAMPLE_FOUND**.
- Giới hạn: Figure không ghi numeric distance cạnh đỏ; audit dùng distance 1 như paper prose/example và official DFG convention.

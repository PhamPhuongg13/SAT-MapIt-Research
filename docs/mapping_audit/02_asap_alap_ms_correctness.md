# ASAP, ALAP và Mobility Schedule

## Intended semantics

Với subgraph gồm các edge distance 0 và latency nguyên dương:

$$ASAP(v)=\max_{(u,v)}(ASAP(u)+latency(u)),$$

nguồn có ASAP 0. Với common deadline `T`:

$$ALAP(u)=\min_{(u,v)}(ALAP(v)-latency(u)),$$

sink có `ALAP=T-latency`. Mobility domain là mọi integer point giữa hai bounds.

## Proof

Trên zero-distance DAG, topological induction chứng minh ASAP là lower bound khả thi nhỏ nhất: mọi predecessor đã có earliest time trước khi xử lý node; lấy maximum là cần và đủ. Reverse induction chứng minh ALAP là upper bound khả thi lớn nhất đối với deadline đã cho. Vì constraints là difference constraints trên DAG và thời gian nguyên, mọi point trong interval node-wise được dùng làm candidate; tuy nhiên lựa chọn đồng thời vẫn phải thỏa dependencies/C2/C3.

Loop-carried edge không ràng buộc single-iteration ASAP/ALAP; nó được kiểm tra sau bằng `t_d+δII-t_s`. Zero-distance cycle, kể cả self-loop, không có topological schedule và bị reject.

## Deadline và completeness

Paper/official dùng critical-path length làm `H`. Điều này đủ cho precedence-only zero-distance schedule nhưng không nhất thiết đủ khi resource, connectivity hoặc preservation buộc kéo dài schedule. Do đó:

- MS complete đối với deadline `T` đã cho;
- không suy ra `T` complete cho fixed-II mapping existence.

Empty MS biểu thị deadline infeasible; không phải bằng chứng global UNSAT.

## Cross-check

- Reproduction `src/cgra_original.py:55-116`: bỏ edge `distance>0`, phát hiện zero-distance cycle, đúng semantics trên.
- Official `mapper/mapper.py:84-184`: traversal dựa vào `phi` roots và bỏ successor `phi`; đúng với intended LLVM-phi shape của tool nhưng không phải generic cyclic-DFG algorithm. Với arbitrary non-phi recurrence/self-loop, behavior không cung cấp general proof.
- Lite `Mapper/Mapper.py:82-200`: cùng construction.

## Computational evidence

`tests/test_mobility_domain.py` bao phủ empty, singleton, chain, fork, join, diamond, disconnected graph, multiple sources/sinks, loop-carried edge, self-loop, zero-distance cycle, feasible/infeasible deadline và MS boundary.

Status:

- ASAP/ALAP/MS reproduction: **PROVEN_CORRECT** cho zero-distance DAG và deadline đã cho.
- Official generic cyclic-DFG completeness: **AMBIGUOUS_SPECIFICATION** ngoài LLVM-phi assumptions.
- Critical-path horizon global completeness: **COUNTEREXAMPLE_FOUND**, xem tài liệu 03.

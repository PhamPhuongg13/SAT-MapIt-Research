# RA-00 — Source Fidelity and Architecture Audit

## 1. Provenance

- **Paper:** Tirelli et al., *SAT-based Exact Modulo Scheduling Mapping for Resource-Constrained CGRAs*, ACM JETC 20(3), Article 8 (2024), DOI `10.1145/3663675` (`SAT-MapIt.pdf`).
- **Official SAT-MapIt Commit:** `82c30993b087fb1b836f7e5d485bcc6db04b6fe7` (`/tmp/sat-mapit-official`).
- **Original Reproduction Commit:** `fa077f8587607218b04e26cc41c9184c56e49ce5` (`src/register_allocator_original.py`, SHA256 `e8fde346...`).
- **Learning Implementation:** `src/register_allocator.py` (untracked working-tree baseline, SHA256 `03cfa271...`).

---

## 2. Verification of the 15 Hardware & ISA Architecture Questions

| # | Architecture Question | Finding & Evidence | Status |
|---|---|---|---|
| 1 | **OR per PE** | **1 Output Register (`ROUT`) per PE.** `SAT-MapIt.pdf` p. 18 Fig. 9(b) (single `Output register`), p. 19 Sec. 6 (*"the PE output register"*), `ISA.py:2` (`ROUT = -1`), `instruction.py:38-40`. | `CONFIRMED` |
| 2 | **IR per PE** | **4 in paper & `interference.py:55`** (`rf_size = 4`; p. 14 *"four local registers"*; p. 18 Fig. 9(b) 4 RF words; p. 19 *"four-word register file"*). CLI default is `5` in `main.py:43` (`CGRA_R = 100` global at `main.py:32`, `R=10` in `cgralang:5`). Coloring bug in `RegisterAllocator.py:87` uses `range(rf_size, -1, -1)` ($R+1$ values). | `CONFIRMED` |
| 3 | **Operation latency** | **1 CGRA-cycle in compiler/SAT/RA model** (`DFG.py:14, 98, 216`, `mapper.py:93, 122`). At hardware level (`SAT-MapIt.pdf` p. 22 Sec. 7.1), `LWD`/`LWI` take 2 clock cycles and CGRA-cycle stalls until all concurrent memory accesses finish, preserving 1-CGRA-cycle logical latency. | `CONFIRMED` |
| 4 | **Operand read timing** | **Synchronous read at consumer's scheduled cycle $c_d$** of values produced $\ge 1$ CGRA-cycle earlier (`mapper.py:299, 363`, `SAT-MapIt.pdf` Eq. 6 p. 10). Exact sub-cycle phase (start-of-cycle register read vs combinational ALU) is not explicitly specified in paper text. | `CONFIRMED` / `ARCHITECTURE_DEPENDENT` |
| 5 | **Output write timing** | **Available from cycle $c_s + 1$ onward** (`mapper.py:303, 367`, `RegisterAllocator.py:464`). Exact clock-edge timing is undocumented in text. | `CONFIRMED` / `ARCHITECTURE_DEPENDENT` |
| 6 | **Read-before-write vs write-before-read** | **Undocumented explicitly, but Read-Before-Write (RBW) is implicitly required** by both SAT C3 (same-PE `distance=1` uses `ROUT` at `cd` while `d` writes `ROUT` at `cd`: `mapper.py:303, 367`, Fig. 6 p. 13) and non-wrapping `generateOverlaps` (`RegisterAllocator.py:436` uses strict `<`). Official wrap-around branch (`RegisterAllocator.py:406`) inconsistently uses `<=`/`>=`. | `ARCHITECTURE_DEPENDENT` |
| 7 | **OR written on every op execution?** | **SAT C3 assumes YES** (`mapper.py:307-308, 371-372, 388-391` forbid any op on `p1` during intermediate cycles of an OR dependency). However, `instruction.py:38-45, 112-167` encodes a single destination (`outreg`: either `ROUT` or `Rk`), and `SAT-MapIt.pdf` p. 18 line 442 states *"where the output is stored"* (singular), leaving open whether writing `Rk` leaves `ROUT` untouched or still updates `ROUT`. | `ARCHITECTURE_DEPENDENT` |
| 8 | **Simultaneous OR and IR write?** | **Disallowed in `instruction.py` assembly syntax** (single `outreg` field: `-1` $\to$ `ROUT`, $\ge 0$ $\to$ `Rk`). Ambiguous in Fig. 9(b) (wires from ALU branch to both RF and Output register without a drawn mux). Official `RegisterAllocator.py:155-293` implicitly assumes simultaneous OR+IR whenever a producer has both a cross-PE consumer and a same-PE IR consumer. | `ARCHITECTURE_DEPENDENT` |
| 9 | **Multiple consumers reading same register?** | **Supported for OR** in C3 & `assignRegisters`. **Broken in Official RA for multiple same-PE IR consumers**: `addNodes` (`RegisterAllocator.py:454-468`) creates one interval per edge, `removeOverlappingIntervals` is commented out (`line 381`), causing self-interference, inflated color demand, and silent `outreg` overwrites (`interference.py:86`). | `CONFIRMED` |
| 10 | **Read/write port limits?** | **No RF/OR port limits documented or enforced** beyond 1 instruction/PE/cycle (up to 2 data operands `opA`, `opB` + 1 write `outreg`). DMA/bus has 1 I/O port per CGRA column (`SAT-MapIt.pdf` p. 18, 22). Note `instruction.py:93-106` forbids `IR` in `muxflag` (`BSFA`/`BZFA`), consistent with p. 19's 1-bit `Flag register` and `mapper.py:297`. | `CONFIRMED` |
| 11 | **Self-loop dependency support?** | **Unsupported in both Official C3 and Official RA.** `mapper.py:493` skips `p1 == p2` for `it1 == it2 and cs == cd`; `interference.py:117-119` exits with `"Need Register: Error 1"` when `time_s == time_d`. | `CONFIRMED` |
| 12 | **Register forwarding support?** | **No same-cycle forwarding/bypass.** Minimum dependency delay is 1 CGRA-cycle (`mapper.py:299, 363`, `SAT-MapIt.pdf` Eq. 6). | `CONFIRMED` |
| 13 | **Prologue/epilogue dependence?** | **Official RA ignores `pke`, `prolog`, `epilog`, `init`, `fini`** (`RegisterAllocator.py:13` stores `self.pke` but never reads it). However, `mapper.py:986-1153` runs `generateInit`/`generateFini` *after* RA, reading `ra.rf` and reusing kernel `instruction` objects across prologue/epilogue without checking cross-boundary liveness. | `CONFIRMED` |
| 14 | **Cross-PE IR access?** | **Unsupported; IRs are strictly PE-local.** Neighbor PEs can only read `RCR/RCL/RCT/RCB` (neighbor `ROUT`), `SAT-MapIt.pdf` p. 12 & 19, `ISA.py:3-6`, `instruction.py:49-89`. | `CONFIRMED` |
| 15 | **Two operands reading same register?** | **Supported.** `RegisterAllocator.py:296-297` copies `opB = opA` when `ROp == LOp`; Fig. 9(b) shows two independent operand muxes. Only dual `CONST` operands are disallowed (`instruction.py:24, 33-36`, `RegisterAllocator.py:313-316`). | `CONFIRMED` |

---

## 3. Four-Way Comparison: Paper → Official → Original Reproduction → Learning

| Component | Paper (Sec. 4.3, 6) | Official (`82c3099`) | Original Repro (`src/register_allocator_original.py`) | Learning (`src/register_allocator.py`) |
|---|---|---|---|---|
| **OR Preservation (`needRegister`)** | Text references SSA + interference graph; Sec. 4.2 $\zeta_2$ forbids intermediate PE ops. | `interference.py:108-132`: `time_s == time_d` $\to$ `exit(0)`. | Exact snake_case reproduction (`:75-97`). | `need_register` (`:19-35`): handles `time_s == time_d` as $\Delta = II$. |
| **Live Range Granularity** | "exploits the SSA format" (`[16]` Hack & Goos). | Per-edge `interval` (`RegisterAllocator.py:454-468`); `removeOverlappingIntervals` commented out (`:381`). | Exact reproduction (`:544-580`); dead methods omitted. | Per-`(pe, producer)` merged by `max(end)` (`:39-71`). |
| **Delay & Iteration Labels** | Forward Eq. (18) vs reverse Table 2. | Ignores `it` and `distance` in RA; uses `kernel` cycles only. | Exact reproduction (`adapt_mapping` drops `it` & `distance`). | Reverse-convention $\Delta$ checked `1 <= delta <= II` only for same-PE IR edges (`:54-57`). |
| **Overlap Detection** | Not detailed in paper text. | Asymmetric wrap-around (`<=`/`>=` at `:406` vs `<` at `:419, 436`). | Exact reproduction (`:486-540`). | Symmetric 3-shift `(-II, 0, II)` half-open check (`:75-88`). |
| **Graph Coloring** | Exact $n$-coloring; failure increments $II$ (Fig. 4, Sec. 4.3). | Broken PEO (`tmp_max` never reset), `max_deg + 1 > rf_size` check, `exit(0)`, `range(rf_size, -1, -1)` ($R+1$ colors), class-level `interference_graphs = {}`. | Exact reproduction (`:104, 138-207`). | Pure recursive backtracking over `0..R-1`; returns `{"success": False}` (`:117-158`). |
| **Register Assignment & ISA** | Sec. 6: single output destination (`outreg`); neighbor reads `ROUT`. | `assignRegisters` assigns `RC*` for cross-PE regardless of `outreg`, `outreg` for same-PE when `outreg != -1`, `CONST`, `LOp == ROp`. | Exact reproduction (`:219-456`). | Abstract per-edge `"OR"` / `"IR"` dict; omits `RC*`, constants, ports, and single-dest conflict check. |

### Exact Fidelity Verification (`Official` vs `src/register_allocator_original.py`)
After normalizing the 14 `camelCase` $\to$ `snake_case` identifier renames and omitting the 4 dead/commented methods from `interference.py` (`interval.__del__`, `interference.__del__`, `removeOverlappingIntervals`, `printDot`), `src/register_allocator_original.py:101-579` has **zero logic, control-flow, or expression differences** relative to `/tmp/sat-mapit-official/mapper/RegisterAllocator.py:5-483`.

---

## 4. Architectural Modeling Condition Established for Subsequent Audits

Because `SAT-MapIt.pdf` leaves two hardware behaviors ambiguous/undocumented (Question 6: RBW vs WBR; Questions 7–8: Always-Write-OR vs Single-Destination ISA), all subsequent audit reports (`RA-01` through `RA-15`) explicitly evaluate and report results under **explicitly parameterized hardware models**:
1. **`Model M_abstract` (`RBW + Always-Write-OR + NOP-preserves-OR`)**: Matches SAT C3 (`Z^2`) and `register_allocator.py`'s intended semantics (every op writes `ROUT` and optionally one `R_k`; operands read before writeback).
2. **`Model M_isa` (`RBW + Single-Destination + NOP-preserves-OR`)**: Matches OpenEdgeCGRA `instruction.py` (`outreg` writes EITHER `ROUT` OR `R_k`, not both).
3. **`Model M_wbr` (`WBR`)**: Evaluated as a sensitivity model to prove why WBR is incompatible with SAT-MapIt's `gamma` and half-open `[start, end)` semantics.

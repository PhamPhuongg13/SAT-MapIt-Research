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
| 6 | **Read-before-write vs write-before-read** | **Read-Before-Write (RBW) confirmed in OpenEdgeCGRA RTL** (`4a179fc`: `hw/rtl/reg_file.sv:24,26-34` combinational RF read + `posedge clk_i` write; `hw/rtl/cgra_rcs.sv:224-259,353` combinational operand mux + `posedge clk_i` `rcs_res_reg` write; static RTL inspection, dynamic Verilog simulation not run). Implicitly assumed by SAT C3 (`mapper.py:303, 367`) and `RegisterAllocator.py:436` (`<`), whereas wrap-around `RegisterAllocator.py:406` inconsistently uses `<=`/`>=`. | `CONFIRMED (RTL_STATIC)` |
| 7 | **OR written on every op execution?** | **YES in OpenEdgeCGRA RTL (`always_write_or` / `M_abstract`)**, EXCEPT NOPs (`cgra_rcs.sv:241-245`, `datapath.sv:82` `rc_nop_o = (alu_op == CGRA_ALU_NOP)` preserves `rcs_res_reg`!). Every non-NOP, non-store op drives `result_o = alu_res` (`datapath.sv:75-76,150-156`) and latches `rcs_res_reg` (`ROUT`) even when `reg_we=1` writes `reg_file[reg_sel]` (`cgra_bitstream_gen.py.tpl:166-170,268-275`). By contrast, SAT-MapIt's assembly encoder `instruction.py:38-45,112-167` prints a **single** `outreg` destination (`ROUT` or `Rk`), creating the toolchain vs RTL discrepancy formalized below as `M_abstract` vs `M_isa_conservative` vs `M_isa_general`. | `CONFIRMED (RTL_VS_ISA_SPLIT)` |
| 8 | **Simultaneous OR and IR write?** | **YES in OpenEdgeCGRA RTL, NO in `instruction.py` text ISA.** In RTL (`cgra_rcs.sv:241-245`, `reg_file.sv:26-34`, `cgra_bitstream_gen.py.tpl:166-170,268-275`), asserting `reg_we=1` writes BOTH `reg_file[reg_sel]` (`R_k`) AND `rcs_res_reg` (`ROUT`) on the same `posedge clk_i` (`M_abstract`). However, `instruction.py:38-45` encodes only one `outreg` field (`-1` $\to$ `ROUT`, $\ge 0$ $\to$ `Rk`). If a single-destination target ISA prevents `ROUT` writes when `outreg >= 0` (`M_isa_general` / `M_isa_conservative`), Official `RegisterAllocator.py:155-293` silently assumes simultaneous OR+IR. | `CONFIRMED (RTL_VS_ISA_SPLIT)` |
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

## 4. OpenEdgeCGRA RTL Evidence & Parameterized Hardware Models

Inspection of public `https://github.com/esl-epfl/OpenEdgeCGRA` at commit `4a179fcf6faee18765f66baa0a30af91e3840728` (`/tmp/openedgecgra`, static RTL & bitstream template inspection; dynamic Verilog RTL simulation **not** run) directly resolves Q6–Q8 for the OpenEdgeCGRA hardware target:

| Hardware Semantic | OpenEdgeCGRA RTL Evidence (`4a179fc`) | Implication for SAT-MapIt Models |
|---|---|---|
| **Read vs Write Order** | `hw/rtl/reg_file.sv:24,26-34` (combinational read, `posedge clk_i` write) and `hw/rtl/cgra_rcs.sv:224-259,353` (combinational operand muxes read current `rcs_res_reg` before `posedge clk_i` writeback). | **`read_before_write` (`RBW`) holds strictly.** |
| **NOP `ROUT` Preservation** | `hw/rtl/datapath.sv:82` (`rc_nop_o = (alu_op == CGRA_ALU_NOP)`) and `hw/rtl/cgra_rcs.sv:241-245` (`if (!rc_nop_o) begin rcs_res_reg <= rc_res; ... end`). | **`nop_preserves_or = True` holds strictly.** (Note `SWR`/`SWI` set `we=1` or skip RF/output depending on ALU op, `datapath.sv:75-76,150-156`.) |
| **`ROUT` vs `R_k` Write Coupling** | `hw/rtl/cgra_rcs.sv:241-245`, `hw/rtl/reg_file.sv:26-34`, and `util/cgra_bitstream_gen.py.tpl:166-170,268-275`: `result_o = alu_res` is **not** gated by `reg_we`, so every non-NOP op updates `rcs_res_reg` (`ROUT`), and `reg_we=1` writes BOTH `reg_file[reg_sel]` and `rcs_res_reg`. | **OpenEdgeCGRA RTL matches `M_abstract` (`always_write_or`)**, NOT `single_destination` non-clobbering (`ir_preserves_or=True`). However, `SAT-MapIt`'s assembly printer `instruction.py:38-45` still only prints a single `outreg` token, and a hypothetical single-destination ISA requires `M_isa_general` (`RA-CE-009`)! |

Accordingly, `src/register_allocator_verified.py` and the audit oracles parameterize all four formal contracts:
1. **`M_abstract` (`RBW + always_write_or + nop_preserves_or=True`)**: Matches OpenEdgeCGRA RTL (`4a179fc`), SAT C3 (`Z^2`), and `register_allocator.py`'s intended semantics (every non-NOP writes `ROUT` and optionally one `R_k`).
2. **`M_isa_conservative` (`RBW + single_destination + ir_preserves_or=False`)**: Conservative single-destination allocator assuming non-NOP IR writes still clobber `ROUT` (matching SAT C3's intermediate-slot prohibition); returns `CONSERVATIVE_REJECT` (`success=None, proven_infeasible=False`) rather than false `PROVEN_INFEASIBLE` when conservative assumptions fail (`RA-CE-006`, `RA-CE-009`).
3. **`M_isa_general` (`RBW + single_destination + ir_preserves_or=True`)**: Exact PySAT formulation for a single-destination ISA where writing `R_k` leaves `ROUT` untouched (`RA-CE-009`: intermediate consumer-free ops may emit a dummy `R_k` write to preserve `ROUT`).
4. **`M_wbr` (`write_before_read`)**: Sensitivity model demonstrating incompatibility with SAT-MapIt's $\gamma$ and half-open `[start, end)` semantics.

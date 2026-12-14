# RAMP (`MPSLab-ASU/ccf`) Compatibility Assessment

This document records the technical assessment for **Priority #4 (Investigate RAMP integration where a valid comparison contract can be established)** under the controlled comparative evaluation scope.

## 1. Authoritative Upstream Artifacts Checked on VM `cgra`

| Version | Repository & Commit | Native Smoke Fixture (Observed in G2) | CLI & Controls |
|---|---|---|---|
| **RAMP v1.00** | `https://github.com/MPSLab-ASU/ccf` @ `1dd8772d88d867b6051226ed273f4109da41099f` | `basicmath13/CGRAExec/L1/loop32_{node,edge}.txt`, 4×4 R4 -> **II=7** (0.09s smoke) | `-X 4 -Y 4 -R 4` + input flags; `srand(time(NULL))` |
| **RAMP v2.0** | `https://github.com/MPSLab-ASU/ccf` @ `866785044bd915e4c1d5dce3d601fbe3886bd4e8` | `simple_loop/CGRAExec/L1/loop27_{node,edge}.txt`, 4×4 R4 -> **II=2** (0.04s smoke) | `-X 4 -Y 4 -R 4 -MSA 10 -MAPII 10 -MAX_MAP 50 -MAX_II 50 -LAMBDA 0.05`; `srand(time(NULL))` |

*(Note: Compiler warning `DFG.cpp` uninitialized `change` was audited in G2 (`docs/cgra_environment_setup/RAMP_COMPILER_WARNING_ANALYSIS.md`) and found unreachable in the single-threaded ASAP path when `rest.size() > 0`.)*

## 2. Semantic Incompatibility with `SAT-MapIt-Research` (`M_abstract`)

A valid row-specific comparison contract **cannot** be established between RAMP (`ccf v1.00` / `v2.0`) and `SAT-MapIt-Research` (`120fe154`) on the same direct-link II metric without altering graph semantics or architecture rules:

1. **Incompatible Input Graph Schema (`BASELINE_REPRODUCTION_AUDIT.md`, `STAGE4_PAPER_COMPATIBILITY.md`):**
   - `SAT-MapIt-Lite` / `Original` / `Research` use 4-tuple core edges `(src, dst, distance, latency)` with `latency=1` and direct-neighbor or same-PE dependencies.
   - RAMP requires typed LLVM-CCF edges (`TRU`, `PRE`, `LRE`, `SRE`) and node records with integer opcodes, datatypes, and memory-address/access pairs (`Parser.cpp:28-156`). Feeding core `(u, v, d, 1)` graphs into RAMP is unsupported without synthesizing edge types and opcodes.
2. **Dynamic Routing-Node Synthesis & Rescheduling:**
   - RAMP (`RAMP.cpp:32-77`) transforms the input DFG by inserting explicit **routing/relay nodes** across non-adjacent PEs and time steps, and enforces row-level memory bus constraints (`LRE`/`SRE` restricted to same row in `witness.py:54-55`).
   - `SAT-MapIt-Research` (`M_abstract`) has **no relay routing nodes** and **no row memory bus**; all cross-PE dependencies must map to direct 1-hop torus neighbors (`hops <= 1`) with value preservation in intermediate cycles. Comparing II across a DFG-rewriting router vs a fixed-DFG direct-link mapper conflates different optimization problems (and RAMP can succeed on graphs impossible for direct-link mapping, or fail on high-indegree CCF nodes).
3. **Uncontrolled Clock Seeding & Partial Witness Scope:**
   - RAMP uses `srand(time(NULL))`, preventing deterministic seed replay (`seed=null`), and `witness.py:188-189` confirms RAMP's emitted `kernel.sch` / `rfConfig.txt` leaves transformed routing paths, RF liveness, and memory-bus/link conflicts unverified.

## 3. Conclusion

- **Comparison Eligibility:** **INCOMPATIBLE / NOT PAIRED** against `SAT-MapIt-Research` `M_abstract`.
- RAMP v1.00 and v2.0 remain cleanly documented with their verified G2 native smoke runs (`loop32` II=7, `loop27` II=2) in `03_Author_Reproduction` and `14_Blockers` without fabricating an invalid cross-model II or speedup ratio.

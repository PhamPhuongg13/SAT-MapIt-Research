#!/usr/bin/env python3
"""Hardened standalone witness validator addressing Stage 5 Review Finding H-02
and closing all independent Codex audit loopholes.

Implements:
1. Fail-closed register & port whitelist (R<idx>, -1, 0..R-1, ROUT, RCL/RCR/RCT/RCB,
   ZERO/CONST, and strictly declared per-node constants only).
2. Complete same-PE & cross-PE producer/consumer binding (never skips when outreg=-1).
3. Full Original assembly verification (mandatory stdout log, II-length Kernel, NOP
   on unoccupied slots, DFG-opcode-to-ASM mnemonic check, Init LWD / Fini SWD tokens).
4. Independent exact per-PE circular-arc K-coloring for Research M_abstract + non-negative
   folded stages (no imports from src/).
5. Non-conflating scope status outputs (VALID_ABSTRACT_PRE_RA,
   VALID_ABSTRACT_M_ABSTRACT_RA, VALID_ORIGINAL_PHYSICAL_RA_AND_ASM).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import re
from pathlib import Path
from typing import Any

BRANCH_OPCODES = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "ble", "bgt", "br", "jmp", "j"}
TERNARY_MUX_OPCODES = {"bsfa", "bzfa"}
NEIGHBOR_DIRS = {"RCL", "RCR", "RCT", "RCB"}
CONST_WORDS = {"ZERO", "CONST"}
REG_NAME_RE = re.compile(r"^R(\d+)$")
INT_LIT_RE = re.compile(r"^-?\d+$")
ASM_TIME_RE = re.compile(r"^T\s*=\s*(\d+)\s*$")

DFG_TO_ASM_OPCODES: dict[str, set[str]] = {
    "add": {"ADD", "SADD"},
    "sub": {"SSUB", "SUB"},
    "mul": {"SMUL", "MUL"},
    "div": {"SDIV", "DIV"},
    "and": {"LAND", "AND"},
    "or": {"LOR", "OR"},
    "xor": {"LXOR", "XOR"},
    "shl": {"SLT", "SHL"},
    "ashr": {"SRT", "ASHR"},
    "lshr": {"SRT", "LSHR"},
    "beq": {"BEQ", "BNE"},
    "bne": {"BNE", "BEQ"},
    "blt": {"BLT", "BGE"},
    "bge": {"BGE", "BLT"},
    "ble": {"BLE", "BGT"},
    "bgt": {"BGT", "BLE"},
    "bsfa": {"BSFA"},
    "bzfa": {"BZFA"},
    "load": {"LWI", "LWD"},
    "store": {"SWI", "SWD"},
    "phi": {"ADD", "MV", "SADD"},
}

ALL_VALID_ASM_OPCODES = (
    {op for ops in DFG_TO_ASM_OPCODES.values() for op in ops}
    | {"NOP", "MV", "LWD", "SWD", "LWI", "SWI"}
)

STATUS_PRE_RA = "VALID_ABSTRACT_PRE_RA"
STATUS_M_ABSTRACT_RA = "VALID_ABSTRACT_M_ABSTRACT_RA"
STATUS_ORIGINAL_PHYSICAL_RA = "VALID_ORIGINAL_PHYSICAL_RA_AND_ASM"


class ValidationError(ValueError):
    """Raised on any witness or physical/ISA validation failure."""


def fail(msg: str) -> None:
    raise ValidationError(msg)


def require(cond: bool, msg: str) -> None:
    if not cond:
        fail(msg)


@dataclass
class ProblemSpec:
    nodes: list[int]
    opcodes: dict[int, str]
    branch_nodes: list[int]
    edges: list[tuple[int, int, int]]
    livein_nodes: set[int]
    liveout_nodes: set[int]
    livein_edges: list[tuple[int, int]]
    liveout_edges: list[tuple[int, int]]
    constants_by_dst: dict[int, set[str]]
    neighbors: dict[int, set[int]]


def load_problem_from_dir(bm_dir: Path, prefix: str, rows: int = 4, cols: int = 4) -> ProblemSpec:
    def _path(suffix: str) -> Path:
        for m in bm_dir.glob(f"*_{suffix}"):
            if m.name.lower() == f"{prefix.lower()}_{suffix}".lower():
                return m
        fail(f"missing {prefix}_{suffix} in {bm_dir}")
        raise AssertionError("unreachable")

    node_lines = [l.strip().split() for l in _path("nodes").read_text().splitlines() if l.strip()]
    nodes = [int(p[0]) for p in node_lines]
    opcodes = {int(p[0]): (p[1].lower() if len(p) > 1 else "") for p in node_lines}
    branch_nodes = [n for n, op in opcodes.items() if any(op == b or op.startswith(b) for b in BRANCH_OPCODES)]
    require(len(nodes) == len(set(nodes)), "duplicate node ID in problem nodes file")

    edges = []
    for l in _path("edges").read_text().splitlines():
        if not l.strip():
            continue
        parts = [int(x) for x in l.strip().split()]
        require(len(parts) == 4 and parts[2] in (0, 1) and parts[3] == 1, f"invalid edge record {parts}")
        edges.append((parts[0], parts[1], parts[2]))
    require(len({(u, v) for u, v, _ in edges}) == len(edges), "duplicate ordered edge pair in DFG")

    li_nodes = {int(l.strip().split()[0]) for l in _path("liveinnodes").read_text().splitlines() if l.strip()}
    lo_nodes = {int(l.strip().split()[0]) for l in _path("liveoutnodes").read_text().splitlines() if l.strip()}
    li_edges = [(int(l.split()[0]), int(l.split()[1])) for l in _path("livein_edges").read_text().splitlines() if l.strip()]
    lo_edges = [(int(l.split()[0]), int(l.split()[1])) for l in _path("liveout_edges").read_text().splitlines() if l.strip()]
    constants_by_dst: dict[int, set[str]] = {}
    for l in _path("constants").read_text().splitlines():
        if not l.strip():
            continue
        p = l.strip().split()
        dst = int(p[1])
        val = p[2] if len(p) > 2 else "CONST"
        constants_by_dst.setdefault(dst, set()).add(val)

    neighbors = {
        r * cols + c: {((r + dr) % rows) * cols + ((c + dc) % cols) for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))}
        for r in range(rows)
        for c in range(cols)
    }
    return ProblemSpec(
        nodes=nodes, opcodes=opcodes, branch_nodes=branch_nodes, edges=edges,
        livein_nodes=li_nodes, liveout_nodes=lo_nodes, livein_edges=li_edges,
        liveout_edges=lo_edges, constants_by_dst=constants_by_dst, neighbors=neighbors,
    )


def expected_neighbor_pe(pe: int, direction: str, rows: int = 4, cols: int = 4) -> int:
    r, c = divmod(pe, cols)
    if direction == "RCL":
        return r * cols + ((c - 1) % cols)
    if direction == "RCR":
        return r * cols + ((c + 1) % cols)
    if direction == "RCT":
        return ((r - 1) % rows) * cols + c
    if direction == "RCB":
        return ((r + 1) % rows) * cols + c
    fail(f"invalid neighbor direction {direction}")
    raise AssertionError("unreachable")


def parse_physical_reg_token(
    tok: Any, slot_idx: int, register_count: int, node_id: int, opcode: str, node_constants: set[str] | None
) -> tuple[str, Any]:
    """Fail-closed whitelist parser for Original [outreg, opA, opB, muxflag]."""
    is_mux = opcode in TERNARY_MUX_OPCODES
    if slot_idx == 3 and not is_mux:
        require(type(tok) is int and tok == -1,
                f"node {node_id} ({opcode}): slot 3 (muxflag) must be -1 for non-mux opcode, got {tok!r}")
        return ("NONE", None)

    valid_read_slots = (1, 2, 3) if is_mux else (1, 2)
    if type(tok) is int:
        require(-1 <= tok < register_count, f"node {node_id} slot {slot_idx}: integer register {tok} outside [-1, {register_count})")
        if slot_idx != 0 and tok != -1:
            fail(f"node {node_id} slot {slot_idx}: unexpected raw integer {tok} in operand slot")
        return ("NONE" if tok == -1 else "REG", None if tok == -1 else tok)

    if type(tok) is str:
        if tok == "ROUT":
            return ("ROUT", "ROUT")
        if tok in NEIGHBOR_DIRS:
            require(slot_idx in valid_read_slots, f"node {node_id} ({opcode}): neighbor direction {tok!r} forbidden in slot {slot_idx}")
            return ("NEIGHBOR", tok)
        if tok in CONST_WORDS:
            require(slot_idx in valid_read_slots, f"node {node_id} ({opcode}): constant token {tok!r} forbidden in slot {slot_idx}")
            return ("CONST", tok)
        m = REG_NAME_RE.fullmatch(tok)
        if m is not None:
            require(slot_idx == 0 or slot_idx in valid_read_slots, f"node {node_id} ({opcode}): register {tok!r} forbidden in slot {slot_idx}")
            idx = int(m.group(1))
            require(0 <= idx < register_count, f"node {node_id}: named register {tok!r} outside [0, {register_count})")
            return ("REG", idx)
        if INT_LIT_RE.fullmatch(tok):
            require(slot_idx in valid_read_slots, f"node {node_id} ({opcode}): integer literal constant {tok!r} forbidden in slot {slot_idx}")
            require(node_constants is not None and tok in node_constants,
                    f"node {node_id}: constant literal {tok!r} not declared in constants for node {node_id} ({node_constants})")
            return ("CONST", tok)
        fail(f"node {node_id} slot {slot_idx}: rejected disallowed register token {tok!r}")

    fail(f"node {node_id} slot {slot_idx}: invalid register token type {type(tok).__name__}")
    raise AssertionError("unreachable")


def is_k_colorable(adj: dict[int, set[int]], k: int) -> bool:
    """Exact standalone backtracking K-coloring solver (zero src/ imports)."""
    nodes = sorted(adj, key=lambda u: len(adj[u]), reverse=True)
    if k <= 0:
        return len(nodes) == 0
    for u in nodes:
        if u in adj[u]:
            return False  # self-conflict (> II lifetime under M_abstract)

    colors: dict[int, int] = {}

    def _solve(idx: int) -> bool:
        if idx == len(nodes):
            return True
        u = nodes[idx]
        used = {colors[v] for v in adj[u] if v in colors}
        # Symmetry break on smallest unused color index where safe
        for c in range(k):
            if c not in used:
                colors[u] = c
                if _solve(idx + 1):
                    return True
                del colors[u]
        return False

    return _solve(0)


def validate_abstract_placement(problem: ProblemSpec, witness: dict, max_ii: int = 50) -> tuple[int, dict[int, tuple[int, int]]]:
    require(isinstance(witness, dict), "witness must be a JSON object")
    ii = witness.get("ii")
    require(type(ii) is int and 1 <= ii <= max_ii, f"II {ii!r} out of range [1, {max_ii}]")
    slots = witness.get("placements")
    require(isinstance(slots, list), "witness placements must be a list")

    placements: dict[int, tuple[int, int]] = {}
    occupied: dict[tuple[int, int], int] = {}
    for s in slots:
        require(isinstance(s, dict) and all(k in s for k in ("node", "pe", "cycle", "time")), "slot missing required fields")
        n, pe, cyc, t = s["node"], s["pe"], s["cycle"], s["time"]
        require(all(type(x) is int for x in (n, pe, cyc, t)), "slot coordinates must be integers")
        require(n not in placements, f"duplicate witness node: {n}")
        require(pe in problem.neighbors, f"PE {pe} out of bounds")
        require(t >= 0 and cyc == t % ii, f"node {n}: invalid cycle {cyc} for time {t} (II={ii})")
        slot = (pe, cyc)
        require(slot not in occupied, f"PE/cycle collision at {slot}: nodes {occupied.get(slot)} and {n}")
        occupied[slot] = n
        placements[n] = (pe, t)

    require(set(placements) == set(problem.nodes),
            f"node coverage mismatch: missing={sorted(set(problem.nodes)-set(placements))}, extra={sorted(set(placements)-set(problem.nodes))}")

    for u, v, d in problem.edges:
        pu, tu = placements[u]
        pv, tv = placements[v]
        delay = tv + d * ii - tu
        require(1 <= delay <= ii, f"edge {u}->{v} (d={d}) delay {delay} not in [1, {ii}]")
        require(pu == pv or pv in problem.neighbors[pu], f"edge {u}({pu})->{v}({pv}) not adjacent on 4x4 torus")
        if pu != pv and delay > 1:
            protected = {(tu + step) % ii for step in range(1, delay)}
            for other, (po, to) in placements.items():
                if other not in (u, v) and po == pu and (to % ii) in protected:
                    fail(f"cross-PE source overwrite on edge {u}->{v} at PE {pu}, cycle {to % ii} by node {other}")

    return ii, placements


def validate_strict_witness(
    problem: ProblemSpec,
    witness: dict,
    register_count: int | None,
    mode: str,
    max_ii: int = 50,
    stdout_log_text: str | None = None,
    enforce_branch_last_on_abstract: bool = False,
) -> dict[str, Any]:
    ii, placements = validate_abstract_placement(problem, witness, max_ii=max_ii)

    for _, dst in problem.livein_edges:
        require(dst in placements, f"live-in edge target {dst} missing")
    for src, _ in problem.liveout_edges:
        require(src in placements, f"live-out edge source {src} missing")
    for dst in problem.constants_by_dst:
        require(dst in placements, f"constant target {dst} missing")

    if mode == "pre-ra":
        if enforce_branch_last_on_abstract:
            for bn in problem.branch_nodes:
                _, bt = placements[bn]
                require(bt % ii == ii - 1, f"branch node {bn} at cycle {bt % ii} != II-1 ({ii - 1})")
        return {"status": STATUS_PRE_RA, "ii": ii, "branch_last_checked": enforce_branch_last_on_abstract}

    require(type(register_count) is int and register_count >= 0, "register_count must be non-negative int")
    require(witness.get("register_count") == register_count,
            f"witness register_count {witness.get('register_count')} != contract {register_count}")

    if mode == "research-stage4-ra":
        if enforce_branch_last_on_abstract:
            for bn in problem.branch_nodes:
                _, bt = placements[bn]
                require(bt % ii == ii - 1, f"branch node {bn} at cycle {bt % ii} != II-1 ({ii - 1})")
        folded_raw = witness.get("folded_mapping")
        horizon = witness.get("horizon")
        require(isinstance(folded_raw, dict) and type(horizon) is int and horizon > 0,
                "missing folded_mapping or positive horizon")
        require(set(int(k) for k in folded_raw) == set(problem.nodes), "folded_mapping node coverage mismatch")
        for n in problem.nodes:
            pe, t = placements[n]
            stage = (horizon - 1 - t) // ii
            require(stage >= 0 and t < horizon,
                    f"node {n} time {t} >= horizon {horizon} yields negative folded stage {stage}")
            require(folded_raw[str(n)] == [pe, (t - horizon) % ii, stage],
                    f"folded_mapping disagrees with placement for node {n}")

        # Standalone exact periodic interference graph + K-coloring under M_abstract (no src/ imports)
        occ_cycles: dict[int, set[int]] = {}
        for _, (pe, t) in placements.items():
            occ_cycles.setdefault(pe, set()).add(t % ii)

        per_pe_intervals: dict[int, dict[int, tuple[int, int]]] = {}
        for u, v, d in problem.edges:
            pu, tu = placements[u]
            pv, tv = placements[v]
            delay = tv + d * ii - tu
            if pu == pv and delay >= 2:
                inter_clobbered = any(((tu + step) % ii) in occ_cycles.get(pu, set()) for step in range(1, delay))
                if inter_clobbered:
                    c_u = tu % ii
                    end_u = c_u + delay
                    pe_map = per_pe_intervals.setdefault(pu, {})
                    if u not in pe_map:
                        pe_map[u] = (c_u, end_u)
                    else:
                        old_s, old_e = pe_map[u]
                        pe_map[u] = (old_s, max(old_e, end_u))

        for pe, ivs in per_pe_intervals.items():
            producers = list(ivs.keys())
            adj: dict[int, set[int]] = {u: set() for u in producers}
            for i_a in range(len(producers)):
                u = producers[i_a]
                sa, ea = ivs[u]
                if ea - sa > ii:
                    fail(f"producer {u} interval length {ea - sa} > II={ii} on PE {pe}")
                for i_b in range(i_a + 1, len(producers)):
                    v = producers[i_b]
                    sb, eb = ivs[v]
                    # Check half-open circular arc intersection [sa, ea) vs [sb + k*II, eb + k*II)
                    overlaps = any(sa < (eb + sh) and (sb + sh) < ea for sh in (-ii, 0, ii))
                    if overlaps:
                        adj[u].add(v)
                        adj[v].add(u)
            require(is_k_colorable(adj, register_count),
                    f"independent exact periodic interference solver rejected M_abstract on PE {pe} with R={register_count}")

        return {
            "status": STATUS_M_ABSTRACT_RA,
            "ii": ii,
            "pes_requiring_ir": len(per_pe_intervals),
            "branch_last_checked": enforce_branch_last_on_abstract,
        }

    if mode == "original":
        require(register_count >= 1, "Original full-RA requires positive register_count")
        # Require non-empty textual stdout assembly for Original verification
        require(stdout_log_text is not None and len(stdout_log_text.strip()) > 0,
                "Original physical validation requires stdout assembly log")

        for bn in problem.branch_nodes:
            _, bt = placements[bn]
            require(bt % ii == ii - 1, f"Original branch-last violated: node {bn} at cycle {bt % ii} != {ii - 1}")

        require(witness.get("register_allocation_returned") is True, "register_allocation_returned not True")
        require(witness.get("assembly_returned") is True, "assembly_returned not True")
        instructions = witness.get("instructions")
        require(isinstance(instructions, list), "Original witness missing instructions list")

        expected_coords = {n: (placements[n][0], placements[n][1] % ii) for n in problem.nodes}
        inst_by_node: dict[int, dict[str, Any]] = {}
        for inst in instructions:
            require(isinstance(inst, dict), "instruction entry must be dict")
            n, pe, cyc = inst.get("node"), inst.get("pe"), inst.get("cycle")
            require(all(type(x) is int for x in (n, pe, cyc)), "instruction coords must be ints")
            require(n not in inst_by_node, f"duplicate instruction node {n}")
            require(n in expected_coords and expected_coords[n] == (pe, cyc),
                    f"instruction node {n} coord {(pe, cyc)} != placement {expected_coords.get(n)}")
            regs = inst.get("registers")
            require(isinstance(regs, list) and len(regs) == 4, f"node {n} registers must have length 4")
            n_consts = problem.constants_by_dst.get(n)
            parsed = [parse_physical_reg_token(tok, s_idx, register_count, n, problem.opcodes.get(n, ""), n_consts) for s_idx, tok in enumerate(regs)]
            inst_by_node[n] = {"pe": pe, "cycle": cyc, "raw_regs": regs, "parsed": parsed}

        require(set(inst_by_node) == set(problem.nodes), "instruction coverage mismatch")

        # Full edge binding: both cross-PE AND same-PE dependencies must be strictly bound
        occ_cycles: dict[int, set[int]] = {}
        for _, (pe, t) in placements.items():
            occ_cycles.setdefault(pe, set()).add(t % ii)

        outgoing: dict[int, list[tuple[int, int]]] = {n: [] for n in problem.nodes}
        incoming: dict[int, list[tuple[int, int]]] = {n: [] for n in problem.nodes}
        for u, v, d in problem.edges:
            outgoing[u].append((v, d))
            incoming[v].append((u, d))

        reg_live_cycles: dict[tuple[int, int], list[tuple[int, set[int]]]] = {}
        for u in problem.nodes:
            pu, tu = placements[u]
            out_kind, out_val = inst_by_node[u]["parsed"][0]
            for v, d in outgoing[u]:
                pv, tv = placements[v]
                delay = tv + d * ii - tu
                v_read_tokens = inst_by_node[v]["parsed"][1:4]
                if pu != pv:
                    # Cross-PE dependency MUST have consumer v read exact neighbor direction pointing back to pu
                    valid_dir_match = any(
                        kind == "NEIGHBOR" and expected_neighbor_pe(pv, val) == pu
                        for kind, val in v_read_tokens
                    )
                    require(valid_dir_match,
                            f"cross-PE edge {u}(PE {pu})->{v}(PE {pv}) missing valid neighbor read pointing to PE {pu}: got {inst_by_node[v]['raw_regs'][1:4]}")
                    # Also validate every neighbor token present on v corresponds to an actual incoming cross-PE source PE
                    incoming_src_pes = {placements[iu][0] for iu, _ in incoming[v] if placements[iu][0] != pv}
                    for kind, val in v_read_tokens:
                        if kind == "NEIGHBOR":
                            src_pe = expected_neighbor_pe(pv, val)
                            require(src_pe in incoming_src_pes,
                                    f"node {v} (PE {pv}) reads {val} -> PE {src_pe}, which has no incoming cross-PE edge")
                else:
                    # Same-PE dependency MUST bind producer outreg to consumer operand slots
                    inter_clobbered = delay >= 2 and any(
                        ((tu + s) % ii) in occ_cycles.get(pu, set()) for s in range(1, delay)
                    )
                    if inter_clobbered:
                        require(out_kind == "REG" and any(k == "REG" and val == out_val for k, val in v_read_tokens),
                                f"same-PE edge {u}->{v} is overwritten on PE {pu}: requires physical R{out_val} in consumer {v} ({inst_by_node[v]['raw_regs'][1:4]}), ROUT alone insufficient")
                    elif out_kind == "REG":
                        ok_bind = any(
                            (k == "REG" and val == out_val) or k == "ROUT"
                            for k, val in v_read_tokens
                        )
                        require(ok_bind,
                                f"same-PE edge {u}->{v}: producer writes R{out_val}, consumer {v} reads {inst_by_node[v]['raw_regs'][1:4]}")
                    else:
                        # Unclobbered ROUT / -1 producer: consumer MUST read ROUT
                        require(any(k == "ROUT" for k, _ in v_read_tokens),
                                f"same-PE edge {u}->{v}: producer writes {inst_by_node[u]['raw_regs'][0]!r} (not register), consumer {v} missing ROUT read ({inst_by_node[v]['raw_regs'][1:4]})")

            if out_kind == "REG" and out_val is not None:
                active: set[int] = set()
                for v, d in outgoing[u]:
                    _, tv = placements[v]
                    delay = tv + d * ii - tu
                    for step in range(0, delay):
                        active.add((tu + step) % ii)
                reg_live_cycles.setdefault((pu, out_val), []).append((u, active))

        for (pe, reg_idx), usages in reg_live_cycles.items():
            for i_a in range(len(usages)):
                na, ca = usages[i_a]
                for i_b in range(i_a + 1, len(usages)):
                    nb, cb = usages[i_b]
                    overlap = ca & cb
                    require(not overlap,
                            f"physical register conflict on PE {pe} R{reg_idx}: producers {na} and {nb} overlap at cycles {sorted(overlap)}")

        # Strict Init / Kernel / Fini assembly verification bound per (pe, cyc)
        t_sections: dict[int, list[str]] = {}
        cur_t = None
        kernel_range: tuple[int, int] | None = None
        fini_range: tuple[int, int] | None = None
        for ln in stdout_log_text.splitlines():
            s = ln.strip()
            if s.startswith("_ _ _"):
                cur_t = None
                continue
            m_k = re.match(r"^Kernel:\s*(\d+)\s*-\s*(\d+)\s*$", s)
            if m_k:
                kernel_range = (int(m_k.group(1)), int(m_k.group(2)))
            m_f = re.match(r"^Fini:\s*(\d+)\s*-\s*(\d+)\s*$", s)
            if m_f:
                fini_range = (int(m_f.group(1)), int(m_f.group(2)))
            m_t = ASM_TIME_RE.match(s)
            if m_t:
                t_val = int(m_t.group(1))
                if t_val not in t_sections:
                    cur_t = t_val
                    t_sections[cur_t] = []
                else:
                    cur_t = None
            elif cur_t is not None and len(t_sections[cur_t]) < 16:
                t_sections[cur_t].append(s)

        require(kernel_range is not None, "assembly stdout missing 'Kernel: start - end'")
        k_start, k_end = kernel_range
        require(k_end - k_start + 1 == ii, f"Kernel length {k_end - k_start + 1} != II={ii}")
        for kt in range(k_start, k_end + 1):
            require(kt in t_sections and len(t_sections[kt]) == 16,
                    f"assembly missing full 16-PE block at kernel cycle T={kt}")

        # Bind EVERY (pe, cycle) in Kernel to node opcode & NOP on unoccupied slots
        slot_to_node = {(pe, t % ii): n for n, (pe, t) in placements.items()}
        for cyc in range(ii):
            kt = k_start + cyc
            for pe in range(16):
                asm_ln = t_sections[kt][pe].strip()
                asm_parts = [tok.rstrip(",") for tok in asm_ln.split()]
                require(len(asm_parts) >= 1, f"empty assembly line at T={kt} PE={pe}")
                mnemonic = asm_parts[0].upper()
                require(mnemonic in ALL_VALID_ASM_OPCODES, f"disallowed assembly mnemonic {mnemonic!r} at T={kt} PE={pe}")
                node_id = slot_to_node.get((pe, cyc))
                if node_id is None:
                    require(mnemonic == "NOP", f"unoccupied slot (PE={pe}, cyc={cyc}) must be NOP, got {asm_ln!r}")
                else:
                    dfg_op = problem.opcodes.get(node_id, "")
                    allowed = DFG_TO_ASM_OPCODES.get(dfg_op)
                    require(allowed is None or mnemonic in allowed,
                            f"assembly opcode mismatch for node {node_id} ({dfg_op}) at T={kt} PE={pe}: got {mnemonic}")
                    asm_ops = asm_parts[1:]
                    raw_regs = inst_by_node[node_id]["raw_regs"]
                    valid_src_ops = NEIGHBOR_DIRS | {"ROUT", "ZERO"}
                    if node_id in problem.branch_nodes:
                        require(mnemonic in {"BEQ", "BNE", "BLT", "BGE", "BLE", "BGT"},
                                f"branch node {node_id} at T={kt} PE={pe} must emit branch mnemonic, got {mnemonic}")
                        require(len(asm_ops) == 3,
                                f"branch assembly for node {node_id} must have 3 operands (<opA>, <opB>, <target>), got {asm_ln!r}")
                        for a_op in asm_ops[:2]:
                            m_r = REG_NAME_RE.fullmatch(a_op)
                            require(a_op in valid_src_ops or INT_LIT_RE.fullmatch(a_op) is not None or (m_r is not None and 0 <= int(m_r.group(1)) < register_count),
                                    f"invalid branch operand {a_op!r} in {asm_ln!r}")
                        require(INT_LIT_RE.fullmatch(asm_ops[2]) is not None and int(asm_ops[2]) == k_start,
                                f"branch target {asm_ops[2]!r} must equal kernel start {k_start} in {asm_ln!r}")
                        for k_tok, v_tok in inst_by_node[node_id]["parsed"][1:3]:
                            if k_tok == "NEIGHBOR":
                                require(v_tok in asm_ops[:2], f"branch asm missing witness neighbor {v_tok} in {asm_ln!r}")
                            elif k_tok == "REG":
                                require(f"R{v_tok}" in asm_ops[:2], f"branch asm missing witness R{v_tok} in {asm_ln!r}")
                    else:
                        require(len(asm_ops) >= 2,
                                f"assembly for node {node_id} missing operands: {asm_ln!r}")
                        exp_dst = "ROUT" if raw_regs[0] in (-1, "ROUT") else f"R{raw_regs[0]}"
                        require(asm_ops[0] == exp_dst,
                                f"assembly destination {asm_ops[0]!r} mismatches witness outreg {exp_dst!r} in {asm_ln!r}")
                        for a_op in asm_ops[1:]:
                            m_r = REG_NAME_RE.fullmatch(a_op)
                            require(a_op in valid_src_ops or INT_LIT_RE.fullmatch(a_op) is not None or (m_r is not None and 0 <= int(m_r.group(1)) < register_count),
                                    f"invalid operand token {a_op!r} in {asm_ln!r}")
                        check_slots = [inst_by_node[node_id]["parsed"][1]] if mnemonic in {"SWI", "LWI"} else inst_by_node[node_id]["parsed"][1:4]
                        for k_tok, v_tok in check_slots:
                            if k_tok == "NEIGHBOR":
                                require(v_tok in asm_ops[1:], f"asm missing witness neighbor {v_tok} in {asm_ln!r}")
                        # Any same-PE incoming edge whose producer writes R<idx> must also bind R<idx> in emitted ASM operands
                        for u_in, _ in incoming[node_id]:
                            if placements[u_in][0] == pe:
                                u_ok, u_oval = inst_by_node[u_in]["parsed"][0]
                                if u_ok == "REG" and u_oval is not None:
                                    require(f"R{u_oval}" in asm_ops[1:],
                                            f"asm for node {node_id} missing required same-PE register operand R{u_oval} (from {u_in}): {asm_ln!r}")

        # Verify Init live-in loads (LWD R<idx>) and mandatory Fini live-out stores (SWD)
        init_lines = [line.strip() for t_val, lines in t_sections.items() if t_val < k_start for line in lines]
        for ln in init_lines:
            parts = [tok.rstrip(",") for tok in ln.split()]
            require(parts and parts[0].upper() in ALL_VALID_ASM_OPCODES, f"invalid Init assembly instruction {ln!r}")
            if parts[0].upper() == "LWD":
                require(len(parts) >= 2 and REG_NAME_RE.fullmatch(parts[1]) is not None,
                        f"malformed LWD target in Init assembly: {ln!r}")
        if problem.livein_edges:
            lwd_count = sum(1 for ln in init_lines if ln.upper().startswith(("LWD ", "LWI ")))
            require(lwd_count >= 1, "Init assembly missing valid LWD/LWI loads for live-in edges")

        if problem.liveout_edges:
            require(fini_range is not None, "assembly missing Fini header despite declared live-out edges")
            fini_lines = [line.strip() for t_val in range(fini_range[0], fini_range[1] + 1) for line in t_sections.get(t_val, [])]
            for ln in fini_lines:
                parts = [tok.rstrip(",") for tok in ln.split()]
                require(parts and parts[0].upper() in ALL_VALID_ASM_OPCODES, f"invalid Fini assembly instruction {ln!r}")
                if parts[0].upper() in {"SWD", "SWI"}:
                    require(len(parts) >= 2 and (parts[1] == "ROUT" or (REG_NAME_RE.fullmatch(parts[1]) is not None and 0 <= int(REG_NAME_RE.fullmatch(parts[1]).group(1)) < register_count)),
                            f"malformed Fini store operand in {ln!r}")
            swd_count = sum(1 for ln in fini_lines if ln.upper().startswith(("SWD ", "SWI ")))
            require(swd_count >= 1, "Fini assembly missing valid SWD/SWI stores for live-out edges")

        return {
            "status": STATUS_ORIGINAL_PHYSICAL_RA,
            "ii": ii,
            "kernel_cycles_verified": ii,
            "physical_producer_intervals_checked": sum(len(v) for v in reg_live_cycles.values()),
            "assembly_checked": True,
        }

    fail(f"unsupported validation mode: {mode}")
    raise AssertionError("unreachable")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bm-dir", type=Path, required=True)
    p.add_argument("--prefix", required=True)
    p.add_argument("--registers", type=int, default=None)
    p.add_argument("--mode", choices=("pre-ra", "research-stage4-ra", "original"), required=True)
    p.add_argument("--witness", type=Path, required=True)
    p.add_argument("--stdout-log", type=Path, default=None)
    p.add_argument("--enforce-branch-last", action="store_true")
    args = p.parse_args()

    problem = load_problem_from_dir(args.bm_dir, args.prefix)
    witness = json.loads(args.witness.read_text())
    asm = args.stdout_log.read_text(errors="replace") if args.stdout_log else None
    res = validate_strict_witness(
        problem, witness, args.registers, args.mode, stdout_log_text=asm,
        enforce_branch_last_on_abstract=args.enforce_branch_last,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()

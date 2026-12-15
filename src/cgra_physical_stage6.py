"""Stage 6 physical ISA, branch-at-(II-1), and physical register-file contracts.

Implements L01, L02, and L03 under an explicit ``PHYSICAL_PARTIAL`` scope:
validates lowered assembly bindings, initialization immediates, branch timing
and condition polarity, single-destination register writes, and read-before-write
periodic register live ranges without claiming full hardware RTL or
prologue/epilogue cycle-exact equivalence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

from pysat.solvers import Solver

from src.cgra_fixed_ii_verified import build_fixed_ii_problem, decode_mapping
from src.cgra_verified import inverse_fold
from src.fixed_ii_reference import validate_mapping

PHYSICAL_PARTIAL = "PHYSICAL_PARTIAL"
PHYSICAL_SCOPE_LIMITATIONS = (
    "Validates kernel ISA/operand/constant bindings, init LWD/immediate loads, "
    "branch-at-(II-1) timing/polarity, single-destination RF rules, and "
    "periodic modulo live ranges; does not certify full RTL or prologue/epilogue phi muxing."
)

NEIGHBOR_DIRS = frozenset({"RCL", "RCR", "RCT", "RCB"})
BRANCH_DFG_OPCODES = frozenset({"beq", "bne", "blt", "bge", "ble", "bgt"})
INVERTED_BRANCH_OPCODES = {
    "beq": "BNE",
    "bne": "BEQ",
    "blt": "BGE",
    "bge": "BLT",
    "ble": "BGT",
    "bgt": "BLE",
}
DIRECT_BRANCH_OPCODES = {k: k.upper() for k in INVERTED_BRANCH_OPCODES}
TERNARY_MUX_OPCODES = frozenset({"bsfa", "bzfa"})
PHI_ASM_OPCODES = frozenset({"ADD", "SADD", "MV"})
INIT_IMM_OPCODES = frozenset({"SADD", "ADD", "MV"})
REG_TOKEN_RE = re.compile(r"^R(-?\d+)$")
INT_LITERAL_RE = re.compile(r"^-?\d+$")
SECTION_HEADER_RE = re.compile(r"^(Init|Prolog|Kernel|Epilog|Fini):\s*(\d+)\s*-\s*(\d+)\s*$")
TIME_HEADER_RE = re.compile(r"^T\s*=\s*(\d+)\s*$")

DEFAULT_DFG_TO_ASM_OPCODES: dict[str, frozenset[str]] = {
    "add": frozenset({"ADD", "SADD"}),
    "sub": frozenset({"SUB", "SSUB"}),
    "mul": frozenset({"MUL", "SMUL"}),
    "div": frozenset({"DIV", "SDIV"}),
    "and": frozenset({"LAND", "AND"}),
    "or": frozenset({"LOR", "OR"}),
    "xor": frozenset({"LXOR", "XOR"}),
    "shl": frozenset({"SLT", "SHL"}),
    "ashr": frozenset({"SRT", "ASHR"}),
    "lshr": frozenset({"SRT", "LSHR"}),
    "beq": frozenset({"BNE", "BEQ"}),
    "bne": frozenset({"BEQ", "BNE"}),
    "blt": frozenset({"BGE", "BLT"}),
    "bge": frozenset({"BLT", "BGE"}),
    "ble": frozenset({"BGT", "BLE"}),
    "bgt": frozenset({"BLE", "BGT"}),
    "bsfa": frozenset({"BSFA"}),
    "bzfa": frozenset({"BZFA"}),
    "load": frozenset({"LWI", "LWD"}),
    "store": frozenset({"SWI", "SWD"}),
    "phi": PHI_ASM_OPCODES,
}

DEFAULT_OPCODE_ARITY: dict[str, tuple[int, ...]] = {
    "NOP": (0,),
    "EXIT": (0,),
    "LWD": (1,),
    "SWD": (1,),
    "LWI": (2,),
    "SWI": (2,),
    "MV": (2,),
    "ADD": (3,),
    "SADD": (3,),
    "SUB": (3,),
    "SSUB": (3,),
    "MUL": (3,),
    "SMUL": (3,),
    "DIV": (3,),
    "SDIV": (3,),
    "LAND": (3,),
    "AND": (3,),
    "LOR": (3,),
    "OR": (3,),
    "LXOR": (3,),
    "XOR": (3,),
    "SLT": (3,),
    "SHL": (3,),
    "SRT": (3,),
    "ASHR": (3,),
    "LSHR": (3,),
    "BSFA": (4,),
    "BZFA": (4,),
    "BEQ": (3,),
    "BNE": (3,),
    "BLT": (3,),
    "BGE": (3,),
    "BLE": (3,),
    "BGT": (3,),
}


class PhysicalValidationError(ValueError):
    """Raised when physical ISA, branch, or register-file validation fails."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise PhysicalValidationError(message)


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def torus_connections(rows: int = 4, cols: int = 4) -> dict[int, set[int]]:
    """Build standard 4-neighbor torus connectivity for a ``rows x cols`` CGRA."""
    return {
        r * cols + c: {
            ((r + dr) % rows) * cols + ((c + dc) % cols)
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
            if ((r + dr) % rows) * cols + ((c + dc) % cols) != r * cols + c
        }
        for r in range(rows)
        for c in range(cols)
    }


def neighbor_pe(pe: int, direction: str, rows: int = 4, cols: int = 4) -> int:
    """Resolve ``RCL/RCR/RCT/RCB`` from consumer ``pe`` to source PE on a torus."""
    r, c = divmod(pe, cols)
    deltas = {"RCL": (0, -1), "RCR": (0, 1), "RCT": (-1, 0), "RCB": (1, 0)}
    _require(direction in deltas, f"invalid neighbor direction {direction!r}")
    dr, dc = deltas[direction]
    return ((r + dr) % rows) * cols + ((c + dc) % cols)


@dataclass(frozen=True)
class PhysicalDFGSpec:
    """Native DFG problem specification for Stage 6 physical validation."""

    nodes: tuple[int, ...]
    opcodes: dict[int, str]
    operands: dict[int, tuple[int, ...]]
    edges: tuple[tuple[int, int, int], ...]
    constants: dict[int, int] = field(default_factory=dict)
    livein_edges: tuple[tuple[int, int], ...] = ()
    liveout_edges: tuple[tuple[int, int], ...] = ()
    init_immediates: dict[Any, int] = field(default_factory=dict)
    rows: int = 4
    cols: int = 4
    connections: dict[int, set[int]] | None = None
    branch_nodes: tuple[int, ...] | None = None

    def resolved_connections(self) -> dict[int, set[int]]:
        if self.connections is not None:
            return self.connections
        return torus_connections(self.rows, self.cols)

    def resolved_branch_nodes(self) -> tuple[int, ...]:
        if self.branch_nodes is not None:
            return self.branch_nodes
        return tuple(
            n for n in self.nodes
            if self.opcodes.get(n, "").lower() in BRANCH_DFG_OPCODES
        )


@dataclass(frozen=True)
class PhysicalISAContract:
    """Explicit ``PHYSICAL_PARTIAL`` CGRA ISA contract (Paper Fig. 9 / Table 5)."""

    register_count: int
    rows: int = 4
    cols: int = 4
    valid_opcodes: frozenset[str] = field(
        default_factory=lambda: frozenset(DEFAULT_OPCODE_ARITY)
    )
    opcode_arity: dict[str, tuple[int, ...]] = field(
        default_factory=lambda: dict(DEFAULT_OPCODE_ARITY)
    )
    dfg_to_asm_opcodes: dict[str, frozenset[str]] = field(
        default_factory=lambda: dict(DEFAULT_DFG_TO_ASM_OPCODES)
    )
    branch_polarity_mode: str = "inverted"
    allow_dual_write: bool = False
    ir_preserves_or: bool = False
    scope: str = PHYSICAL_PARTIAL

    def __post_init__(self) -> None:
        _require(
            _is_strict_int(self.register_count) and self.register_count >= 0,
            f"register_count must be a non-negative integer, got {self.register_count!r}",
        )
        _require(
            self.branch_polarity_mode in ("inverted", "direct"),
            f"unsupported branch_polarity_mode {self.branch_polarity_mode!r}",
        )
        _require(self.scope == PHYSICAL_PARTIAL, f"unexpected scope {self.scope!r}")

    def expected_branch_mnemonic(self, dfg_opcode: str) -> str:
        op = dfg_opcode.lower()
        table = (
            INVERTED_BRANCH_OPCODES
            if self.branch_polarity_mode == "inverted"
            else DIRECT_BRANCH_OPCODES
        )
        _require(op in table, f"unsupported branch DFG opcode {dfg_opcode!r}")
        return table[op]

    def validate_token(
        self,
        token: Any,
        *,
        role: str = "src",
        allow_init_sentinel: bool = False,
        allow_immediate: bool = True,
        allowed_constants: set[int] | None = None,
    ) -> tuple[str, Any]:
        """Validate a physical register, port, or immediate token."""
        if _is_strict_int(token):
            if role == "dst":
                _require(
                    0 <= token < self.register_count,
                    f"destination register {token} out of range [0, {self.register_count})",
                )
                return ("REG", token)
            if token == -1 and (allow_init_sentinel or role == "mux_unused"):
                return ("NONE", None)
            _require(
                allow_immediate and role == "src",
                f"disallowed integer token {token!r} in role {role!r}",
            )
            if allowed_constants is not None:
                _require(
                    token in allowed_constants,
                    f"immediate {token} not in declared constants {sorted(allowed_constants)}",
                )
            return ("IMM", token)

        _require(isinstance(token, str) and len(token) > 0, f"invalid token {token!r}")

        if token == "ROUT":
            _require(role in ("dst", "src"), f"ROUT forbidden in role {role!r}")
            return ("ROUT", "ROUT")

        m = REG_TOKEN_RE.fullmatch(token)
        if m is not None:
            idx = int(m.group(1))
            _require(
                0 <= idx < self.register_count,
                f"register {token!r} out of range [0, {self.register_count})",
            )
            _require(role in ("dst", "src"), f"register {token!r} forbidden in role {role!r}")
            return ("REG", idx)

        _require(role == "src", f"token {token!r} forbidden in role {role!r}")

        if token in NEIGHBOR_DIRS:
            return ("NEIGHBOR", token)
        if token in {"ZERO", "SELF", "CONST"}:
            return ("SPECIAL", token)
        if allow_immediate and INT_LITERAL_RE.fullmatch(token) is not None:
            val = int(token)
            if allowed_constants is not None:
                _require(
                    val in allowed_constants,
                    f"immediate {val} not in declared constants {sorted(allowed_constants)}",
                )
            return ("IMM", val)
        if allow_init_sentinel and token == "-1":
            return ("NONE", None)

        raise PhysicalValidationError(f"rejected disallowed ISA token {token!r}")


# ============================================================================
# L01: Assembly Parsing & Physical ISA Binding
# ============================================================================


def parse_assembly_sections(assembly_text: str, pe_count: int = 16) -> dict[str, Any]:
    """Parse Init/Prolog/Kernel/Epilog/Fini ranges and per-cycle PE instruction blocks."""
    _require(
        isinstance(assembly_text, str) and bool(assembly_text.strip()),
        "assembly_text must be a non-empty string",
    )
    sections: dict[str, tuple[int, int]] = {}
    blocks: dict[int, list[list[str]]] = {}
    cur_t: int | None = None

    for raw_line in assembly_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("_ _ _") or line.startswith("- - -") or line.startswith("|"):
            if line.startswith("_ _ _"):
                cur_t = None
            continue
        m_sec = SECTION_HEADER_RE.fullmatch(line)
        if m_sec is not None:
            sections[m_sec.group(1)] = (int(m_sec.group(2)), int(m_sec.group(3)))
            cur_t = None
            continue
        m_t = TIME_HEADER_RE.fullmatch(line)
        if m_t is not None:
            t_val = int(m_t.group(1))
            if t_val not in blocks:
                cur_t = t_val
                blocks[cur_t] = []
            else:
                # Ignore pretty-printed grid tables that repeat T = ... headers.
                cur_t = None
            continue
        if cur_t is not None and len(blocks[cur_t]) < pe_count:
            tokens = [tok.rstrip(",") for tok in line.split()]
            _require(len(tokens) >= 1, f"empty instruction at cycle T={cur_t}")
            blocks[cur_t].append([tokens[0].upper(), *tokens[1:]])

    _require("Kernel" in sections, "assembly missing 'Kernel: start - end' header")
    k_start, k_end = sections["Kernel"]
    _require(k_end >= k_start, f"invalid Kernel range {k_start} - {k_end}")
    for kt in range(k_start, k_end + 1):
        _require(
            kt in blocks and len(blocks[kt]) == pe_count,
            f"assembly missing complete {pe_count}-PE block at Kernel cycle T={kt}",
        )

    if "Init" in sections:
        i_start, i_end = sections["Init"]
        _require(i_end >= i_start, f"invalid Init range {i_start} - {i_end}")
        init_cycles = list(range(i_start, i_end + 1))
    else:
        p_start = sections["Prolog"][0] if "Prolog" in sections else k_start
        init_cycles = [t for t in sorted(blocks) if t < p_start]

    for it in init_cycles:
        _require(
            it in blocks and len(blocks[it]) == pe_count,
            f"assembly missing complete {pe_count}-PE block at Init cycle T={it}",
        )

    fini_cycles: list[int] = []
    if "Fini" in sections:
        f_start, f_end = sections["Fini"]
        _require(f_end >= f_start, f"invalid Fini range {f_start} - {f_end}")
        fini_cycles = list(range(f_start, f_end + 1))
        for ft in fini_cycles:
            _require(
                ft in blocks and len(blocks[ft]) == pe_count,
                f"assembly missing complete {pe_count}-PE block at Fini cycle T={ft}",
            )

    return {
        "sections": sections,
        "blocks": blocks,
        "init_cycles": init_cycles,
        "kernel_range": (k_start, k_end),
        "fini_cycles": fini_cycles,
    }


def _validate_instruction_syntax(
    tokens: list[str],
    contract: PhysicalISAContract,
    *,
    allow_init_sentinel: bool = False,
) -> tuple[str, list[str]]:
    mnemonic, args = tokens[0].upper(), tokens[1:]
    _require(mnemonic in contract.valid_opcodes, f"disallowed assembly opcode {mnemonic!r}")
    _require(
        len(args) in contract.opcode_arity[mnemonic],
        f"opcode {mnemonic} expects arity {contract.opcode_arity[mnemonic]}, got {len(args)}: {tokens}",
    )
    if mnemonic in ("NOP", "EXIT"):
        return mnemonic, args
    if mnemonic == "LWD":
        contract.validate_token(args[0], role="dst", allow_immediate=False)
        _require(args[0] != "ROUT", f"LWD destination must be RF register, got {args[0]!r}")
        return mnemonic, args
    if mnemonic == "SWD":
        contract.validate_token(args[0], role="src", allow_immediate=False)
        return mnemonic, args
    if mnemonic in BRANCH_DFG_OPCODES or mnemonic in INVERTED_BRANCH_OPCODES.values():
        contract.validate_token(args[0], role="src")
        contract.validate_token(args[1], role="src")
        _require(
            INT_LITERAL_RE.fullmatch(args[2]) is not None,
            f"branch target must be integer cycle literal, got {args[2]!r}",
        )
        return mnemonic, args

    contract.validate_token(args[0], role="dst", allow_immediate=False)
    for idx, src_tok in enumerate(args[1:]):
        contract.validate_token(
            src_tok,
            role="src",
            allow_init_sentinel=allow_init_sentinel and idx == 0,
        )
    return mnemonic, args


def _resolve_expected_init_immediates(
    dfg_spec: PhysicalDFGSpec,
    abs_mapping: dict[int, tuple[int, int]],
) -> dict[tuple[int, str], int]:
    resolved: dict[tuple[int, str], int] = {}
    for key, imm in dfg_spec.init_immediates.items():
        _require(_is_strict_int(imm), f"expected init immediate must be int, got {imm!r}")
        if isinstance(key, tuple) and len(key) == 2:
            pe, dst = key
            resolved[(pe, dst)] = imm
        elif _is_strict_int(key) and key in abs_mapping:
            pe, _ = abs_mapping[key]
            resolved[(pe, "ROUT")] = imm
        else:
            raise PhysicalValidationError(f"invalid init_immediates key {key!r}")
    return resolved


# ============================================================================
# L02: Branch-at-(II-1) Constraint & Phase Rotation Diagnostic
# ============================================================================


def encode_branch_cycle_constraint(
    placements: dict[int, list[int]],
    var_info: dict[int, tuple[int, int, int, int]],
    branch_nodes: list[int] | tuple[int, ...],
    II: int,
    *,
    horizon: int | None = None,
) -> list[list[int]]:
    """Return CNF unit clauses forcing every branch node to modulo cycle ``II - 1``."""
    _require(_is_strict_int(II) and II >= 1, f"II must be integer >= 1, got {II!r}")
    _require(
        _is_strict_int(horizon) and horizon >= 0,
        f"explicit non-negative integer horizon required, got {horizon!r}",
    )
    clauses: list[list[int]] = []
    for bn in branch_nodes:
        _require(bn in placements, f"branch node {bn} missing from placements")
        for var in placements[bn]:
            _, _, cycle, iteration = var_info[var]
            if inverse_fold(cycle, iteration, II, horizon) % II != II - 1:
                clauses.append([-var])
    return clauses


def check_branch_placement(
    mapping: dict[int, tuple[int, ...]],
    branch_nodes: list[int] | tuple[int, ...],
    II: int,
    *,
    opcodes: dict[int, str] | None = None,
    asm_blocks: dict[int, list[list[str]]] | None = None,
    kernel_start: int | None = None,
    contract: PhysicalISAContract | None = None,
) -> dict[str, Any]:
    """Verify branch nodes execute at cycle ``II - 1`` with matching polarity/target."""
    _require(_is_strict_int(II) and II >= 1, f"II must be integer >= 1, got {II!r}")
    branch_cycles: dict[int, int] = {}
    for bn in branch_nodes:
        _require(bn in mapping, f"branch node {bn} missing from mapping")
        coord = mapping[bn]
        pe = coord[0]
        cyc = coord[1] % II if len(coord) == 2 else coord[1]
        _require(
            cyc == II - 1,
            f"branch node {bn} placed at cycle {cyc}, expected II - 1 ({II - 1})",
        )
        branch_cycles[bn] = cyc
        if asm_blocks is not None:
            _require(kernel_start is not None, "kernel_start required when asm_blocks provided")
            mnemonic, *args = asm_blocks[kernel_start + cyc][pe]
            if opcodes is not None and bn in opcodes:
                active_contract = contract or PhysicalISAContract(register_count=4)
                expected_mn = active_contract.expected_branch_mnemonic(opcodes[bn])
                _require(
                    mnemonic == expected_mn,
                    f"branch polarity mismatch for node {bn} ({opcodes[bn]}): expected {expected_mn}, got {mnemonic}",
                )
            _require(
                len(args) == 3 and INT_LITERAL_RE.fullmatch(args[2]) is not None and int(args[2]) == kernel_start,
                f"branch node {bn} target must equal kernel_start {kernel_start}, got {args}",
            )
    return {"valid": True, "ii": II, "branch_cycles": branch_cycles}


def compare_abstract_vs_branch_contract(
    nodes: tuple[int, ...] | list[int],
    edges: tuple[tuple[int, int, int], ...] | list[tuple[int, int, int]],
    connections: dict[int, set[int]],
    II: int,
    branch_nodes: tuple[int, ...] | list[int],
    *,
    abstract_mapping: dict[int, tuple[int, int]] | None = None,
    horizon: int | None = None,
    domain_policy: str = "legacy",
    c3_encoding: str = "support",
    solver_name: str = "g3",
) -> dict[str, Any]:
    """Compare V1 abstract mapping + global phase rotation against explicit branch-(II-1) + C3."""
    nodes = tuple(nodes)
    edges = tuple(edges)
    branch_nodes = tuple(branch_nodes)
    problem = build_fixed_ii_problem(
        nodes, edges, connections, II, domain_policy=domain_policy, c3_encoding=c3_encoding,
    )
    solve_horizon = problem["horizon"]
    if abstract_mapping is None:
        with Solver(name=solver_name, bootstrap_with=problem["clauses"]) as solver:
            if solver.solve():
                abstract_mapping = decode_mapping(
                    solver.get_model(), problem["var_info"], II, solve_horizon,
                )

    abstract_valid = False
    if abstract_mapping is not None:
        abstract_valid, _ = validate_mapping(nodes, edges, connections, II, abstract_mapping)

    rotation_status = "ABSTRACT_UNSAT"
    rotation_sufficient = False
    shift: int | None = None
    rotated_mapping: dict[int, tuple[int, int]] | None = None

    if abstract_mapping is not None:
        if not abstract_valid:
            rotation_status = "ABSTRACT_INVALID"
        elif not branch_nodes:
            rotation_status = "NO_BRANCHES"
            rotation_sufficient = True
            shift = 0
            rotated_mapping = dict(abstract_mapping)
        else:
            cycles = {abstract_mapping[bn][1] % II for bn in branch_nodes}
            if cycles == {II - 1}:
                rotation_status = "DIRECT"
                rotation_sufficient = True
                shift = 0
                rotated_mapping = dict(abstract_mapping)
            elif len(cycles) == 1:
                shift = (II - 1 - next(iter(cycles))) % II
                candidate = {n: (pe, t + shift) for n, (pe, t) in abstract_mapping.items()}
                valid_rot, _ = validate_mapping(nodes, edges, connections, II, candidate)
                within_horizon = horizon is None or all(t < horizon for _, t in candidate.values())
                if valid_rot and within_horizon:
                    rotation_status = "ROTATION_SUFFICIENT"
                    rotation_sufficient = True
                    rotated_mapping = candidate
                else:
                    rotation_status = "ROTATION_EXCEEDS_HORIZON" if valid_rot else "ROTATION_INVALID"
            else:
                rotation_status = "ROTATION_IMPOSSIBLE_MULTI_BRANCH"

    branch_clauses = problem["clauses"] + encode_branch_cycle_constraint(
        problem["L"], problem["var_info"], branch_nodes, II, horizon=solve_horizon,
    )
    branch_mapping: dict[int, tuple[int, int]] | None = None
    with Solver(name=solver_name, bootstrap_with=branch_clauses) as solver:
        branch_sat = solver.solve()
        if branch_sat:
            branch_mapping = decode_mapping(
                solver.get_model(), problem["var_info"], II, solve_horizon,
            )
            valid_b, reasons_b = validate_mapping(nodes, edges, connections, II, branch_mapping)
            if not valid_b:
                raise AssertionError(f"branch-constrained SAT witness invalid: {reasons_b}")
            check_branch_placement(branch_mapping, branch_nodes, II)

    return {
        "ii": II,
        "abstract_sat": abstract_mapping is not None and abstract_valid,
        "abstract_mapping": abstract_mapping,
        "phase_rotation_status": rotation_status,
        "rotation_sufficient": rotation_sufficient,
        "shift": shift,
        "rotated_mapping": rotated_mapping,
        "branch_constrained_sat": branch_sat,
        "branch_constrained_mapping": branch_mapping,
    }


# ============================================================================
# L03: Physical Register File Validation
# ============================================================================


def _parse_witness_registers(
    raw_regs: Any,
    node_id: int,
    opcode: str,
    contract: PhysicalISAContract,
    node_constants: set[int],
) -> tuple[tuple[str, Any], list[tuple[str, Any]]]:
    _require(
        isinstance(raw_regs, (list, tuple)) and len(raw_regs) == 4,
        f"node {node_id} registers must have length 4, got {raw_regs!r}",
    )
    out_tok = raw_regs[0]
    if not contract.allow_dual_write and isinstance(out_tok, (list, tuple, set)):
        raise PhysicalValidationError(
            f"node {node_id}: simultaneous dual output destination {out_tok!r} forbidden under single-destination rule"
        )
    if not contract.allow_dual_write and isinstance(out_tok, str) and "+" in out_tok:
        raise PhysicalValidationError(
            f"node {node_id}: simultaneous dual output destination {out_tok!r} forbidden under single-destination rule"
        )
    if out_tok in (-1, "ROUT"):
        out_parsed = ("ROUT", "ROUT")
    else:
        out_parsed = contract.validate_token(out_tok, role="dst", allow_immediate=False)

    is_mux = opcode.lower() in TERNARY_MUX_OPCODES
    if not is_mux:
        _require(
            _is_strict_int(raw_regs[3]) and raw_regs[3] == -1,
            f"node {node_id} ({opcode}): mux slot 3 must be -1, got {raw_regs[3]!r}",
        )
    read_slots = raw_regs[1:4] if is_mux else raw_regs[1:3]
    parsed_reads: list[tuple[str, Any]] = []
    for tok in read_slots:
        if _is_strict_int(tok) and tok == -1:
            parsed_reads.append(("NONE", None))
        else:
            parsed_reads.append(
                contract.validate_token(
                    tok,
                    role="src",
                    allowed_constants=node_constants if _is_strict_int(tok) or (isinstance(tok, str) and INT_LITERAL_RE.fullmatch(tok)) else None,
                )
            )
    return out_parsed, parsed_reads


def validate_physical_register_file(
    dfg_spec: PhysicalDFGSpec,
    witness: dict[str, Any],
    register_count: int | None = None,
    *,
    contract: PhysicalISAContract | None = None,
    init_loads: set[tuple[int, str]] | None = None,
    fini_stores: set[tuple[int, str]] | None = None,
    kernel_last_cycle: int | None = None,
) -> dict[str, Any]:
    """Validate physical RF capacity, single-destination writes, modulo wrap conflicts, and live-outs."""
    R = witness.get("register_count") if register_count is None else register_count
    _require(_is_strict_int(R) and R >= 0, f"register_count must be integer >= 0, got {R!r}")
    if witness.get("register_count") is not None:
        _require(
            witness["register_count"] == R,
            f"witness register_count {witness['register_count']} != contract {R}",
        )
    active_contract = contract or PhysicalISAContract(register_count=R, rows=dfg_spec.rows, cols=dfg_spec.cols)
    _require(
        active_contract.register_count == R,
        f"contract register_count {active_contract.register_count} != {R}",
    )

    ii = witness.get("ii")
    _require(_is_strict_int(ii) and ii >= 1, f"invalid II {ii!r}")
    placements = witness.get("placements")
    _require(isinstance(placements, list), "witness missing placements list")
    abs_mapping: dict[int, tuple[int, int]] = {}
    for entry in placements:
        n, pe, cyc, t = entry["node"], entry["pe"], entry["cycle"], entry["time"]
        _require(t >= 0 and cyc == t % ii, f"node {n}: cycle {cyc} != time {t} % {ii}")
        _require(n not in abs_mapping, f"duplicate placement for node {n}")
        abs_mapping[n] = (pe, t)

    connections = dfg_spec.resolved_connections()
    valid, reasons = validate_mapping(dfg_spec.nodes, dfg_spec.edges, connections, ii, abs_mapping)
    _require(valid, f"abstract placement contract failed: {reasons}")

    instructions = witness.get("instructions")
    _require(isinstance(instructions, list), "witness missing instructions list")
    inst_by_node: dict[int, dict[str, Any]] = {}
    slot_occupied: dict[tuple[int, int], int] = {}
    for inst in instructions:
        n, pe, cyc = inst["node"], inst["pe"], inst["cycle"]
        _require(n not in inst_by_node, f"duplicate instruction for node {n}")
        _require(n in abs_mapping, f"instruction node {n} not in placements")
        exp_pe, exp_t = abs_mapping[n]
        _require((pe, cyc) == (exp_pe, exp_t % ii), f"instruction node {n} coord {(pe, cyc)} != {(exp_pe, exp_t % ii)}")
        _require((pe, cyc) not in slot_occupied, f"PE {pe} cycle {cyc} multiple writers: {slot_occupied.get((pe, cyc))} and {n}")
        slot_occupied[(pe, cyc)] = n

        node_const_ids = dfg_spec.operands.get(n, ())
        node_consts = {dfg_spec.constants[cid] for cid in node_const_ids if cid in dfg_spec.constants}
        out_parsed, reads_parsed = _parse_witness_registers(
            inst["registers"], n, dfg_spec.opcodes.get(n, ""), active_contract, node_consts,
        )
        inst_by_node[n] = {"pe": pe, "cycle": cyc, "out": out_parsed, "reads": reads_parsed, "raw": inst["registers"]}

    _require(set(inst_by_node) == set(dfg_spec.nodes), "instruction coverage mismatch")

    pe_writers: dict[int, dict[int, tuple[str, Any]]] = {}
    for n, info in inst_by_node.items():
        if dfg_spec.opcodes.get(n, "").lower() not in BRANCH_DFG_OPCODES | {"store"}:
            pe_writers.setdefault(info["pe"], {})[info["cycle"]] = info["out"]

    outgoing: dict[int, list[tuple[int, int]]] = {n: [] for n in dfg_spec.nodes}
    for u, v, d in dfg_spec.edges:
        outgoing[u].append((v, d))

    # Reserve Init LWD live-in registers across all kernel cycles {0..II-1} (read-only invariant).
    reg_live_cycles: dict[tuple[int, int], list[tuple[str, set[int]]]] = {}
    if init_loads is not None:
        for pe, tok in init_loads:
            kind, r_idx = active_contract.validate_token(tok, role="dst", allow_immediate=False)
            _require(kind == "REG", f"init load token {tok!r} must be physical RF register")
            reg_live_cycles.setdefault((pe, r_idx), []).append((f"livein:{pe}:{tok}", set(range(ii))))

    for li_src, li_dst in dfg_spec.livein_edges:
        _require(li_dst in inst_by_node, f"live-in target {li_dst} missing")
        pe_dst = inst_by_node[li_dst]["pe"]
        dst_ops = dfg_spec.operands.get(li_dst, ())
        _require(li_src in dst_ops, f"live-in {li_src} missing from operands of node {li_dst}")
        slot_idx = dst_ops.index(li_src)
        k_tok, v_tok = inst_by_node[li_dst]["reads"][slot_idx]
        _require(k_tok == "REG", f"live-in {li_src}->{li_dst} must bind to RF register, got {k_tok}:{v_tok}")
        if init_loads is not None:
            _require(
                (pe_dst, f"R{v_tok}") in init_loads,
                f"missing Init LWD R{v_tok} on PE {pe_dst} for live-in edge {li_src}->{li_dst}",
            )

    # Single-destination producer-consumer checks & periodic RF live ranges.
    for u in dfg_spec.nodes:
        pu, tu = abs_mapping[u]
        out_kind, out_val = inst_by_node[u]["out"]
        max_delay = 0
        for v, d in outgoing[u]:
            pv, tv = abs_mapping[v]
            delay = tv + d * ii - tu
            max_delay = max(max_delay, delay)
            v_reads = inst_by_node[v]["reads"]
            v_ops = dfg_spec.operands.get(v, ())
            slot_reads = (
                [v_reads[idx] for idx, op_id in enumerate(v_ops) if op_id == u]
                if u in v_ops
                else v_reads
            )
            if pu != pv:
                if not active_contract.allow_dual_write:
                    _require(
                        out_kind == "ROUT",
                        f"single-destination violation on edge {u}->{v}: cross-PE producer {u} writes R{out_val} instead of ROUT",
                    )
                _require(
                    any(
                        k == "NEIGHBOR" and neighbor_pe(pv, val, dfg_spec.rows, dfg_spec.cols) == pu
                        for k, val in slot_reads
                    ),
                    f"cross-PE edge {u}(PE {pu})->{v}(PE {pv}) missing neighbor read pointing to PE {pu}",
                )
            else:
                mid_writers = [
                    pe_writers[pu][(tu + step) % ii]
                    for step in range(1, delay)
                    if (tu + step) % ii in pe_writers.get(pu, {})
                ]
                rout_clobbered = (
                    any(w[0] == "ROUT" for w in mid_writers)
                    if active_contract.ir_preserves_or
                    else bool(mid_writers)
                )
                if out_kind == "ROUT":
                    _require(
                        not rout_clobbered and any(k == "ROUT" for k, _ in slot_reads),
                        f"same-PE edge {u}->{v}: producer writes ROUT (clobbered={rout_clobbered}), consumer reads {inst_by_node[v]['raw'][1:]}",
                    )
                else:
                    if not active_contract.allow_dual_write:
                        _require(
                            any(k == "REG" and val == out_val for k, val in slot_reads),
                            f"single-destination violation on {u}->{v}: producer writes R{out_val} (not ROUT), consumer reads {inst_by_node[v]['raw'][1:]}",
                        )
                    else:
                        _require(
                            any((k == "REG" and val == out_val) or (not rout_clobbered and k == "ROUT") for k, val in slot_reads),
                            f"same-PE edge {u}->{v}: consumer missing R{out_val}/ROUT read",
                        )

        if out_kind == "REG":
            active = {(tu + step) % ii for step in range(0, max(1, max_delay))}
            reg_live_cycles.setdefault((pu, out_val), []).append((f"node:{u}", active))

    # Periodic read-before-write overlap check across modulo wrap.
    for (pe, reg_idx), intervals in reg_live_cycles.items():
        for i in range(len(intervals)):
            la, sa = intervals[i]
            for j in range(i + 1, len(intervals)):
                lb, sb = intervals[j]
                overlap = sa & sb
                _require(
                    not overlap,
                    f"physical RF conflict on PE {pe} R{reg_idx}: {la} and {lb} overlap at cycles {sorted(overlap)}",
                )

    # Live-out consistency.
    for lo_src, _ in dfg_spec.liveout_edges:
        _require(lo_src in inst_by_node, f"live-out producer {lo_src} missing")
        info = inst_by_node[lo_src]
        pe_s, cyc_s = info["pe"], info["cycle"]
        out_kind, out_val = info["out"]
        exp_tok = "ROUT" if out_kind == "ROUT" else f"R{out_val}"
        if fini_stores is not None:
            _require(
                (pe_s, exp_tok) in fini_stores,
                f"live-out mismatch for node {lo_src}: expected Fini store ({pe_s}, {exp_tok}), got {sorted(fini_stores)}",
            )
            if kernel_last_cycle is not None:
                for tail_cyc in range(cyc_s + 1, kernel_last_cycle + 1):
                    writer = pe_writers.get(pe_s, {}).get(tail_cyc)
                    if writer is None:
                        continue
                    if out_kind == "ROUT" and (not active_contract.ir_preserves_or or writer[0] == "ROUT"):
                        raise PhysicalValidationError(
                            f"live-out ROUT from node {lo_src} on PE {pe_s} clobbered at kernel cycle {tail_cyc}"
                        )
                    if out_kind == "REG" and writer == ("REG", out_val):
                        raise PhysicalValidationError(
                            f"live-out R{out_val} from node {lo_src} on PE {pe_s} clobbered at kernel cycle {tail_cyc}"
                        )

    return {
        "valid": True,
        "scope": PHYSICAL_PARTIAL,
        "ii": ii,
        "register_count": R,
        "allow_dual_write": active_contract.allow_dual_write,
        "intervals_checked": sum(len(v) for v in reg_live_cycles.values()),
        "scope_limitations": PHYSICAL_SCOPE_LIMITATIONS,
    }


# ============================================================================
# L01 + L02 + L03 Integrated Assembly Validator & Reference Interpreter
# ============================================================================


def validate_physical_assembly(
    dfg_spec: PhysicalDFGSpec,
    witness: dict[str, Any],
    assembly_text: str,
    contract: PhysicalISAContract | None = None,
    *,
    reference_inputs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Validate physical assembly against DFG, ISA, Init/Fini, branch-(II-1), and RF contracts."""
    R = witness.get("register_count") if contract is None else contract.register_count
    active_contract = contract or PhysicalISAContract(
        register_count=R if _is_strict_int(R) else 0, rows=dfg_spec.rows, cols=dfg_spec.cols,
    )
    pe_count = dfg_spec.rows * dfg_spec.cols
    parsed = parse_assembly_sections(assembly_text, pe_count=pe_count)
    blocks = parsed["blocks"]
    k_start, k_end = parsed["kernel_range"]
    ii = witness.get("ii")
    _require(
        _is_strict_int(ii) and k_end - k_start + 1 == ii,
        f"Kernel length {k_end - k_start + 1} != witness II={ii}",
    )

    # Validate syntax & register bounds on every Init, Kernel, and Fini instruction.
    init_loads: set[tuple[int, str]] = set()
    init_imms: dict[tuple[int, str], int] = {}
    for it in parsed["init_cycles"]:
        for pe, raw_tokens in enumerate(blocks[it]):
            mn, args = _validate_instruction_syntax(raw_tokens, active_contract, allow_init_sentinel=True)
            if mn == "LWD":
                init_loads.add((pe, args[0]))
            elif mn in INIT_IMM_OPCODES and len(args) == 3 and args[1] in ("-1", "ZERO"):
                _require(
                    INT_LITERAL_RE.fullmatch(args[2]) is not None,
                    f"Init immediate instruction on PE {pe} must use integer literal, got {raw_tokens}",
                )
                init_imms[(pe, args[0])] = int(args[2])
            elif mn == "MV" and len(args) == 2 and INT_LITERAL_RE.fullmatch(args[1]) is not None:
                init_imms[(pe, args[0])] = int(args[1])

    for kt in range(k_start, k_end + 1):
        for raw_tokens in blocks[kt]:
            _validate_instruction_syntax(raw_tokens, active_contract, allow_init_sentinel=False)

    fini_stores: set[tuple[int, str]] = set()
    for ft in parsed["fini_cycles"]:
        for pe, raw_tokens in enumerate(blocks[ft]):
            mn, args = _validate_instruction_syntax(raw_tokens, active_contract, allow_init_sentinel=False)
            if mn in ("SWD", "SWI"):
                fini_stores.add((pe, args[0]))

    if dfg_spec.liveout_edges:
        _require(bool(fini_stores), "missing Fini SWD/SWI store for declared live-out edges")

    # Validate RF + placement + single-destination + live-in/out bindings first.
    rf_result = validate_physical_register_file(
        dfg_spec,
        witness,
        active_contract.register_count,
        contract=active_contract,
        init_loads=init_loads,
        fini_stores=fini_stores if dfg_spec.liveout_edges else None,
        kernel_last_cycle=ii - 1,
    )

    abs_mapping = {e["node"]: (e["pe"], e["time"]) for e in witness["placements"]}
    inst_by_node = {inst["node"]: inst for inst in witness["instructions"]}

    # Verify Init immediate bindings against declared init_immediates (closes historical Stage 6 gap).
    expected_inits = _resolve_expected_init_immediates(dfg_spec, abs_mapping)
    for slot, exp_val in expected_inits.items():
        _require(
            slot in init_imms,
            f"missing Init immediate initialization on PE {slot[0]} {slot[1]} (expected {exp_val})",
        )
        _require(
            init_imms[slot] == exp_val,
            f"Init immediate mismatch on PE {slot[0]} {slot[1]}: expected {exp_val}, got {init_imms[slot]}",
        )
    for slot, got_val in init_imms.items():
        if slot not in expected_inits:
            raise PhysicalValidationError(
                f"unexpected Init immediate initialization on PE {slot[0]} {slot[1]}={got_val}"
            )

    # L02: Branch-at-(II-1) and branch polarity/target check.
    branch_nodes = dfg_spec.resolved_branch_nodes()
    check_branch_placement(
        abs_mapping,
        branch_nodes,
        ii,
        opcodes=dfg_spec.opcodes,
        asm_blocks=blocks,
        kernel_start=k_start,
        contract=active_contract,
    )

    # Bind every Kernel (pe, cyc) slot to NOP or exact DFG opcode + ordered operands.
    slot_to_node = {(pe, t % ii): n for n, (pe, t) in abs_mapping.items()}
    checked_ops = 0
    for cyc in range(ii):
        kt = k_start + cyc
        for pe in range(pe_count):
            mnemonic, *args = blocks[kt][pe]
            node_id = slot_to_node.get((pe, cyc))
            if node_id is None:
                _require(
                    mnemonic == "NOP",
                    f"unoccupied kernel slot (PE={pe}, cycle={cyc}) must be NOP, got {blocks[kt][pe]}",
                )
                continue

            dfg_op = dfg_spec.opcodes[node_id].lower()
            allowed_asms = active_contract.dfg_to_asm_opcodes.get(dfg_op)
            _require(
                allowed_asms is None or mnemonic in allowed_asms,
                f"opcode mismatch for node {node_id} ({dfg_op}): got {mnemonic}",
            )

            raw_regs = inst_by_node[node_id]["registers"]
            if dfg_op == "phi":
                exp_dst = "ROUT" if raw_regs[0] in (-1, "ROUT") else f"R{raw_regs[0]}"
                _require(
                    len(args) >= 2 and args[0] == exp_dst,
                    f"phi node {node_id} destination mismatch: expected {exp_dst}, got {args}",
                )
                checked_ops += 1
                continue

            node_operands = dfg_spec.operands[node_id]
            reg_slots = raw_regs[1 : 1 + len(node_operands)]
            _require(
                len(reg_slots) == len(node_operands),
                f"node {node_id} operand/register arity mismatch",
            )
            ordered_expected = []
            for src, tok in zip(node_operands, reg_slots):
                if src in dfg_spec.constants:
                    const_str = str(dfg_spec.constants[src])
                    _require(
                        tok == "CONST" or (not isinstance(tok, bool) and str(tok) == const_str),
                        f"node {node_id} constant operand {src} witness slot mismatch: expected 'CONST' or {const_str!r}, got {tok!r}",
                    )
                    ordered_expected.append(const_str)
                else:
                    ordered_expected.append(str(tok))

            if node_id in branch_nodes:
                _require(
                    args == [*ordered_expected, str(k_start)],
                    f"branch node {node_id} ordered operand/target mismatch: expected {ordered_expected + [str(k_start)]}, got {args}",
                )
            else:
                exp_dst = "ROUT" if raw_regs[0] in (-1, "ROUT") else f"R{raw_regs[0]}"
                _require(
                    args[0] == exp_dst,
                    f"node {node_id} destination mismatch: expected {exp_dst}, got {args[0]}",
                )
                _require(
                    args[1:] == ordered_expected,
                    f"node {node_id} ordered operand/constant mismatch: expected {ordered_expected}, got {args[1:]}",
                )
            checked_ops += 1

    sim_results: list[dict[Any, int]] = []
    if reference_inputs is not None:
        for case in reference_inputs:
            outputs = simulate_physical_assembly(
                assembly_text,
                case["livein_values"],
                register_count=active_contract.register_count,
                rows=dfg_spec.rows,
                cols=dfg_spec.cols,
                max_iters=case.get("max_iters", 256),
            )
            for k, expected_val in case["expected_outputs"].items():
                _require(
                    outputs.get(k) == expected_val,
                    f"reference simulation output mismatch for {k}: expected {expected_val}, got {outputs.get(k)}",
                )
            sim_results.append(outputs)

    return {
        "valid": True,
        "scope": PHYSICAL_PARTIAL,
        "ii": ii,
        "register_count": active_contract.register_count,
        "kernel_bindings": checked_ops,
        "init_loads": len(init_loads),
        "init_immediates": len(init_imms),
        "liveout_stores": len(fini_stores),
        "rf_intervals_checked": rf_result["intervals_checked"],
        "simulation_cases_passed": len(sim_results),
        "scope_limitations": PHYSICAL_SCOPE_LIMITATIONS,
    }


def simulate_physical_assembly(
    assembly_text: str,
    livein_values: dict[tuple[int, str], int],
    *,
    register_count: int = 4,
    rows: int = 4,
    cols: int = 4,
    max_iters: int = 256,
) -> dict[tuple[int, str], int]:
    """Deterministic cycle-accurate interpreter for supported arithmetic/branch CGRA assembly."""
    pe_count = rows * cols
    parsed = parse_assembly_sections(assembly_text, pe_count=pe_count)
    blocks = parsed["blocks"]
    k_start, k_end = parsed["kernel_range"]

    rout = [0] * pe_count
    regs = [[0] * register_count for _ in range(pe_count)]
    outputs: dict[tuple[int, str], int] = {}

    def _read(tok: str, pe: int, prev_rout: list[int], prev_regs: list[list[int]]) -> int:
        if tok == "ROUT" or tok == "SELF":
            return prev_rout[pe]
        if tok in ("ZERO", "-1"):
            return 0
        if tok in NEIGHBOR_DIRS:
            return prev_rout[neighbor_pe(pe, tok, rows, cols)]
        m = REG_TOKEN_RE.fullmatch(tok)
        if m is not None:
            idx = int(m.group(1))
            _require(0 <= idx < register_count, f"sim register {tok} out of bounds")
            return prev_regs[pe][idx]
        if INT_LITERAL_RE.fullmatch(tok) is not None:
            return int(tok)
        raise PhysicalValidationError(f"unsupported operand token in simulator: {tok!r}")

    def _write(dst: str, val: int, pe: int, next_rout: list[int], next_regs: list[list[int]]) -> None:
        if dst == "ROUT":
            next_rout[pe] = val
            return
        m = REG_TOKEN_RE.fullmatch(dst)
        _require(m is not None, f"invalid sim destination {dst!r}")
        idx = int(m.group(1))
        _require(0 <= idx < register_count, f"sim destination {dst} out of bounds")
        next_regs[pe][idx] = val

    def _step(cycle: int) -> int | None:
        nonlocal rout, regs
        prev_rout = list(rout)
        prev_regs = [list(r) for r in regs]
        next_rout = list(rout)
        next_regs = [list(r) for r in regs]
        branch_target: int | None = None

        for pe, tokens in enumerate(blocks[cycle]):
            mn, *args = tokens
            if mn in ("NOP", "EXIT"):
                continue
            if mn == "LWD":
                _require((pe, args[0]) in livein_values, f"missing livein value for {(pe, args[0])}")
                _write(args[0], livein_values[(pe, args[0])], pe, next_rout, next_regs)
            elif mn == "SWD":
                outputs[(pe, args[0])] = _read(args[0], pe, prev_rout, prev_regs)
            elif mn == "MV":
                _write(args[0], _read(args[1], pe, prev_rout, prev_regs), pe, next_rout, next_regs)
            elif mn in ("ADD", "SADD"):
                _write(args[0], _read(args[1], pe, prev_rout, prev_regs) + _read(args[2], pe, prev_rout, prev_regs), pe, next_rout, next_regs)
            elif mn in ("SUB", "SSUB"):
                _write(args[0], _read(args[1], pe, prev_rout, prev_regs) - _read(args[2], pe, prev_rout, prev_regs), pe, next_rout, next_regs)
            elif mn in ("MUL", "SMUL"):
                _write(args[0], _read(args[1], pe, prev_rout, prev_regs) * _read(args[2], pe, prev_rout, prev_regs), pe, next_rout, next_regs)
            elif mn == "LAND":
                _write(args[0], _read(args[1], pe, prev_rout, prev_regs) & _read(args[2], pe, prev_rout, prev_regs), pe, next_rout, next_regs)
            elif mn == "LOR":
                _write(args[0], _read(args[1], pe, prev_rout, prev_regs) | _read(args[2], pe, prev_rout, prev_regs), pe, next_rout, next_regs)
            elif mn == "LXOR":
                _write(args[0], _read(args[1], pe, prev_rout, prev_regs) ^ _read(args[2], pe, prev_rout, prev_regs), pe, next_rout, next_regs)
            elif mn == "SLT":
                _write(args[0], _read(args[1], pe, prev_rout, prev_regs) << _read(args[2], pe, prev_rout, prev_regs), pe, next_rout, next_regs)
            elif mn == "SRT":
                _write(args[0], _read(args[1], pe, prev_rout, prev_regs) >> _read(args[2], pe, prev_rout, prev_regs), pe, next_rout, next_regs)
            elif mn in ("BNE", "BEQ", "BLT", "BGE", "BLE", "BGT"):
                a = _read(args[0], pe, prev_rout, prev_regs)
                b = _read(args[1], pe, prev_rout, prev_regs)
                taken = {
                    "BNE": a != b, "BEQ": a == b,
                    "BLT": a < b, "BGE": a >= b,
                    "BLE": a <= b, "BGT": a > b,
                }[mn]
                if taken:
                    branch_target = int(args[2])
            else:
                raise PhysicalValidationError(f"unsupported opcode {mn!r} in reference simulator")

        rout, regs = next_rout, next_regs
        return branch_target

    for it in parsed["init_cycles"]:
        _step(it)

    iters = 0
    pc = k_start
    while k_start <= pc <= k_end:
        if pc == k_start:
            iters += 1
            _require(iters <= max_iters, f"simulation exceeded max_iters={max_iters}")
        target = _step(pc)
        if target is not None:
            pc = target
        else:
            pc += 1

    for ft in parsed["fini_cycles"]:
        _step(ft)

    return outputs

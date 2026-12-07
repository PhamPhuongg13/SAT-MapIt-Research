"""Safe adapters to invoke Official, Original Reproduction, Learning, and Verified RAs.

Validates operand ports, register indices, and actual 2D-torus neighbor direction
codes (RCR/RCL/RCT/RCB) without fabricating OR routing when ISA fields are wrong.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from src import register_allocator as learning_ra
from src import register_allocator_original as original_ra
from src import register_allocator_verified as verified_ra


PINNED_OFFICIAL_COMMIT = "82c30993b087fb1b836f7e5d485bcc6db04b6fe7"


def get_pinned_official_dir(require=False):
    """Return path to official checkout at pinned SHA; fail loudly if ``require=True``."""
    official_dir = os.environ.get("SAT_MAPIT_OFFICIAL_DIR")
    if not official_dir:
        if require:
            raise AssertionError(
                "SAT_MAPIT_OFFICIAL_DIR is not set; cannot silently skip pinned official check"
            )
        return None
    p = Path(official_dir)
    if not p.exists():
        if require:
            raise AssertionError(f"SAT_MAPIT_OFFICIAL_DIR does not exist: {p}")
        return None
    proc = subprocess.run(
        ["git", "-C", str(p), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or proc.stdout.strip() != PINNED_OFFICIAL_COMMIT:
        if require:
            raise AssertionError(
                f"Official checkout SHA mismatch: got {proc.stdout.strip()!r}, expected {PINNED_OFFICIAL_COMMIT}"
            )
        return None
    return p


def infer_operand_inputs(nodes, edges):
    """Assign deterministic operand ports (LOp, ROp, predicate) for ISA adapters."""
    incoming = {n: [] for n in nodes}
    for u, v, d in edges:
        incoming[v].append(u)
    op_inputs = {}
    for n in nodes:
        srcs = incoming[n]
        lop = srcs[0] if len(srcs) >= 1 else -1
        rop = srcs[1] if len(srcs) >= 2 else -1
        pred = srcs[2] if len(srcs) >= 3 else -1
        op_inputs[n] = (lop, rop, pred)
    return op_inputs


def expected_torus_direction_codes(pe_s, pe_d, cols, rows):
    """Return legal OpenEdgeCGRA neighbor direction code(s) for pe_s -> pe_d."""
    if pe_s == pe_d:
        return set()
    i1, j1 = pe_s // cols, pe_s % cols
    i2, j2 = pe_d // cols, pe_d % cols
    codes = set()
    if i1 == i2:
        if pe_s == pe_d + 1 or (pe_d - pe_s) == cols - 1:
            codes.add(original_ra.RCR)
        if pe_s == pe_d - 1 or (pe_s - pe_d) == cols - 1:
            codes.add(original_ra.RCL)
    if j1 == j2:
        if pe_s == pe_d + cols or (i2 - i1) == rows - 1:
            codes.add(original_ra.RCB)
        if pe_s == pe_d - cols or (i1 - i2) == rows - 1:
            codes.add(original_ra.RCT)
    return codes


def _decode_and_validate_isa(mapping, edges, cols, rows, register_count, outregs, inst_ops):
    """Decode assignments and validate ISA-level operand ports, direction codes, and bounds."""
    assignments = {}
    isa_errors = []

    for u, v, d in edges:
        pe_s = mapping[u][0]
        pe_d = mapping[v][0]
        v_ops = inst_ops[v]

        matched_slots = []
        if v_ops["LOp"] == u:
            matched_slots.append(("opA", v_ops["opA"]))
        if v_ops["ROp"] == u:
            matched_slots.append(("opB", v_ops["opB"]))
        if v_ops["predicate"] == u:
            matched_slots.append(("muxflag", v_ops["muxflag"]))

        if not matched_slots:
            return None, [{"kind": "MISSING_OPERAND_PORT", "edge": [u, v, d]}]

        # All ports on v reading u should agree (e.g. LOp == ROp or LOp == predicate).
        codes_for_edge = {val for _, val in matched_slots}
        if len(codes_for_edge) > 1:
            isa_errors.append(
                {"kind": "INCONSISTENT_OPERAND_PORTS", "edge": [u, v, d], "slots": matched_slots}
            )

        assigned = matched_slots[0][1]

        if any(slot == "muxflag" and val >= 0 and val not in (100, 101, 102, 103) for slot, val in matched_slots):
            isa_errors.append(
                {"kind": "INVALID_PREDICATE_IR_IN_ISA", "edge": [u, v, d], "muxflag": v_ops["muxflag"]}
            )

        if pe_s != pe_d:
            expected_dirs = expected_torus_direction_codes(pe_s, pe_d, cols, rows)
            if assigned not in expected_dirs:
                isa_errors.append(
                    {
                        "kind": "INVALID_NEIGHBOR_DIRECTION_CODE",
                        "edge": [u, v, d],
                        "pe_s": pe_s,
                        "pe_d": pe_d,
                        "actual_code": assigned,
                        "expected_codes": sorted(expected_dirs),
                    }
                )
                assignments[(u, v, d)] = {
                    "type": "INVALID_OR_ROUTING",
                    "pe": pe_s,
                    "isa_code": assigned,
                }
            else:
                assignments[(u, v, d)] = {"type": "OR", "pe": pe_s, "isa_code": assigned}
        elif assigned == original_ra.ROUT:
            assignments[(u, v, d)] = {"type": "OR", "pe": pe_s}
        elif 0 <= assigned < register_count:
            assignments[(u, v, d)] = {"type": "IR", "pe": pe_s, "register": assigned}
        else:
            isa_errors.append(
                {
                    "kind": "INVALID_REGISTER_OR_OPERAND_CODE",
                    "edge": [u, v, d],
                    "isa_code": assigned,
                    "register_count": register_count,
                }
            )
            assignments[(u, v, d)] = {"type": "INVALID", "pe": pe_s, "isa_code": assigned}

    for node, reg in outregs.items():
        if reg != -1 and not (0 <= reg < register_count):
            isa_errors.append(
                {"kind": "OUTREG_OUT_OF_RANGE", "node": node, "outreg": reg, "register_count": register_count}
            )

    return assignments, isa_errors


def _run_original_in_process(mapping, edges, op_inputs, II, cols, rows, register_count):
    """Run original_ra in-process; catches SystemExit(0) and always clears class state."""
    original_ra.RegisterAllocator.interference_graphs.clear()
    try:
        ra = original_ra.adapt_mapping(
            mapping, edges, op_inputs, II, cols, rows, register_count
        )
        graphs = ra.generate_interference_graphs(
            ra.kernel, cols * rows, ra.DFG, ra.instructions, register_count
        )
        ra.add_interference_graphs(graphs)
        ra.allocate_registers()
        ra.assign_registers(cols, rows)

        outregs = {}
        inst_ops = {}
        for pe, inst_list in ra.instructions.items():
            for inst in inst_list:
                outregs[inst.nodeid] = inst.outreg
                inst_ops[inst.nodeid] = {
                    "pe": pe,
                    "time": inst.time,
                    "outreg": inst.outreg,
                    "LOp": inst.LOp,
                    "ROp": inst.ROp,
                    "predicate": inst.predicate,
                    "opA": inst.opA,
                    "opB": inst.opB,
                    "muxflag": inst.muxflag,
                }
        overlaps_per_pe = {
            pe: [(ov.source.id, ov.destination.id) for ov in g.overlaps]
            for pe, g in graphs.items()
        }
        intervals_per_pe = {
            pe: [
                (iv.id, iv.source.nodeid, iv.destination.nodeid, iv.start, iv.end, iv.color)
                for iv in g.intervals
            ]
            for pe, g in graphs.items()
        }
        return {
            "status": "SAT",
            "outregs": outregs,
            "inst_ops": inst_ops,
            "overlaps": overlaps_per_pe,
            "intervals": intervals_per_pe,
        }
    except SystemExit:
        return {"status": "EXIT_0"}
    except Exception as exc:
        return {"status": "CRASH", "error": f"{type(exc).__name__}: {exc}"}
    finally:
        original_ra.RegisterAllocator.interference_graphs.clear()


def run_original_ra(mapping, edges, II, register_count, cols=1, rows=1, operand_inputs=None):
    """Run ``src/register_allocator_original.py`` and decode + validate ISA assignments."""
    nodes = list(mapping.keys())
    op_inputs = operand_inputs if operand_inputs is not None else infer_operand_inputs(nodes, edges)
    res = _run_original_in_process(mapping, edges, op_inputs, II, cols, rows, register_count)
    if res["status"] != "SAT":
        return res

    assignments, isa_errors = _decode_and_validate_isa(
        mapping, edges, cols, rows, register_count, res["outregs"], res["inst_ops"]
    )
    if assignments is None:
        return {"status": "CRASH", "error": isa_errors[0]["kind"]}

    res["assignments"] = assignments
    res["isa_valid"] = len(isa_errors) == 0
    res["isa_errors"] = isa_errors
    return res


def run_official_ra_subprocess(
    official_dir, mapping, edges, II, register_count, cols=1, rows=1, operand_inputs=None
):
    """Run the pinned official ``mapper/RegisterAllocator.py`` in an isolated subprocess."""
    nodes = list(mapping.keys())
    op_inputs = operand_inputs if operand_inputs is not None else infer_operand_inputs(nodes, edges)
    payload = {
        "official_mapper": str(Path(official_dir) / "mapper"),
        "mapping": {str(k): list(v) for k, v in mapping.items()},
        "edges": [list(e) for e in edges],
        "op_inputs": {str(k): list(v) for k, v in op_inputs.items()},
        "II": II,
        "register_count": register_count,
        "cols": cols,
        "rows": rows,
    }
    script = """
import json, sys
from types import SimpleNamespace
cfg = json.loads(sys.stdin.read())
sys.path.insert(0, cfg["official_mapper"])
import RegisterAllocator as off_ra

mapping = {int(k): tuple(v) for k, v in cfg["mapping"].items()}
edges = [tuple(e) for e in cfg["edges"]]
op_inputs = {int(k): tuple(v) for k, v in cfg["op_inputs"].items()}
II = cfg["II"]
rc = cfg["register_count"]
cols, rows = cfg["cols"], cfg["rows"]

kernel = {c: {} for c in range(II)}
instructions = {}
for nid, (pe, cyc, it) in mapping.items():
    lop, rop, pred = op_inputs[nid]
    inst = SimpleNamespace(
        instruction_id=nid, nodeid=nid, name="", outreg=-1,
        time=cyc, pe=pe, LOp=lop, ROp=rop, predicate=pred,
        opA=-1, opB=-1, muxflag=-1, immediate=0, opcode=-1, cycle_destination=-1
    )
    instructions.setdefault(pe, []).append(inst)
    kernel[cyc][pe] = nid

dfg = SimpleNamespace(
    edges=[SimpleNamespace(source=SimpleNamespace(id=u), destination=SimpleNamespace(id=v)) for u, v, _ in edges],
    constants=[],
)
try:
    ra = off_ra.RegisterAllocator(dfg, {}, kernel, instructions, rows, cols, rc)
    graphs = ra.generateInterferenceGraphs(kernel, cols * rows, dfg, ra.instructions, rc)
    ra.addInterferenceGraphs(graphs)
    ra.allocateRegisters()
    ra.assignRegisters(cols, rows)
    outregs = {}
    inst_ops = {}
    for pe, lst in ra.instructions.items():
        for inst in lst:
            outregs[str(inst.nodeid)] = inst.outreg
            inst_ops[str(inst.nodeid)] = {
                "pe": pe, "time": inst.time, "outreg": inst.outreg,
                "LOp": inst.LOp, "ROp": inst.ROp, "predicate": inst.predicate,
                "opA": inst.opA, "opB": inst.opB, "muxflag": inst.muxflag,
            }
    print("RESULT_JSON:" + json.dumps({"status": "SAT", "outregs": outregs, "inst_ops": inst_ops}))
except SystemExit:
    print("RESULT_JSON:" + json.dumps({"status": "EXIT_0"}))
except Exception as exc:
    print("RESULT_JSON:" + json.dumps({"status": "CRASH", "error": f"{type(exc).__name__}: {exc}"}))
"""
    proc = subprocess.run(
        [sys.executable, "-c", script],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("RESULT_JSON:"):
            data = json.loads(line[len("RESULT_JSON:"):])
            if data["status"] == "SAT":
                data["outregs"] = {int(k): v for k, v in data["outregs"].items()}
                data["inst_ops"] = {int(k): v for k, v in data["inst_ops"].items()}
                assignments, isa_errors = _decode_and_validate_isa(
                    mapping, edges, cols, rows, register_count, data["outregs"], data["inst_ops"]
                )
                if assignments is None:
                    return {"status": "CRASH", "error": isa_errors[0]["kind"]}
                data["assignments"] = assignments
                data["isa_valid"] = len(isa_errors) == 0
                data["isa_errors"] = isa_errors
            return data
    return {"status": "CRASH", "error": proc.stderr.strip() or proc.stdout.strip()}


def run_learning_ra(mapping, edges, II, register_count):
    """Run ``src/register_allocator.py`` safely."""
    try:
        res = learning_ra.register_allocation(mapping, edges, II, register_count)
        if res["success"]:
            outregs = {n: -1 for n in mapping}
            for _, pe_alloc in res["allocation"].items():
                for n, reg in pe_alloc.items():
                    outregs[n] = reg
            return {"status": "SAT", **res, "outregs": outregs}
        return {"status": "INFEASIBLE", **res}
    except Exception as exc:
        return {"status": "CRASH", "error": f"{type(exc).__name__}: {exc}"}


def run_verified_ra(
    mapping,
    edges,
    II,
    register_count,
    nodes=None,
    connections=None,
    convention="reverse",
    hw=None,
    timeout_seconds=None,
):
    """Run ``src/register_allocator_verified.py`` safely."""
    try:
        res = verified_ra.register_allocation(
            mapping=mapping,
            edges=edges,
            II=II,
            register_count=register_count,
            nodes=nodes,
            connections=connections,
            iteration_convention=convention,
            hardware_model=hw,
            timeout_seconds=timeout_seconds,
        )
        return res
    except Exception as exc:
        return {"status": "INVALID_INPUT", "success": None, "error": f"{type(exc).__name__}: {exc}"}

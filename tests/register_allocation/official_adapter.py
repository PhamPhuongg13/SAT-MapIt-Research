"""Safe adapters to invoke Official, Original Reproduction, Learning, and Verified RAs.

Handles Official / Original ``exit(0)`` calls cleanly via subprocess or isolated
invocation without polluting shared class-level state.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from src import register_allocator as learning_ra
from src import register_allocator_original as original_ra
from src import register_allocator_verified as verified_ra


PINNED_OFFICIAL_COMMIT = "82c30993b087fb1b836f7e5d485bcc6db04b6fe7"


def get_pinned_official_dir():
    """Return path to official checkout iff SAT_MAPIT_OFFICIAL_DIR is set & at pinned SHA."""
    official_dir = os.environ.get("SAT_MAPIT_OFFICIAL_DIR")
    if not official_dir:
        return None
    p = Path(official_dir)
    if not p.exists():
        return None
    proc = subprocess.run(
        ["git", "-C", str(p), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or proc.stdout.strip() != PINNED_OFFICIAL_COMMIT:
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
    """Run ``src/register_allocator_original.py`` and decode standardized assignments."""
    nodes = list(mapping.keys())
    op_inputs = operand_inputs if operand_inputs is not None else infer_operand_inputs(nodes, edges)
    res = _run_original_in_process(mapping, edges, op_inputs, II, cols, rows, register_count)
    if res["status"] != "SAT":
        return res

    assignments = {}
    for u, v, d in edges:
        pe_s = mapping[u][0]
        pe_d = mapping[v][0]
        v_ops = res["inst_ops"][v]
        if v_ops["LOp"] == u:
            assigned = v_ops["opA"]
        elif v_ops["ROp"] == u:
            assigned = v_ops["opB"]
        elif v_ops["predicate"] == u:
            assigned = v_ops["muxflag"]
        else:
            return {"status": "CRASH", "error": f"Operand slot not found for edge {(u, v, d)}"}

        if pe_s != pe_d:
            # Cross-PE uses neighbor ROUT (RCR/RCL/RCT/RCB or -1 if unrouted)
            assignments[(u, v, d)] = {"type": "OR", "pe": pe_s, "isa_code": assigned}
        elif assigned == original_ra.ROUT:
            assignments[(u, v, d)] = {"type": "OR", "pe": pe_s}
        elif assigned >= 0:
            assignments[(u, v, d)] = {"type": "IR", "pe": pe_s, "register": assigned}
        else:
            assignments[(u, v, d)] = {"type": "UNKNOWN", "pe": pe_s, "isa_code": assigned}

    res["assignments"] = assignments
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
import ISA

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
                assignments = {}
                for u, v, d in edges:
                    pe_s = mapping[u][0]
                    pe_d = mapping[v][0]
                    v_ops = data["inst_ops"][v]
                    if v_ops["LOp"] == u:
                        assigned = v_ops["opA"]
                    elif v_ops["ROp"] == u:
                        assigned = v_ops["opB"]
                    elif v_ops["predicate"] == u:
                        assigned = v_ops["muxflag"]
                    else:
                        return {"status": "CRASH", "error": f"Slot missing for {(u, v, d)}"}
                    if pe_s != pe_d:
                        assignments[(u, v, d)] = {"type": "OR", "pe": pe_s, "isa_code": assigned}
                    elif assigned == -1:
                        assignments[(u, v, d)] = {"type": "OR", "pe": pe_s}
                    else:
                        assignments[(u, v, d)] = {"type": "IR", "pe": pe_s, "register": assigned}
                data["assignments"] = assignments
            return data
    return {"status": "CRASH", "error": proc.stderr.strip() or proc.stdout.strip()}


def run_learning_ra(mapping, edges, II, register_count):
    """Run ``src/register_allocator.py`` safely."""
    try:
        res = learning_ra.register_allocation(mapping, edges, II, register_count)
        if res["success"]:
            outregs = {n: -1 for n in mapping}
            for pe, pe_alloc in res["allocation"].items():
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
        return {"status": "ERROR", "success": False, "error": f"{type(exc).__name__}: {exc}"}

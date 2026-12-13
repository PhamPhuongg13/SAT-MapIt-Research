"""External driver for both Original revisions. Never changes upstream code."""

import json
from pathlib import Path
import sys


def main():
    repo, mode, prefix = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    legacy = mode == "original-legacy"
    sys.path.insert(0, str(repo / ("Mapper" if legacy else "mapper")))
    from main import Mapper, Parser, generateInstructions

    parser = Parser()
    parser.parseNodeFile(f"{prefix}_nodes")
    parser.parseEdgeFile(f"{prefix}_edges")
    if legacy:
        parser.parseLiveInNodeFile(f"{prefix}_liveinnodes")
        parser.parseLiveOutNodeFile(f"{prefix}_liveoutnodes")
        parser.parseLiveInEdgeFile(f"{prefix}_livein_edges")
        parser.parseLiveOutEdgeFile(f"{prefix}_liveout_edges")
        parser.parseConstantsFile(f"{prefix}_constants")

    dfg = parser.getDFG()
    print(f"#nodes: {len(dfg.nodes)}")
    mapper = Mapper(4, 4, 10, dfg, prefix.name)
    mapper.findMapping()
    kernel = mapper.getKernel()
    if not kernel or not any(kernel.values()):
        raise SystemExit("Mapper produced no kernel")
    instructions = generateInstructions(kernel, dfg)
    mapper.generateMapping(instructions)
    # Upstream may call exit(0) inside either method. Write evidence only after both return.
    mapper.printAssembly()

    def node_id(inst):
        return inst.id if legacy else inst.nodeid

    rows = [{"node": node_id(inst), "pe": inst.pe, "cycle": inst.time,
             "registers": [inst.outreg, inst.opA, inst.opB, inst.muxflag]}
            for per_pe in instructions.values() for inst in per_pe]
    witness = {
        "ii": mapper.II,
        "schedule": [[n, t] for t, nodes in mapper.schedule.items() for n in nodes],
        "kernel": [[n, pe, cycle] for cycle, per_pe in kernel.items() for pe, n in per_pe.items()],
        "register_allocation_returned": True,
        "assembly_returned": True,
        # printAssembly has returned, but its textual encoding is not parsed here.
        # The returned instruction objects below are independently matched to
        # the scheduled kernel by witness.py.
        "instructions": rows,
    }
    Path("original-witness.json").write_text(json.dumps(witness, indent=2) + "\n")


if __name__ == "__main__":
    main()

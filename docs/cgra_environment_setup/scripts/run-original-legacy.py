"""Map the upstream StringSearch1 fixture with the pre-e22beda Original mapper."""

from pathlib import Path
import sys

repo = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(repo / "Mapper"))
from main import Mapper, Parser, generateInstructions

prefix = repo / "benchmarks" / "StringSearch" / "stringsearch1"
parser = Parser()
parser.parseNodeFile(f"{prefix}_nodes")
parser.parseEdgeFile(f"{prefix}_edges")
parser.parseLiveInNodeFile(f"{prefix}_liveinnodes")
parser.parseLiveOutNodeFile(f"{prefix}_liveoutnodes")
parser.parseLiveInEdgeFile(f"{prefix}_livein_edges")
parser.parseLiveOutEdgeFile(f"{prefix}_liveout_edges")
parser.parseConstantsFile(f"{prefix}_constants")

dfg = parser.getDFG()
print(f"#nodes: {len(dfg.nodes)}")
if len(dfg.nodes) != 15:
    raise SystemExit("Expected 15 instruction nodes in upstream StringSearch1")
mapper = Mapper(4, 4, 10, dfg, prefix.name)
mapper.findMapping()
kernel = mapper.getKernel()
if not kernel or not any(kernel.values()):
    raise SystemExit("Mapper produced no kernel")
mapper.generateMapping(generateInstructions(kernel, dfg))
mapper.printAssembly()
print(f"Mapped II: {mapper.II}")

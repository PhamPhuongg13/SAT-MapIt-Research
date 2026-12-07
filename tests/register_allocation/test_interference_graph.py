"""Tests for interference graph construction correctness (RA-05)."""

from src import register_allocator as learn_ra
from src import register_allocator_original as orig_ra
from src import register_allocator_verified as vra


def test_interference_graph_basic_properties():
    # Two PEs: PE 0 has 2 interfering intervals; PE 1 has 1 isolated interval
    mapping = {
        0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0),
        4: (1, 0, 0), 5: (1, 1, 0), 6: (1, 2, 0),
    }
    edges = [(0, 2, 0), (1, 3, 0), (4, 6, 0)]
    res = vra.register_allocation(mapping, edges, II=4, register_count=2)
    assert res["success"] is True
    g0 = res["graphs"][0]
    g1 = res["graphs"][1]
    assert g0 == {0: {1}, 1: {0}}  # undirected symmetric, no self-loops
    assert g1 == {4: set()}
    assert learn_ra.register_allocation(mapping, edges, 4, 2)["graphs"] == res["graphs"]


def test_self_interference_under_write_before_read():
    # Full-period self-loop 0->0 (d=1) at II=2 with node 1@1
    mapping = {0: (0, 0, 0), 1: (0, 1, 0)}
    edges = [(0, 0, 1)]
    res_rbw = vra.register_allocation(
        mapping, edges, II=2, register_count=1,
        hardware_model=vra.HardwareSpec(rw_order="read_before_write"),
    )
    assert res_rbw["success"] is True
    assert res_rbw["graphs"] == {0: {0: set()}}

    res_wbr = vra.register_allocation(
        mapping, edges, II=2, register_count=1,
        hardware_model=vra.HardwareSpec(rw_order="write_before_read"),
    )
    assert res_wbr["success"] is False
    assert res_wbr["graphs"] == {0: {0: {0}}}


def test_official_unmerged_multiple_consumers_spurious_self_edge():
    # Producer 0 has two IR consumers 2, 3 on PE 0 -> Official adds spurious edge between 0->2 and 0->3
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    edges = [(0, 2, 0), (0, 3, 0)]
    op_inputs = {0: (-1, -1, -1), 1: (-1, -1, -1), 2: (0, -1, -1), 3: (0, -1, -1)}

    ra = orig_ra.adapt_mapping(mapping, edges, op_inputs, II=4, grid_cols=1, grid_rows=1, register_count=1)
    graphs = ra.generate_interference_graphs(ra.kernel, 1, ra.DFG, ra.instructions, 1)
    assert len(graphs[0].intervals) == 2
    assert len(graphs[0].overlaps) == 1  # spurious edge between same producer's intervals!
    orig_ra.RegisterAllocator.interference_graphs.clear()

    res_v = vra.register_allocation(mapping, edges, II=4, register_count=1)
    assert res_v["success"] is True
    assert res_v["graphs"] == {0: {0: set()}}

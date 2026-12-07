"""Tests for live range construction and multiple-consumer merging (RA-03)."""

from src import register_allocator as learn_ra
from src import register_allocator_verified as vra


def test_multiple_same_pe_ir_consumers_merged():
    # Producer 0 at c=0 has two IR consumers: 2@2 (delta=2) and 3@3 (delta=3)
    # Intervening op 1 at c=1. Only ONE live range [0, 3) on PE 0!
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    edges = [(0, 2, 0), (0, 3, 0)]

    res_v = vra.register_allocation(mapping, edges, II=4, register_count=1)
    res_l = learn_ra.register_allocation(mapping, edges, II=4, register_count=1)

    assert res_v["success"] is True
    assert res_l["success"] is True
    assert res_v["live_ranges"] == {0: {0: (0, 3)}}
    assert res_l["live_ranges"] == {0: {0: (0, 3)}}
    assert res_v["graphs"] == {0: {0: set()}}


def test_mixed_or_and_ir_consumers_same_pe():
    # Producer 0 at c=0:
    # - consumer 1 at c=1 (delta=1, OR)
    # - consumer 3 at c=3 (delta=3, IR due to node 1@1)
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 3: (0, 3, 0)}
    edges = [(0, 1, 0), (0, 3, 0)]

    res_v_abs = vra.register_allocation(mapping, edges, II=4, register_count=1)
    assert res_v_abs["success"] is True
    assert res_v_abs["live_ranges"] == {0: {0: (0, 3)}}
    assert res_v_abs["assignments"][(0, 1, 0)] == {"type": "OR", "pe": 0}
    assert res_v_abs["assignments"][(0, 3, 0)] == {"type": "IR", "pe": 0, "register": 0}

    # Under single_destination ISA, consumer 1@1 is redirected to read 0's IR R0
    # so 0 only writes R0 (one destination).
    res_v_isa = vra.register_allocation(
        mapping,
        edges,
        II=4,
        register_count=1,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination"),
    )
    assert res_v_isa["success"] is True
    assert res_v_isa["assignments"][(0, 1, 0)] == {"type": "IR", "pe": 0, "register": 0}
    assert res_v_isa["assignments"][(0, 3, 0)] == {"type": "IR", "pe": 0, "register": 0}


def test_wrap_around_and_full_period_live_ranges():
    # II=4, 0@3 -> 2@1 (d=1, intervening 1@0): delta = 2, range [3, 5)
    mapping = {0: (0, 3, 0), 1: (0, 0, 0), 2: (0, 1, 0)}
    res = vra.register_allocation(mapping, [(0, 2, 1)], II=4, register_count=1)
    assert res["success"] is True
    assert res["live_ranges"] == {0: {0: (3, 5)}}

    # Full-period self-loop: 0@2 -> 0@2 (d=1) with 1@3: delta = 4, range [2, 6)
    mapping2 = {0: (0, 2, 0), 1: (0, 3, 0)}
    res2 = vra.register_allocation(mapping2, [(0, 0, 1)], II=4, register_count=1)
    assert res2["success"] is True
    assert res2["live_ranges"] == {0: {0: (2, 6)}}

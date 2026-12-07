"""Tests for RA-01 input contract validation and error handling."""

import pytest

from src import register_allocator_verified as vra


def test_invalid_ii_and_register_count():
    with pytest.raises(ValueError):
        vra.register_allocation({1: (0, 0, 0)}, [], 0, 1)
    with pytest.raises(ValueError):
        vra.register_allocation({1: (0, 0, 0)}, [], -2, 1)
    with pytest.raises(ValueError):
        vra.register_allocation({1: (0, 0, 0)}, [], True, 1)
    with pytest.raises(ValueError):
        vra.register_allocation({1: (0, 0, 0)}, [], 2, -1)
    with pytest.raises(ValueError):
        vra.register_allocation({1: (0, 0, 0)}, [], 2, False)


def test_resource_collision_rejected():
    # Two distinct nodes mapped to (PE=0, cycle=1) violate C2.
    mapping = {1: (0, 1, 0), 2: (0, 1, 1)}
    with pytest.raises(ValueError, match="Resource collision"):
        vra.register_allocation(mapping, [], 2, 1)


def test_cycle_out_of_range_and_unknown_pe():
    with pytest.raises(ValueError, match="out of range"):
        vra.register_allocation({1: (0, 2, 0)}, [], 2, 1)
    with pytest.raises(ValueError, match="out of range"):
        vra.register_allocation({1: (0, -1, 0)}, [], 2, 1)
    with pytest.raises(ValueError, match="Unknown PE"):
        vra.register_allocation({1: (5, 0, 0)}, [], 2, 1, connections={0: set()})


def test_invalid_edge_delay_caught_on_all_edges():
    # Cross-PE edge with delay 0 (violates 1 <= delta <= II) must be rejected.
    mapping = {1: (0, 0, 0), 2: (1, 0, 0)}
    with pytest.raises(ValueError, match="Invalid dependency delay"):
        vra.register_allocation(mapping, [(1, 2, 0)], 2, 1, connections={0: {1}, 1: {0}})

    # Same-PE non-IR edge with delay II+1 must also be rejected.
    mapping2 = {1: (0, 0, 0), 2: (0, 1, 0)}
    with pytest.raises(ValueError, match="Invalid dependency delay"):
        vra.register_allocation(mapping2, [(1, 2, 1)], 2, 1)


def test_connectivity_and_cross_pe_preservation_validated():
    mapping = {1: (0, 0, 0), 2: (1, 1, 0)}
    with pytest.raises(ValueError, match="Connectivity violation"):
        vra.register_allocation(mapping, [(1, 2, 0)], 2, 1, connections={0: set(), 1: set()})

    # Cross-PE edge 1->2 (delta=2) with intervening op 3 on PE 0 at cycle 1.
    mapping3 = {1: (0, 0, 0), 3: (0, 1, 0), 2: (1, 2, 0)}
    with pytest.raises(ValueError, match="Cross-PE OR preservation violated"):
        vra.register_allocation(mapping3, [(1, 2, 0)], 3, 1, connections={0: {1}, 1: {0}})


def test_missing_node_and_negative_distance():
    with pytest.raises(ValueError, match="Mapping nodes mismatch"):
        vra.register_allocation({1: (0, 0, 0)}, [], 2, 1, nodes=[1, 2])
    with pytest.raises(ValueError, match="non-negative"):
        vra.register_allocation({1: (0, 0, 0)}, [(1, 1, -1)], 1, 1)


def test_input_immutability():
    mapping = {1: (0, 0, 0), 2: (0, 1, 0), 3: (0, 2, 0)}
    edges = [(1, 3, 0)]
    conns = {0: set()}
    m_copy = dict(mapping)
    e_copy = list(edges)
    c_copy = {k: set(v) for k, v in conns.items()}
    res = vra.register_allocation(mapping, edges, 3, 1, connections=conns)
    assert res["success"] is True
    assert mapping == m_copy
    assert edges == e_copy
    assert conns == c_copy


def test_defensive_guards_and_hardware_variants():
    with pytest.raises(ValueError):
        vra.HardwareSpec(rw_order="bad")
    with pytest.raises(ValueError):
        vra.HardwareSpec(output_write_mode="bad")
    with pytest.raises(ValueError):
        vra.compute_dependency_delay((0, 0, 0), (0, 1, 0), 0, 0)
    with pytest.raises(ValueError):
        vra.compute_dependency_delay((0, 0, 0), (0, 1, 0), 0, 2, convention="bad")
    with pytest.raises(ValueError):
        vra.normalize_mapping({1: (0, 0)}, 2, convention="bad")
    with pytest.raises(ValueError):
        vra.normalize_mapping({1: (0, 0)}, 2, convention="reverse")
    with pytest.raises(ValueError):
        vra.normalize_mapping({1: (0,)}, 2, convention="absolute")
    with pytest.raises(ValueError):
        vra.normalize_mapping({1: (0, "x")}, 2, convention="absolute")
    with pytest.raises(ValueError):
        vra.normalize_mapping({1: (0, "x", 0)}, 2, convention="reverse")
    with pytest.raises(ValueError):
        vra.normalize_mapping({1: (-1, 0, 0)}, 2)
    with pytest.raises(ValueError):
        vra.intermediate_cycles(0, 5, 4)
    with pytest.raises(ValueError):
        vra.need_register({0: {}, 1: {}}, 0, 0, 1, 0)
    with pytest.raises(ValueError):
        vra.need_register({0: {}, 1: {}}, 0, 3, 1, 2)
    with pytest.raises(ValueError):
        vra.need_register({0: {}, 1: {}}, 0, 0, 3, 2)
    with pytest.raises(ValueError):
        vra.register_allocation({0: (0, 0, 0)}, [(0, 0)], 2, 1)
    with pytest.raises(ValueError):
        vra.register_allocation({0: (0, 0, 0)}, [(0, 9, 0)], 2, 1)
    with pytest.raises(ValueError):
        vra.is_overlap((0, 1), (0, 1), 0)
    with pytest.raises(ValueError):
        vra.is_overlap((2, 1), (0, 1), 2)
    assert vra.is_overlap((0, 0), (0, 1), 2) is False
    assert vra.is_overlap((0, 0), (0, 1), 2, rw_order="write_before_read") is True
    assert vra.is_overlap((0, 3), (1, 2), 2) is True
    with pytest.raises(ValueError):
        vra.color_interference_graph({}, -1)
    assert vra.verify_coloring({0: set()}, {}, 1) is False
    assert vra.verify_coloring({0: set()}, {0: 1}, 1) is False
    assert vra.verify_coloring({0: {1}, 1: {0}}, {0: 0, 1: 0}, 2) is False

    # nop_preserves_or=False tests
    hw_no_nop = vra.HardwareSpec(nop_preserves_or=False)
    r_nop = vra.register_allocation({0: (0, 0, 0), 1: (0, 2, 0)}, [(0, 1, 0)], 3, 1, hardware_model=hw_no_nop)
    assert r_nop["success"] is True and r_nop["assignments"][(0, 1, 0)]["type"] == "IR"
    with pytest.raises(ValueError, match="nop_preserves_or=False"):
        vra.register_allocation({0: (0, 0, 0), 1: (1, 2, 0)}, [(0, 1, 0)], 3, 1, connections={0: {1}, 1: {0}}, hardware_model=hw_no_nop)

    with pytest.raises(ValueError):
        vra.HardwareSpec(ir_preserves_or=True, output_write_mode="always_write_or")
    assert vra.HardwareSpec().model_name == "M_abstract"
    assert vra.HardwareSpec(output_write_mode="single_destination").model_name == "M_isa_conservative"
    assert vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True).model_name == "M_isa_general"
    # Timeout propagation in register_allocation and M_isa_general
    m_to = {i: (0, i, 0) for i in range(4)}
    r_to = vra.register_allocation(m_to, [(0, 2, 0), (1, 3, 0)], 4, 2, timeout_seconds=-1.0)
    assert r_to["status"] == vra.STATUS_TIMEOUT and r_to["success"] is None
    r_to_gen = vra.register_allocation(
        m_to, [(0, 2, 0), (1, 3, 0)], 4, 2,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True),
        timeout_seconds=-1.0,
    )
    assert r_to_gen["status"] == vra.STATUS_TIMEOUT and r_to_gen["success"] is None and r_to_gen["proven_infeasible"] is False

    # WBR cross-PE OR clobbered at consumer cycle_d on pe_s (Agent G Finding 1)
    with pytest.raises(ValueError, match="write_before_read"):
        vra.register_allocation(
            {0: (0, 0, 0), 1: (0, 1, 0), 2: (1, 1, 0)},
            [(0, 2, 0)],
            2,
            1,
            connections={0: {1}, 1: {0}},
            hardware_model=vra.HardwareSpec(rw_order="write_before_read"),
        )
    # WBR + nop_preserves_or=False cross-PE OR even when pe_s idle at cycle_d
    with pytest.raises(ValueError, match="write_before_read"):
        vra.register_allocation(
            {0: (0, 0, 0), 2: (1, 1, 0)},
            [(0, 2, 0)],
            2,
            1,
            connections={0: {1}, 1: {0}},
            hardware_model=vra.HardwareSpec(rw_order="write_before_read", nop_preserves_or=False),
        )
    # Zero-length WBR interior containment (Agent G Finding 2)
    assert vra.is_overlap((1, 1), (0, 3), 4, rw_order="write_before_read") is True
    assert vra.is_overlap((0, 3), (1, 1), 4, rw_order="write_before_read") is True

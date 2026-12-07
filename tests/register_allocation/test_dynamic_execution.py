"""Tests for the independent dynamic execution simulator (RA-08)."""

from src import register_allocator_verified as vra
from tests.register_allocation.simulator import HardwareModel, simulate_allocation


def test_simulator_detects_corrupted_register_overwrite():
    # Two overlapping IR intervals [0,2) and [1,3) deliberately assigned the SAME R0
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    edges = [(0, 2, 0), (1, 3, 0)]
    bad_assignments = {
        (0, 2, 0): {"type": "IR", "pe": 0, "register": 0},
        (1, 3, 0): {"type": "IR", "pe": 0, "register": 0},
    }
    sim = simulate_allocation(
        [0, 1, 2, 3], edges, {0: set()}, 4, 1, mapping, bad_assignments
    )
    assert sim.valid_steady_state is False
    assert any(e["kind"] == "TOKEN_MISMATCH" for e in sim.errors)


def test_simulator_detects_out_of_range_and_uninitialized_reads():
    mapping = {0: (0, 0, 0), 1: (0, 1, 0)}
    edges = [(0, 1, 0)]
    res_oob = simulate_allocation(
        [0, 1], edges, {0: set()}, 2, 1, mapping,
        {(0, 1, 0): {"type": "IR", "pe": 0, "register": 1}},
    )
    assert res_oob.valid_steady_state is False
    assert res_oob.errors[0]["kind"] == "REGISTER_OUT_OF_RANGE"

    # Consumer reads R0 when producer wrote OR (-1)
    res_uninit = simulate_allocation(
        [0, 1], edges, {0: set()}, 2, 1, mapping,
        {(0, 1, 0): {"type": "IR", "pe": 0, "register": 0}},
        producer_outregs={0: -1, 1: -1},
    )
    assert res_uninit.valid_steady_state is False
    assert res_uninit.errors[0]["kind"] == "UNINITIALIZED_READ"


def test_simulator_separates_prologue_live_ins_from_steady_state():
    # Loop-carried distance=2 on II=2? Wait delta=1: 0@1 -> 1@0 with distance=1 (delta=1)
    mapping = {0: (0, 1, 0), 1: (0, 0, 0)}
    edges = [(0, 1, 1)]
    res = vra.register_allocation(mapping, edges, II=2, register_count=0)
    assert res["success"] is True
    sim = simulate_allocation([0, 1], edges, {0: set()}, 2, 0, mapping, res["assignments"])
    assert sim.valid_steady_state is True
    assert sim.steady_state_checks > 0
    assert any(ev["kind"] == "PROLOGUE_LIVE_IN" for ev in sim.prologue_events)

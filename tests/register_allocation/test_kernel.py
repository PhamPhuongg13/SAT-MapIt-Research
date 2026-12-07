"""Tests for kernel construction and iteration-convention equivalence (RA-01)."""

from src import register_allocator as learn_ra
from src import register_allocator_verified as vra


def test_kernel_construction_basic():
    mapping = {1: (0, 0, 0), 2: (0, 1, 1), 3: (1, 2, 0)}
    norm = vra.normalize_mapping(mapping, II=3, convention="reverse")
    kernel = vra.build_kernel(norm, II=3)
    assert kernel == {0: {0: 1}, 1: {0: 2}, 2: {1: 3}}
    assert learn_ra.build_kernel(mapping, 3) == kernel


def test_reverse_forward_absolute_equivalence():
    # Base times: node 0 at t=0 (PE0), node 1 at t=1 (PE0), node 2 at t=2 (PE0)
    # II = 3, H = 6:
    # reverse: t = H - (it + 1)*II + c  => it = (H - 1 - t) // II, c = (t - H) % II
    # t=0 -> it=1, c=0; t=1 -> it=1, c=1; t=2 -> it=1, c=2
    H = 6
    II = 3
    abs_map = {0: (0, 0), 1: (0, 1), 2: (0, 2)}
    rev_map = {n: (pe, (t - H) % II, (H - 1 - t) // II) for n, (pe, t) in abs_map.items()}
    fwd_map = {n: (pe, t % II, t // II) for n, (pe, t) in abs_map.items()}
    edges = [(0, 2, 0), (2, 0, 1)]  # deltas: 2-0=2, 0+3-2=1

    r_abs = vra.register_allocation(abs_map, edges, II, 1, iteration_convention="absolute")
    r_rev = vra.register_allocation(rev_map, edges, II, 1, iteration_convention="reverse")
    r_fwd = vra.register_allocation(fwd_map, edges, II, 1, iteration_convention="forward")

    assert r_abs["success"] and r_rev["success"] and r_fwd["success"]
    assert r_abs["live_ranges"] == r_rev["live_ranges"] == r_fwd["live_ranges"]
    assert r_abs["assignments"] == r_rev["assignments"] == r_fwd["assignments"]


def test_empty_dfg_succeeds_even_with_zero_registers():
    res = vra.register_allocation({}, [], II=2, register_count=0)
    assert res["success"] is True
    assert res["allocation"] == {}
    assert res["assignments"] == {}

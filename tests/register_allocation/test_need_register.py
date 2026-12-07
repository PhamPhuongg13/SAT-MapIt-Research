"""Exhaustive and boundary tests for OR preservation and need_register (RA-02)."""

import pytest

from src import register_allocator as learn_ra
from src import register_allocator_original as orig_ra
from src import register_allocator_verified as vra
from tests.register_allocation.oracles import or_preserved_unrolled


def test_need_register_exhaustive_small_ii():
    """Exhaustively compare need_register across II=1..6 and all PE occupancy masks."""
    total_cases = 0
    orig_same_cycle_exits = 0

    for II in range(1, 7):
        for cs in range(II):
            for cd in range(II):
                delta = cd - cs if cd > cs else cd - cs + II
                for mask in range(1 << II):
                    # Both producer cs and consumer cd must be occupied on PE 0
                    if not ((mask >> cs) & 1) or not ((mask >> cd) & 1):
                        continue
                    kernel = {c: {} for c in range(II)}
                    mapping = {}
                    nid = 0
                    for c in range(II):
                        if (mask >> c) & 1:
                            kernel[c][0] = nid
                            mapping[nid] = (0, c, 0)
                            nid += 1

                    # Oracle: unrolled absolute timeline check
                    expected_need = not or_preserved_unrolled(
                        mapping, 0, cs, delta, II, convention="reverse"
                    )
                    v_need = vra.need_register(kernel, 0, cs, delta, II)
                    l_need = learn_ra.need_register(kernel, 0, cs, cd, II)

                    assert v_need == expected_need
                    assert l_need == expected_need

                    if cs == cd:
                        with pytest.raises(SystemExit):
                            orig_ra.need_register(II - 1, 0, cs, cd, kernel)
                        orig_same_cycle_exits += 1
                    else:
                        o_need = orig_ra.need_register(II - 1, 0, cs, cd, kernel)
                        assert o_need == expected_need
                    total_cases += 1

    assert total_cases > 500
    assert orig_same_cycle_exits > 0


def test_need_register_self_loop_ii1_and_ii2():
    # II=1 self-loop: delta=1 -> no IR needed, valid even with R=0
    res1 = vra.register_allocation({0: (0, 0, 0)}, [(0, 0, 1)], II=1, register_count=0)
    assert res1["success"] is True
    assert res1["assignments"][(0, 0, 1)] == {"type": "OR", "pe": 0}

    # II=2 self-loop with empty cycle 1 -> OR preserved, no IR needed
    res2 = vra.register_allocation({0: (0, 0, 0)}, [(0, 0, 1)], II=2, register_count=0)
    assert res2["success"] is True
    assert res2["assignments"][(0, 0, 1)] == {"type": "OR", "pe": 0}

    # II=2 self-loop with intervening node 1 at cycle 1 -> IR needed
    res3 = vra.register_allocation({0: (0, 0, 0), 1: (0, 1, 0)}, [(0, 0, 1)], II=2, register_count=1)
    assert res3["success"] is True
    assert res3["assignments"][(0, 0, 1)] == {"type": "IR", "pe": 0, "register": 0}

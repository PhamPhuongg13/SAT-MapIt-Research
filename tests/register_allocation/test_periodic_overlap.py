"""Exhaustive and algebraic property tests for periodic overlap detection (RA-04)."""

from src import register_allocator as learn_ra
from src import register_allocator_original as orig_ra
from src import register_allocator_verified as vra
from tests.register_allocation.oracles import periodic_intervals_overlap_unfolded


def test_periodic_overlap_exhaustive_small_ii():
    """Enumerate all valid (start, length) pairs for II=1..7 and compare with unfolded oracle."""
    total_pairs = 0
    orig_fp = 0
    orig_asym = 0

    for II in range(1, 8):
        intervals = [(s, s + length) for s in range(II) for length in range(1, II + 1)]
        for a in intervals:
            for b in intervals:
                for rw in ("read_before_write", "write_before_read"):
                    oracle = periodic_intervals_overlap_unfolded(a, b, II, rw_order=rw)
                    v_res = vra.is_overlap(a, b, II, rw_order=rw)
                    assert v_res == oracle
                    if rw == "read_before_write":
                        l_res = learn_ra.is_overlap(a, b, II)
                        assert l_res == oracle
                total_pairs += 1

                # Compare with orig_ra when both lengths < II (valid in orig_ra)
                len_a = a[1] - a[0]
                len_b = b[1] - b[0]
                if len_a < II and len_b < II:
                    sa, da = a[0], a[1] % II
                    sb, db = b[0], b[1] % II
                    g1 = orig_ra.interference(0)
                    g1.add_interval(orig_ra.interval(0, sa, da, None, None, len_a))
                    g1.add_interval(orig_ra.interval(1, sb, db, None, None, len_b))
                    ra1 = orig_ra.RegisterAllocator(None, {}, {}, {}, 1, 1, 4)
                    ra1.generate_overlaps(g1)
                    o1 = len(g1.overlaps) > 0
                    ra1.interference_graphs.clear()

                    g2 = orig_ra.interference(0)
                    g2.add_interval(orig_ra.interval(0, sb, db, None, None, len_b))
                    g2.add_interval(orig_ra.interval(1, sa, da, None, None, len_a))
                    ra2 = orig_ra.RegisterAllocator(None, {}, {}, {}, 1, 1, 4)
                    ra2.generate_overlaps(g2)
                    o2 = len(g2.overlaps) > 0
                    ra2.interference_graphs.clear()

                    oracle_rbw = periodic_intervals_overlap_unfolded(a, b, II, "read_before_write")
                    if o1 != o2:
                        orig_asym += 1
                    if o1 and not oracle_rbw:
                        orig_fp += 1
                    assert not (oracle_rbw and not o1)  # no false negatives in orig_ra

    assert total_pairs > 4000
    assert orig_fp > 0
    assert orig_asym > 0


def test_periodic_overlap_algebraic_properties():
    for II in range(2, 6):
        intervals = [(s, s + l) for s in range(II) for l in range(1, II + 1)]
        for a in intervals:
            # Self-overlap for non-empty interval
            assert vra.is_overlap(a, a, II, "read_before_write") is True
            for b in intervals:
                # Symmetry
                assert vra.is_overlap(a, b, II) == vra.is_overlap(b, a, II)
                # Periodic translation invariance
                assert vra.is_overlap(a, b, II) == vra.is_overlap(
                    a, (b[0] + II, b[1] + II), II
                )
                assert vra.is_overlap(a, b, II) == vra.is_overlap(
                    a, (b[0] - II, b[1] - II), II
                )
                # Global time-shift invariance
                for shift in (1, 2):
                    sa = ((a[0] + shift) % II, (a[0] + shift) % II + (a[1] - a[0]))
                    sb = ((b[0] + shift) % II, (b[0] + shift) % II + (b[1] - b[0]))
                    assert vra.is_overlap(a, b, II) == vra.is_overlap(sa, sb, II)

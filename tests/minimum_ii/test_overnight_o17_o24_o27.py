"""Tier-0 checks for compact order, circular pressure, and UNSAT replay."""

from src.cgra_order_ra_cert_o17_o24_o27 import (
    ORDER_ENCODINGS,
    _sat,
    certify_unsat,
    circular_live_slots,
    iter_order_clauses,
    iter_pressure_clauses,
    verify_unsat_certificate,
    verify_rup_proof,
)


def test_order_encodings_preserve_sparse_domain_thresholds():
    domain = (0, 4, 11, 20)
    lits = {value: index + 1 for index, value in enumerate(domain)}
    for encoding in ORDER_ENCODINGS:
        clauses, thresholds, _ = iter_order_clauses(domain, lits, 5, encoding=encoding)
        for selected in domain:
            assumptions = [lits[selected], *[-lit for value, lit in lits.items() if value != selected]]
            assert _sat(clauses, assumptions)
            for cutoff, threshold in thresholds.items():
                expected = selected >= cutoff
                assert _sat(clauses, assumptions + [threshold if expected else -threshold])
                assert not _sat(clauses, assumptions + [-threshold if expected else threshold])


def test_circular_pressure_bounds_cover_wrap_and_boundaries():
    assert circular_live_slots(3, 7, 4) == (0, 1, 2)
    assert circular_live_slots(1, 2, 4) == ()
    assert list(iter_pressure_clauses([(1, 0, 3, 7), (2, 0, 0, 2)], 4, 0)) == [[-1, -2]]
    assert list(iter_pressure_clauses([(1, 0, 3, 7), (2, 0, 0, 2), (3, 0, 0, 2)], 4, 1)) == [
        [-1, -2, -3]
    ]


def test_pressure_clauses_only_reject_over_capacity_simultaneous_liveness():
    candidates = [(i + 1, 0, 0, 3) for i in range(3)]
    clauses = list(iter_pressure_clauses(candidates, 4, 1))
    assert clauses == [[-1, -2, -3]]
    assert list(iter_pressure_clauses([(i + 1, 0, 0, 3) for i in range(4)], 4, 2)) == [
        [-1, -2, -3, -4]
    ]


def test_unsat_assumption_certificate_replays_and_binds_formula():
    clauses = [[1], [-1, 2]]
    certificate = certify_unsat(clauses, assumptions=[-2])
    assert verify_unsat_certificate(clauses, certificate)
    assert certificate["certificate"] == "solver-replay"
    assert not verify_unsat_certificate([[1], [-1]], certificate)
    assert certify_unsat([[1]], assumptions=[1]) is None


def test_cadical_rup_proof_certifies_infeasible_ii_and_rejects_mutations():
    # Two operations each have one placement, but II=1 gives that PE one slot.
    clauses = [[1], [2], [-1, -2]]
    certificate = certify_unsat(clauses, solver_name="cadical153")
    assert certificate["certificate"] == "verified-rup"
    assert verify_unsat_certificate(clauses, certificate)
    assert verify_rup_proof(clauses, certificate["proof"])
    damaged = {**certificate, "proof": ["1 0"]}
    assert not verify_unsat_certificate(clauses, damaged)
    assert not verify_unsat_certificate([[1], [2], [-1, -3]], certificate)

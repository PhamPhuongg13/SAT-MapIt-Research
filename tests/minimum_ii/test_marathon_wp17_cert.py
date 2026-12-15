"""WP17 checks for independently verified solver UNSAT proof traces."""

from src.cgra_order_ra_cert_o17_o24_o27 import certify_unsat, verify_unsat_certificate


def _resource_slots_cnf(operation_count, ii):
    """Each operation picks one modulo-II slot; each slot runs one operation."""
    variables = {(op, slot): op * ii + slot + 1
                 for op in range(operation_count) for slot in range(ii)}
    clauses = []
    for op in range(operation_count):
        choices = [variables[op, slot] for slot in range(ii)]
        clauses.append(choices)
        clauses.extend([[-left, -right] for i, left in enumerate(choices)
                        for right in choices[i + 1:]])
    for slot in range(ii):
        lits = [variables[op, slot] for op in range(operation_count)]
        clauses.extend([[-left, -right] for i, left in enumerate(lits)
                        for right in lits[i + 1:]])
    return clauses


def test_below_res_mii_has_independently_verified_rup_proof():
    # Two operations compete for one issue slot, so II=1 is infeasible.
    clauses = _resource_slots_cnf(operation_count=2, ii=1)
    certificate = certify_unsat(clauses, solver_name="cadical153")
    assert certificate["certificate"] == "verified-rup"
    assert verify_unsat_certificate(clauses, certificate)


def test_challenge_ii_below_res_mii_proof_rejects_corruption_and_formula_change():
    # Three operations cannot be assigned to the two modulo slots at II=2.
    clauses = _resource_slots_cnf(operation_count=3, ii=2)
    certificate = certify_unsat(clauses, solver_name="cadical195")
    assert certificate["certificate"] == "verified-rup"
    assert verify_unsat_certificate(clauses, certificate)

    corrupted = {**certificate, "proof": ["1 0"]}
    assert not verify_unsat_certificate(clauses, corrupted)
    malformed = {**certificate, "proof": ["not a clause"]}
    assert not verify_unsat_certificate(clauses, malformed)
    malformed_terminator = {**certificate, "proof": ["0 1 0"]}
    assert not verify_unsat_certificate(clauses, malformed_terminator)
    altered = [*clauses, [99]]
    assert not verify_unsat_certificate(altered, certificate)

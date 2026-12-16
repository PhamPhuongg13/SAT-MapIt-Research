"""Compact order channels, necessary circular RA pressure, and UNSAT certificates."""

from collections import defaultdict
from hashlib import sha256
import json

ORDER_ENCODINGS = ("compressed", "unary", "binary")


def _sat(clauses, assumptions=()):
    """Exact fallback; shortcut: exponential on large formulas, install python-sat to scale."""
    clauses = [list(c) for c in clauses] + [[int(lit)] for lit in assumptions]

    def search(formula):
        while True:
            if any(not clause for clause in formula):
                return False
            units = [clause[0] for clause in formula if len(clause) == 1]
            if not units:
                break
            unit = units[0]
            reduced = []
            for clause in formula:
                if unit in clause:
                    continue
                reduced.append([lit for lit in clause if lit != -unit])
            formula = reduced
        if not formula:
            return True
        literal = formula[0][0]
        return search(formula + [[literal]]) or search(formula + [[-literal]])

    return search(clauses)


def iter_order_clauses(domain, literals, next_var, *, encoding="compressed"):
    """Encode selected sparse-domain values and return threshold literals.

    ``literals[value]`` is the placement literal for that value; callers provide
    the usual exactly-one constraint. Returned thresholds mean value >= cutoff.
    """
    domain = tuple(sorted(domain))
    if encoding not in ORDER_ENCODINGS:
        raise ValueError(f"unknown order encoding: {encoding}")
    if not domain or set(domain) != set(literals):
        raise ValueError("domain and literal keys must be the same non-empty set")
    cuts = domain[1:]
    if encoding == "binary":
        width = (len(domain) - 1).bit_length()
        bits = list(range(next_var, next_var + width))
        next_var += width
        clauses = []
        for rank, value in enumerate(domain):
            clauses.extend([[-literals[value], bit if rank & (1 << i) else -bit]
                            for i, bit in enumerate(bits)])
        # Unused binary codes are excluded.
        for rank in range(len(domain), 1 << width):
            clauses.append([bit if not rank & (1 << i) else -bit for i, bit in enumerate(bits)])
        thresholds = {}
        for j, cutoff in enumerate(cuts, 1):
            threshold = next_var
            next_var += 1
            thresholds[cutoff] = threshold
            for rank, value in enumerate(domain):
                if rank >= j:
                    clauses.append([-literals[value], threshold])
                else:
                    # Selected lower ranks force threshold false.
                    clauses.append([-literals[value], -threshold])
            clauses.append([-threshold, *[literals[v] for v in domain[j:]]])
        return clauses, thresholds, next_var

    thresholds = {}
    clauses = []
    if encoding == "compressed":
        cuts = domain[1:]
    else:
        # One threshold per integer boundary, including empty sparse intervals.
        cuts = range(domain[0] + 1, domain[-1] + 1)
    for cutoff in cuts:
        thresholds[cutoff] = next_var
        next_var += 1
    ordered = sorted(thresholds)
    for lower, higher in zip(ordered, ordered[1:]):
        clauses.append([-thresholds[higher], thresholds[lower]])
    for value in domain:
        for cutoff, threshold in thresholds.items():
            clauses.append([-literals[value], threshold if value >= cutoff else -threshold])
    return clauses, thresholds, next_var


def circular_live_slots(start, end, ii):
    """Return strict intermediate modulo-II slots for an unfolded [start,end) range."""
    if ii < 1 or end < start:
        raise ValueError("invalid II or live range")
    return tuple((start + step) % ii for step in range(1, end - start))


def iter_pressure_clauses(candidates, ii, register_count):
    """Necessary at-most-(R+1) live-value bounds at each circular cycle.

    Candidate entries are ``(placement_literal, pe, start, end)``. A live value
    occupies one of R registers or the implicit IR at each strict interior slot.
    """
    if ii < 1 or register_count < 0:
        raise ValueError("II must be positive and register_count non-negative")
    active = defaultdict(list)
    for lit, pe, start, end in candidates:
        for cycle in circular_live_slots(start, end, ii):
            active[pe, cycle].append(lit)
    capacity = register_count + 1
    emitted = set()
    for literals in active.values():
        # Each (capacity+1)-subset is forbidden. This is a necessary clique bound.
        from itertools import combinations
        for subset in combinations(sorted(set(literals)), capacity + 1):
            clause = tuple(-lit for lit in subset)
            if clause not in emitted:
                emitted.add(clause)
                yield list(clause)


def formula_digest(clauses, assumptions=()):
    """Stable SHA-256 over a canonical clause sequence and query assumptions."""
    payload = json.dumps({"clauses": [list(map(int, c)) for c in clauses],
                          "assumptions": list(map(int, assumptions))},
                         separators=(",", ":"), sort_keys=True).encode()
    return sha256(payload).hexdigest()


def verify_rup_proof(clauses, proof):
    """Independently check a DRUP/RUP trace, including its final empty clause."""
    formula = {tuple(map(int, clause)) for clause in clauses}

    def unit_conflict(units=()):
        assignment = {}
        pending = list(units)
        while True:
            for clause in formula:
                if any(assignment.get(abs(lit)) == (lit > 0) for lit in clause):
                    continue
                remaining = [lit for lit in clause if abs(lit) not in assignment]
                if not remaining:
                    return True
                if len(remaining) == 1:
                    pending.append(remaining[0])
            if not pending:
                return False
            lit = pending.pop()
            value = lit > 0
            if abs(lit) in assignment:
                if assignment[abs(lit)] != value:
                    return True
            else:
                assignment[abs(lit)] = value

    empty_added = False
    for raw in proof:
        try:
            line = raw.split() if isinstance(raw, str) else list(raw)
        except (TypeError, ValueError):
            return False
        if not line:
            continue
        deletion = line[0] == "d"
        if deletion:
            line = line[1:]
        try:
            values = [int(lit) for lit in line]
        except (TypeError, ValueError):
            return False
        if not values or values[-1] != 0 or 0 in values[:-1]:
            return False
        clause = tuple(values[:-1])
        if deletion:
            formula.discard(clause)
            continue
        # A RUP addition is implied when negating every literal unit-propagates a conflict.
        if len(set(clause)) != len(clause) and any(-lit in clause for lit in clause):
            formula.add(clause)
        elif unit_conflict(-lit for lit in clause):
            formula.add(clause)
        else:
            return False
        empty_added |= not clause
    return empty_added


def certify_unsat(clauses, assumptions=(), *, solver_name="g3"):
    """Return a checked CaDiCaL RUP trace, a solver replay, or None if SAT."""
    clauses = [list(map(int, clause)) for clause in clauses]
    assumptions = list(map(int, assumptions))
    query = clauses + [[lit] for lit in assumptions]
    try:
        from pysat.solvers import Solver
        proof_enabled = solver_name.lower() in ("cd15", "cd153", "cadical153", "cd19", "cd195", "cadical195")
        with Solver(name=solver_name, bootstrap_with=query, **({"with_proof": True} if proof_enabled else {})) as solver:
            solved = solver.solve(assumptions=assumptions)
            if solved is None:
                return None
            unsat = solved is False
            proof = solver.get_proof() if unsat and proof_enabled else None
    except ImportError:
        solver_name, unsat, proof = "python-dpll", not _sat(clauses, assumptions), None
    if not unsat:
        return None
    if proof and verify_rup_proof(query, proof):
        return {"status": "UNSAT", "solver": solver_name, "assumptions": assumptions,
                "formula_sha256": formula_digest(clauses, assumptions),
                "certificate": "verified-rup", "proof": proof}
    return {"status": "UNSAT", "solver": solver_name, "assumptions": assumptions,
            "formula_sha256": formula_digest(clauses, assumptions),
            "certificate": "solver-replay"}


def verify_unsat_certificate(clauses, certificate):
    """Replay a certificate against the supplied formula and exact assumptions."""
    if not certificate or certificate.get("status") != "UNSAT":
        return False
    assumptions = certificate.get("assumptions", [])
    if formula_digest(clauses, assumptions) != certificate.get("formula_sha256"):
        return False
    if certificate.get("certificate") == "verified-rup":
        return verify_rup_proof([*clauses, *[[lit] for lit in assumptions]], certificate.get("proof", []))
    if certificate.get("certificate") != "solver-replay":
        return False
    if certificate["solver"] == "python-dpll":
        return not _sat(clauses, assumptions)
    try:
        from pysat.solvers import Solver
    except ImportError:
        return not _sat(clauses, assumptions)
    with Solver(name=certificate["solver"], bootstrap_with=clauses) as solver:
        return not solver.solve(assumptions=assumptions)

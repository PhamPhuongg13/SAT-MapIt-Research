"""Adversarial checks for minimum-II certification and unresolved outcomes."""

from src import cgra_exact_search_marathon as exact
from src import cgra_min_ii_verified as verified
from src import cgra_order_ra_cert_o17_o24_o27 as cert
from src import cgra_portfolio_marathon as portfolio
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE, STATUS_UNKNOWN,
)


def test_lower_bound_includes_resource_and_recurrence_bounds():
    assert verified.compute_mii(["a", "b", "c"], [], 2) == 2
    assert verified.compute_mii(["a"], [("a", "a", 1)], 3) == 1
    assert verified.compute_mii(["a", "b"], [("a", "b", 0), ("b", "a", 1)], 4) == 2


def test_core_search_does_not_advance_after_unknown(monkeypatch):
    fixed_calls = []

    def fixed(*args, **kwargs):
        fixed_calls.append(args[3])
        return {"status": STATUS_UNKNOWN, "mappings_tested": 0, "mappings_blocked": 0,
                "sat_time_seconds": 0, "ra_time_seconds": 0, "mapping": None,
                "folded_mapping": None, "register_allocation": None,
                "failure_reason": "injected unknown"}

    monkeypatch.setattr(verified, "solve_fixed_ii_with_ra", fixed)
    result = verified.solve_minimum_ii(["a"], [], {0: set()}, 0, max_II=3)
    assert fixed_calls == [1]
    assert result["status"] == STATUS_UNKNOWN
    assert result["minimum_ii"] is None


def test_certificate_does_not_promote_solver_unknown_to_unsat(monkeypatch):
    class UnknownSolver:
        def __init__(self, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def solve(self, **kwargs): return None

    monkeypatch.setattr("pysat.solvers.Solver", UnknownSolver)
    assert cert.certify_unsat([[1]], solver_name="g3") is None


def test_temporal_master_unknown_is_unresolved(monkeypatch):
    class UnknownSolver:
        def __init__(self, *args, **kwargs): pass
        def add_clause(self, clause): pass
        def solve(self): return None
        def delete(self): pass

    monkeypatch.setattr(exact, "Solver", UnknownSolver)
    result = exact.solve_exact_temporal_min_ii(
        ["a"], [], {0: set()}, min_ii=1, max_ii=1, use_hall_check=False,
    )
    assert result["status"] == STATUS_UNKNOWN
    assert result["minimum_ii"] is None
    assert result["unresolved_ii"] == 1


def test_temporal_spatial_unknown_is_unresolved(monkeypatch):
    class SequencedSolver:
        created = 0

        def __init__(self, *args, **kwargs):
            self.index = SequencedSolver.created
            SequencedSolver.created += 1

        def __enter__(self): return self
        def __exit__(self, *args): pass
        def add_clause(self, clause): pass
        def solve(self): return True if self.index == 0 else None
        def get_model(self): return [1]
        def delete(self): pass

    monkeypatch.setattr(exact, "Solver", SequencedSolver)
    result = exact.solve_exact_temporal_min_ii(
        ["a"], [], {0: set()}, min_ii=1, max_ii=1, use_hall_check=False,
    )
    assert result["status"] == STATUS_UNKNOWN
    assert result["minimum_ii"] is None
    assert result["reason"] == "SPATIAL_SOLVER_UNKNOWN"


def test_portfolio_falls_back_after_unresolved_temporal_search(monkeypatch):
    monkeypatch.setattr(portfolio, "solve_exact_temporal_min_ii", lambda *a, **k: {
        "status": STATUS_UNKNOWN, "minimum_ii": None, "unresolved_ii": 2,
    })
    expected = {"status": STATUS_PROVEN_FEASIBLE, "minimum_ii": 3, "mapping": {}}
    monkeypatch.setattr(portfolio, "solve_o6_progressive_min_ii", lambda *a, **k: expected.copy())
    result = portfolio.solve_portfolio_min_ii(["a"], [], {0: set()}, min_ii=1, max_ii=3)
    assert result["minimum_ii"] == 3
    assert result["portfolio_trace"]["phase"] == "fallback"


def test_o6_progressive_search_limit_is_not_a_minimum(monkeypatch):
    from src import cgra_o6_progressive as progressive

    # A bounded range below its computed lower bound carries no feasible witness.
    monkeypatch.setattr(progressive, "compute_mii", lambda *a: 3)
    monkeypatch.setattr(progressive, "certified_lower_bound", lambda *a: (3, {}))
    result = progressive.solve_o6_progressive_min_ii(["a"], [], {0: set()}, max_ii=2)
    assert result["status"] == progressive.SEARCH_LIMIT_REACHED
    assert result["minimum_ii"] is None

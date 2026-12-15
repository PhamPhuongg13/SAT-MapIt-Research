from pathlib import Path
from runpy import run_path

import pytest
from pysat.solvers import Solver


@pytest.mark.parametrize("mode", ["hybrid", "pairwise"])
def test_ablation_keeps_auxiliaries_above_sparse_primary_ids(mode):
    script = (
        Path(__file__).resolve().parents[2]
        / "docs/stage6/20261214t180608z/scripts/run_focused_ablation.py"
    )
    ablation = run_path(str(script))
    primary_ids = [1, 8, 15, 20, 30, 40, 50]
    placements = {"a": primary_ids}
    var_info = {lit: ("a", pe, 0, 0) for pe, lit in enumerate(primary_ids)}
    links = {pe: set() for pe in range(len(primary_ids))}

    clauses = list(ablation["_iter_domain_ablation_clauses"](
        placements, var_info, (), links, 1, mode,
    ))
    used_ids = {abs(lit) for clause in clauses for lit in clause}
    expected_aux = set(range(51, 57)) if mode == "hybrid" else set()
    assert used_ids - var_info.keys() == expected_aux
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        for literal in primary_ids:
            assert solver.solve(assumptions=[literal])
        assert not solver.solve(assumptions=primary_ids[:2])
        assert not solver.solve(assumptions=[-lit for lit in primary_ids])

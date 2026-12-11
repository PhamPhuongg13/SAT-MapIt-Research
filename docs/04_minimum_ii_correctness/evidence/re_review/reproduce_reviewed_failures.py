"""Run from the reviewed checkout with that checkout on PYTHONPATH."""

import traceback

from src.cgra_min_ii_verified import solve_minimum_ii


def reproduce():
    D = 2**63
    cases = [
        (range(1005), [(i, i + 1, 0) for i in range(1004)],
         {i: {i + 1} if i < 1004 else set() for i in range(1005)}, RecursionError),
        (range(2), [(0, 1, D)], {0: {1}, 1: set()}, OverflowError),
    ]
    for nodes, edges, links, expected in cases:
        try:
            solve_minimum_ii(nodes, edges, links, 0, max_II=1)
        except expected:
            traceback.print_exc(limit=8)
        else:
            raise AssertionError(f"Expected {expected.__name__}")


if __name__ == "__main__":
    reproduce()

"""Direction H experiments: exact twin-order encodings and quotient limits.

The pairwise encoding is deliberately exposed as an ablation of Direction F.
It is exact because C1 chooses one coordinate per node and twin permutations
preserve the full instance; it trades ladder auxiliaries for quadratic clauses.
"""

from src.cgra_symmetry_breaking import detect_structural_twin_groups


def encoding_cost(k, m, encoding):
    """Return exact twin-only CNF counts for k twins over m shared coordinates."""
    if k < 2 or m < k:
        raise ValueError("require k >= 2 and m >= k")
    if encoding == "ladder":
        aux = sum(m - k + i + 1 for i in range(k - 1))
        # Prefix/suffix impossible positions, implications, monotonicity, links.
        clauses = (k - 1) ** 2 + sum(
            3 * (m - k + i + 1) + m - k - 1 for i in range(k - 1)
        )
    elif encoding == "pairwise":
        aux = 0
        clauses = (k - 1) * m * (m + 1) // 2
    else:
        raise ValueError("encoding must be ladder or pairwise")
    return {"primary_vars": k * m, "auxiliary_vars": aux,
            "clauses": clauses, "literal_occurrences": 2 * clauses}


def exact_twin_groups(nodes, edges):
    """Expose the existing exact structural-twin detector for experiments."""
    return detect_structural_twin_groups(nodes, edges)


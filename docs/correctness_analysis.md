# Correctness Analysis

This document records two potential issues under investigation in the reproduced encoding. Both are **research hypotheses**. Neither has been confirmed as a defect in the official SAT-MapIt implementation.

## Issue 1 — Equation (6): Temporal Ordering

The condition as transcribed from the paper is:

$$
it_s \neq it_d
$$

A proposed correction for ordinary dependencies is:

$$
it_s = it_d + 1
$$

This proposal is a hypothesis for analysis, not a confirmed correction. It must be checked against the paper’s variable conventions, timing semantics, and counterexamples.

## Issue 2 — Equation (17): Cyclic Data Preservation

The original condition under review is:

$$
c_s < c_k < c_d
$$

A proposed cyclic-distance formulation is:

$$
D = (c_d - c_s + II) \bmod II
$$

$$
D_k = (c_k - c_s + II) \bmod II
$$

$$
V' = \{z_k \in L : p_k = p_s,\ 0 < D_k < D\}
$$

If $D = 0$, use $D = II$, under the assumption that the dependency has been checked for timing and has a wait of between 1 and $II$ cycles.

This proposal is also a research hypothesis, not a confirmed correction to the official SAT-MapIt implementation. Its assumptions and behavior at cycle boundaries require further analysis and counterexamples.

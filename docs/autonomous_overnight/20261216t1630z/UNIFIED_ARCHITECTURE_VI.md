# NIGHT-WP07 unified exact pipeline

`solve_night_unified_min_ii` composes the merged WP06/WP07 certified and exact components. It begins at the maximum of the requested minimum II, C2's certified temporal/topology/local-capacity bound, and B's certified fanout bound. B's pure-star constructor runs only when its edge-set shape check proves the graph is a pure star.

At each remaining II, B3-P receives a bounded constructive attempt with temporal closure enabled. A B3-P miss or timeout is `UNKNOWN`; it never advances the II. If maximum graph fanout exceeds maximum PE out-degree, the selective B2 filter may run before O6. O6 then searches the same II exactly. The `o6_b3p_a2` alternative tries A2 at that II and retains O6 as a same-II exact fallback. Only exact exhaustion advances to the next II.

The official runner exposes `o6_b3p`, `o6_b3p_b2`, `o6_b3p_a2`, and `night_unified`. `o6_b3p` omits B2; `o6_b3p_b2` enables the selective filter; `night_unified` enables B2 and O6; the A2 variant uses A2 then O6. Successful B3-P results are normalized to the runner's absolute-time and folded witness format and reallocated after normalization when A1 is active.

Trace fields record certified starts, star decisions, and per-II constructive/fallback statuses. The solver makes no completeness claim from constructive failure.

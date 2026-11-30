
from pysat.solvers import Solver


# =====================================================
# 1. SAT ENCODING UTILITIES
# =====================================================

def AMO_sequential_counter(x, start_var):
    clauses = []
    n = len(x)

    if n <= 1:
        return clauses

    s = list(range(start_var, start_var + n - 1))

    clauses.append([-x[0], s[0]])

    for i in range(1, n - 1):
        clauses.append([-x[i], s[i]])
        clauses.append([-s[i - 1], s[i]])
        clauses.append([-s[i - 1], -x[i]])

    clauses.append([-s[-1], -x[-1]])

    return clauses


def exactly_one(x, next_var):
    clauses = [x[:]]

    if len(x) >= 2:
        clauses += AMO_sequential_counter(x, next_var)
        next_var += len(x) - 1

    return clauses, next_var


def encode_conjunction(literals, next_var):
    clauses = []

    aux = next_var
    next_var += 1

    # aux => AND(literals)
    for x in literals:
        clauses.append([-aux, x])

    # AND(literals) => aux
    clauses.append(
        [aux] + [-x for x in literals]
    )

    return aux, clauses, next_var


# =====================================================
# 2. MOBILITY SCHEDULE
# =====================================================

def build_ASAP_ALAP(nodes, edges, latency, T):
    g = {u: [] for u in nodes}

    for u, v, d in edges:
        if d == 0:
            g[u].append(v)

    visited = {u: 0 for u in nodes}
    topo = []

    def dfs(u):
        visited[u] = 1

        for v in g[u]:
            if visited[v] == 0:
                dfs(v)
            elif visited[v] == 1:
                raise ValueError("Cycle detected")

        visited[u] = 2
        topo.append(u)

    for u in nodes:
        if visited[u] == 0:
            dfs(u)

    topo.reverse()

    # ASAP: duyệt topo xuôi
    ASAP = {u: 0 for u in nodes}

    for u in topo:
        for v in g[u]:
            ASAP[v] = max(
                ASAP[v],
                ASAP[u] + latency[u]
            )

    # ALAP: duyệt topo ngược
    ALAP = {u: T - latency[u] for u in nodes}

    for u in reversed(topo):
        for v in g[u]:
            ALAP[u] = min(
                ALAP[u],
                ALAP[v] - latency[u]
            )

    return ASAP, ALAP


def build_MS(nodes, ASAP, ALAP):
    MS = {}
    H = 0

    for u in nodes:
        MS[u] = []

        H = max(H, ALAP[u] + 1)

        for t in range(ASAP[u], ALAP[u] + 1):
            MS[u].append(t)

    return MS, H


def build_KMS(MS, II, H):
    KMS = {}

    for u in MS:
        KMS[u] = []

        for t in MS[u]:
            cycle = (t - H) % II
            iteration = (H - 1 - t) // II

            KMS[u].append((cycle, iteration))

    return KMS


# =====================================================
# 3. SAT VARIABLES
# =====================================================

def build_var_info(nodes, edges, latency,
                   connections, II, T):

    ASAP, ALAP = build_ASAP_ALAP(
        nodes, edges, latency, T
    )

    MS, H = build_MS(nodes, ASAP, ALAP)

    KMS = build_KMS(MS, II, H)

    print("ASAP:", ASAP)
    print("ALAP:", ALAP)
    print("MS:", MS)
    print("KMS:", KMS)

    var_info = {}
    next_var = 1

    for u in nodes:
        for pe in connections:
            for cycle, iteration in KMS[u]:

                var_info[next_var] = (
                    u, pe, cycle, iteration
                )

                next_var += 1

    return var_info


def build_L(var_info, nodes):
    L = {node: [] for node in nodes}

    for var, (node, pe, cycle, iteration) in var_info.items():
        L[node].append(var)

    return L


# =====================================================
# 4. C1 - EXACTLY-ONE CONSTRAINT
# =====================================================

def encode_C1(L, next_var):
    clauses = []

    for variables in L.values():

        new_clauses, next_var = exactly_one(
            variables, next_var
        )

        clauses += new_clauses

    return clauses, next_var


# =====================================================
# 5. C2 - RESOURCE CONSTRAINT
# =====================================================

def encode_C2(L, var_info, II, nodes):
    clauses = []

    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):

            u = nodes[i]
            v = nodes[j]

            for var1 in L[u]:
                _, pe1, cycle1, _ = var_info[var1]

                for var2 in L[v]:
                    _, pe2, cycle2, _ = var_info[var2]

                    if pe1 == pe2 and cycle1 == cycle2:
                        clauses.append([-var1, -var2])

    return clauses


# =====================================================
# 6. C3 - DEPENDENCY CONSTRAINT
# =====================================================


# -----------------------------------------------------
# 6.1. Timing
# -----------------------------------------------------

def is_timing_valid(var1, var2, var_info, d):
    _, _, cs, its = var_info[var1]
    _, _, cd, itd = var_info[var2]

    if abs(its - itd) > 1:
        return False

    # Ordinary dependency - Eq. (6)
    if d == 0:
        return (
            (cd <= cs and its == itd + 1)
            or
            (cd > cs and its == itd)
        )

    # Back dependency - Eq. (18)
    elif d == 1:
        return (
            (cd <= cs and its == itd)
            or
            (cd > cs and its > itd)
        )

    else:
        raise NotImplementedError("Unsupported distance")

def build_candidate_pairs(edge, L, var_info):
    candidate_pairs = []

    source, destination, distance = edge

    for x in L[source]:
        for y in L[destination]:
            if is_timing_valid(x, y, var_info, distance):
                candidate_pairs.append((x, y))

    return candidate_pairs


# -----------------------------------------------------
# 6.2. Connectivity
# -----------------------------------------------------

def neighborhood_function(var1, var2, var_info, connections):
    _, pes, _, _ = var_info[var1]
    _, ped, _, _ = var_info[var2]

    if ped in connections[pes]:
        if pes != ped:
            return 2
        else:
            return 1
    else:
        return 0


def build_A(candidate_pairs, var_info, connections):

    A = []

    for x, y in candidate_pairs:
        if neighborhood_function(x, y, var_info, connections) > 0:
            A.append((x, y))

    return A

def build_B(candidate_pairs, var_info, connections):

    B = []

    for x, y in candidate_pairs:
        if neighborhood_function(x, y, var_info, connections) == 1:
            B.append((x, y))

    return B


# -----------------------------------------------------
# 6.3. Data Preservation
# -----------------------------------------------------

def calculate_distance(var1, var2, var_info, II):
    _, _, cs, _ = var_info[var1]
    _, _, cd, _ = var_info[var2]
    return (cd - cs + II) % II

def build_V(var1, var2, var_info, II):
    _, pes, cs, _ = var_info[var1]
    _, _, cd, _ = var_info[var2]

    # Walk forward from the source cycle, including wrap-around.
    # A zero cycle distance represents one full II only for candidates
    # whose true execution delay is between 1 and II cycles.
    D = (cd - cs) % II
    if D == 0:
        D = II

    V = []

    for zk in var_info:
        _, pek, ck, _ = var_info[zk]
        Dk = (ck - cs) % II

        if pek == pes and Dk != 0 and Dk < D:
            V.append(zk)

    return V


# -----------------------------------------------------
# 6.4. Gamma
# -----------------------------------------------------

def encode_gamma(A, var_info, II, next_var):
    clauses = []
    gamma_terms = []

    for x, y in A:

        distance = calculate_distance(x, y, var_info, II)

        if distance == 1:
            aux, new_clauses, next_var = encode_conjunction([x, y], next_var)

            gamma_terms.append(aux)
            clauses += new_clauses

    return gamma_terms, clauses, next_var


# -----------------------------------------------------
# 6.5. Zeta
# -----------------------------------------------------

def encode_zeta1(B, var_info, II, next_var):
    clauses = []
    zeta_terms = []

    for x, y in B:

        distance = calculate_distance(x, y, var_info, II)

        if distance != 1:
            aux, new_clauses, next_var = encode_conjunction([x, y], next_var)

            zeta_terms.append(aux)
            clauses += new_clauses

    return zeta_terms, clauses, next_var


def encode_zeta2(A, var_info, II, next_var):
    clauses = []
    zeta_terms = []

    for x, y in A:

        distance = calculate_distance(x, y, var_info, II)

        if distance != 1:

            V = build_V(x, y, var_info, II)
            literals = [x, y]

            for zk in V:
                literals.append(-zk)

            aux, new_clauses, next_var = encode_conjunction(literals, next_var)

            zeta_terms.append(aux)
            clauses += new_clauses

    return zeta_terms, clauses, next_var


# -----------------------------------------------------
# 6.6. Encode one DFG dependency
# -----------------------------------------------------

def encode_edge_dependency(edge, L, var_info, connections, II, next_var):
    clauses = []

    candidate_pairs = build_candidate_pairs(edge, L, var_info) #timing
    A = build_A(candidate_pairs, var_info, connections) #connectivity
    B = build_B(candidate_pairs, var_info, connections) #connectivity

    #Data preservation

    gamma_terms, new_clauses, next_var = encode_gamma(A, var_info, II, next_var)
    clauses += new_clauses

    zeta1_terms, new_clauses, next_var = encode_zeta1(B, var_info, II, next_var)
    clauses += new_clauses

    zeta2_terms, new_clauses, next_var = encode_zeta2(A, var_info, II, next_var)
    clauses += new_clauses

    literals = []
    for x in gamma_terms:
        literals.append(x)
    for x in zeta1_terms:
        literals.append(x)
    for x in zeta2_terms:
        literals.append(x)

    clauses.append(literals)

    return clauses, next_var

# -----------------------------------------------------
# 6.7. Encode all DFG dependencies
# -----------------------------------------------------

def encode_C3(L, var_info, edges, connections, II, next_var):
    clauses = []

    for edge in edges:
        new_clauses, next_var = encode_edge_dependency(edge, L, var_info, connections, II, next_var)

        clauses += new_clauses

    return clauses, next_var

# =====================================================
# 7. SAT SOLVER
# =====================================================

def solve_mapping(clauses, var_info):

    with Solver(name="glucose3", bootstrap_with=clauses) as solver:

        if not solver.solve():
            print("\nUNSAT - Current constraints are unsatisfiable.")
            return None

        print("\nSAT - Current constraints are satisfiable.")

        model = solver.get_model()

        selected_vars = [
            v for v in model
            if v > 0 and v in var_info
        ]

        mapping = {}

        for v in sorted(selected_vars):
            node, pe, cycle, iteration = var_info[v]

            mapping[node] = (
                pe, cycle, iteration
            )

        return mapping


# =====================================================
# 8. MAIN
# =====================================================

if __name__ == "__main__":

    # -------------------------------------------------
    # Input
    # -------------------------------------------------

    II = 3
    T = 4

    nodes = ["a", "b", "c", "d", "e", "f"]

    # (source, destination, iteration distance)
    edges = [
        ("a", "c", 0),
        ("b", "c", 0),
        ("b", "d", 0),
        ("c", "e", 0),
        ("d", "e", 0),
        ("e", "f", 0)
    ]

    latency = {u: 1 for u in nodes}

    connections = {
        0: {0, 1},
        1: {0, 1, 2},
        2: {1, 2}
    }

    # -------------------------------------------------
    # Generate SAT variables
    # -------------------------------------------------

    var_info = build_var_info(
        nodes, edges, latency,
        connections, II, T
    )

    L = build_L(var_info, nodes)

    next_var = max(var_info, default=0) + 1
    # -------------------------------------------------
    # C1: Exactly-One
    # -------------------------------------------------

    clauses_C1, next_var = encode_C1(L, next_var)

    # -------------------------------------------------
    # C2: Resource
    # -------------------------------------------------

    clauses_C2 = encode_C2(L, var_info, II, nodes)

    # -------------------------------------------------
    # C3: Dependency
    # -------------------------------------------------

    clauses_C3, next_var = encode_C3(L, var_info, edges, connections, II, next_var)

    # -------------------------------------------------
    # Combine CNF
    # -------------------------------------------------

    clauses = (clauses_C1 + clauses_C2 + clauses_C3)

    for edge in edges:
        pairs = build_candidate_pairs(edge, L, var_info)

        print(
            "Edge:", edge,
            "| Candidate pairs:", len(pairs)
        )

    print("Empty clauses:", clauses.count([]))

    # -------------------------------------------------
    # Debug information
    # -------------------------------------------------

    print("\nL:", L)
    print("Mapping variables:", len(var_info))
    print("C1 clauses:", len(clauses_C1))
    print("C2 clauses:", len(clauses_C2))
    print("C3 clauses:", len(clauses_C3))
    print("Total clauses:", len(clauses))
    print("Next variable:", next_var)

    # -------------------------------------------------
    # Solve
    # -------------------------------------------------

    mapping = solve_mapping(clauses, var_info)

    if mapping is not None:

        print("\nPartial mapping result:")

        for node, (pe, cycle, iteration) in mapping.items():

            print(
                f"Node {node} -> "
                f"PE {pe}, "
                f"Cycle {cycle}, "
                f"Iteration {iteration}"
            )

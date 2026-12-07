
# ==================================================
# Register Allocation
# ==================================================


# 1. Convert mapping to kernel
def build_kernel(mapping, II):

    kernel = {c: {} for c in range(II)}

    for node, (pe, cycle, _) in mapping.items():
        kernel[cycle][pe] = node

    return kernel


# 2. Determine whether a dependency needs IR
def need_register(kernel, p, time_s, time_d, II):

    if time_d > time_s:
        delta = time_d - time_s
    else:
        delta = time_d - time_s + II

    if delta == 1:
        return False

    for k in range(1, delta):
        cycle = (time_s + k) % II

        if p in kernel[cycle]:
            return True

    return False


# 3. Build live ranges for each PE
def build_live_ranges(mapping, edges, kernel, II):

    live_ranges = {}

    for u, v, distance in edges:

        pe_s, cycle_s, it_s = mapping[u]
        pe_d, cycle_d, it_d = mapping[v]

        if pe_s != pe_d:
            continue

        if not need_register(kernel, pe_s, cycle_s, cycle_d, II):
            continue

        delta = (it_s - it_d + distance) * II + cycle_d - cycle_s

        if not 1 <= delta <= II:
            raise ValueError("Invalid dependency delay")

        start = cycle_s
        end = start + delta

        if pe_s not in live_ranges:
            live_ranges[pe_s] = {}

        if u not in live_ranges[pe_s]:
            live_ranges[pe_s][u] = (start, end)
        else:
            old_start, old_end = live_ranges[pe_s][u]
            live_ranges[pe_s][u] = (old_start, max(old_end, end))

    return live_ranges


# 4. Check whether two live ranges overlap
def is_overlap(a, b, II):

    start_a, end_a = a
    start_b, end_b = b

    for shift in (-II, 0, II):

        shifted_start = start_b + shift
        shifted_end = end_b + shift

        if start_a < shifted_end and shifted_start < end_a:
            return True

    return False


# 5. Build interference graph for each PE
def build_interference_graph(live_ranges, II):

    graphs = {}

    for pe, ranges in live_ranges.items():

        graph = {node: set() for node in ranges}
        nodes = list(ranges.keys())

        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):

                u = nodes[i]
                v = nodes[j]

                if is_overlap(ranges[u], ranges[v], II):
                    graph[u].add(v)
                    graph[v].add(u)

        graphs[pe] = graph

    return graphs


# 6. Graph coloring using backtracking
def allocate_registers(graph, register_count):

    allocation = {}

    nodes = sorted(
        graph,
        key=lambda node: len(graph[node]),
        reverse=True
    )

    def color(index):

        if index == len(nodes):
            return True

        node = nodes[index]

        used = {
            allocation[neighbor]
            for neighbor in graph[node]
            if neighbor in allocation
        }

        for reg in range(register_count):

            if reg in used:
                continue

            allocation[node] = reg

            if color(index + 1):
                return True

            del allocation[node]

        return False

    if color(0):
        return allocation

    return None


# 7. Assign registers to dependencies
def assign_registers(mapping, edges, allocation, kernel, II):

    assignments = {}

    for u, v, distance in edges:

        pe_s, cycle_s, _ = mapping[u]
        pe_d, cycle_d, _ = mapping[v]

        if pe_s != pe_d:

            assignments[(u, v, distance)] = {
                "type": "OR",
                "pe": pe_s
            }

        elif need_register(kernel, pe_s, cycle_s, cycle_d, II):

            assignments[(u, v, distance)] = {
                "type": "IR",
                "pe": pe_s,
                "register": allocation[pe_s][u]
            }

        else:

            assignments[(u, v, distance)] = {
                "type": "OR",
                "pe": pe_s
            }

    return assignments


# 8. Main register allocation pipeline
def register_allocation(mapping, edges, II, register_count):

    if II <= 0 or register_count < 0:
        raise ValueError("Invalid II or register count")

    kernel = build_kernel(mapping, II)

    live_ranges = build_live_ranges(mapping, edges, kernel, II)

    graphs = build_interference_graph(live_ranges, II)

    allocation = {}

    for pe, graph in graphs.items():

        result = allocate_registers(graph, register_count)

        if result is None:
            return {
                "success": False,
                "failed_pe": pe,
                "live_ranges": live_ranges,
                "graphs": graphs
            }

        allocation[pe] = result

    assignments = assign_registers(
        mapping, edges, allocation, kernel, II
    )

    return {
        "success": True,
        "kernel": kernel,
        "live_ranges": live_ranges,
        "graphs": graphs,
        "allocation": allocation,
        "assignments": assignments
    }


# ==================================================
# Test example
# ==================================================

if __name__ == "__main__":

    II = 4
    register_count = 2

    mapping = {
        1: (0, 0, 0),
        2: (0, 1, 0),
        3: (0, 3, 0),
        4: (1, 2, 0)
    }

    edges = [
        (1, 3, 0)
    ]

    result = register_allocation(
        mapping, edges, II, register_count
    )

    for key, value in result.items():
        print(f"{key}: {value}")

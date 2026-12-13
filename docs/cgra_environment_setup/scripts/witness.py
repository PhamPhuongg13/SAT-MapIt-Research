"""Independent checks for the pinned fixture formats and emitted witnesses."""

from collections import Counter
import json
import re

from provenance import graph


class InvalidWitness(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise InvalidWitness(message)


def coverage(ids, expected):
    need(len(ids) == len(set(ids)), "duplicate nodes")
    need(set(ids) == expected, "missing or unexpected nodes")


def hops(left, right, rows, cols):
    x1, y1 = divmod(left, cols)
    x2, y2 = divmod(right, cols)
    dx, dy = abs(x1 - x2), abs(y1 - y2)
    return min(dx, rows - dx) + min(dy, cols - dy)


def placement(ii, slots, nodes, edges, config, ramp=False):
    rows, cols = config["rows"], config["cols"]
    need(type(ii) is int and ii > 0, "invalid II")
    coverage([n for n, _, _, _ in slots], nodes)
    placement_by_node = {}
    occupied = set()
    for n, pe, cycle, time in slots:
        need(all(type(v) is int for v in (n, pe, cycle, time)), "noninteger placement")
        need(0 <= pe < rows * cols and 0 <= cycle < ii and time >= 0 and time % ii == cycle,
             "out-of-range PE/time or inconsistent II")
        need((pe, cycle) not in occupied, "PE/time-slot collision")
        occupied.add((pe, cycle))
        placement_by_node[n] = (pe, time)
    unresolved = []
    for src, dst, distance, latency in edges:
        ps, ts = placement_by_node[src]
        pd, td = placement_by_node[dst]
        delay = td - ts + distance * ii
        if ramp:
            if latency not in {"TRU", "PRE", "LRE", "SRE"}:
                unresolved.append([src, dst, "special edge type " + latency])
                continue
            need(delay >= (0 if latency == "SRE" else 1), f"invalid dependency timing {src}->{dst}")
            if latency in {"LRE", "SRE"}:
                need(ps // cols == pd // cols, f"memory pair crosses rows {src}->{dst}")
            elif delay == 1:
                need(hops(ps, pd, rows, cols) <= 1, f"invalid topology {src}->{dst}")
            elif ps != pd:
                # shortcut: pre/post-routing DFG correspondence is missing from the emitted schedule.
                unresolved.append([src, dst, "multi-cycle transport path not emitted"])
        else:
            need(delay >= latency, f"invalid dependency timing {src}->{dst}")
            need(hops(ps, pd, rows, cols) <= 1, f"invalid topology {src}->{dst}")
            if delay > latency:
                unresolved.append([src, dst, "value preservation across cycles not verified"])
    return unresolved


def last_ii(log):
    values = re.findall(r"^II: (-?\d+)\s*$", log, re.M)
    need(bool(values), "missing achieved II")
    return int(values[-1])


def kernel_log(log, ii, slots):
    sections = re.findall(r"^Kernel\n((?:\[[^\n]*\]\n)+)Schedule\n", log, re.M)
    need(len(sections) == 1, "missing or ambiguous kernel/Schedule output")
    rows = sections[0].splitlines()
    need(len(rows) == ii, "kernel row count disagrees with II")
    for cycle, row in enumerate(rows):
        ids = [int(value) for value in row.strip("[] ").split()]
        need(Counter(ids) == Counter(n for n, _, c, _ in slots if c == cycle),
             "kernel does not match placement")


def lite(log, nodes, edges, config):
    ii = last_ii(log)
    rows = re.findall(r"^Node (\d+) on PE (\d+) at time (\d+) of it (\d+)$", log, re.M)
    slots = [(int(n), int(pe), int(c), int(c) + ii * int(it)) for n, pe, c, it in rows]
    unresolved = placement(ii, slots, nodes, edges, config)
    kernel_log(log, ii, slots)
    return ii, slots, unresolved


def original(log, file, nodes, edges, config):
    evidence = json.loads(file.read_text())
    need(evidence.get("register_allocation_returned") is True and evidence.get("assembly_returned") is True,
         "register allocation or assembly did not complete")
    ii = evidence["ii"]
    need(ii == last_ii(log), "witness II differs from solver II")
    schedule = evidence["schedule"]
    coverage([n for n, _ in schedule], nodes)
    times = dict(schedule)
    slots = [(n, pe, cycle, times[n]) for n, pe, cycle in evidence["kernel"]]
    unresolved = placement(ii, slots, nodes, edges, config)
    kernel_log(log, ii, slots)
    expected = {(n, pe, cycle) for n, pe, cycle, _ in slots}
    rows = evidence["instructions"]
    need(len(rows) == len(expected) and {(r["node"], r["pe"], r["cycle"]) for r in rows} == expected,
         "returned instruction objects disagree with the kernel")
    for row in evidence["instructions"]:
        registers = row["registers"]
        need(len(registers) == 4 and all(type(r) in (int, str) for r in registers),
             "malformed register assignment")
    need(re.search(r"^T = 0$", log, re.M) and re.search(r"^Kernel: (\d+) - (\d+)$", log, re.M),
         "assembly output absent")
    start, end = map(int, re.search(r"^Kernel: (\d+) - (\d+)$", log, re.M).groups())
    need(end - start + 1 == ii, "assembly span disagrees with II")
    return ii, slots, unresolved


def ramp(log, run, nodes, edges, config):
    debug = (run / "debugfile").read_text()
    matches = list(re.finditer(r"^MII = (\d+)\s+Current II=(\d+)\s*$", debug, re.M))
    need(len(matches) == 1 and re.search(r"^Mapping is completed\s*$", debug[matches[-1].end():], re.M),
         "no final mapping completion after achieved II")
    mii, ii = map(int, matches[0].groups())
    need(1 <= mii <= ii, "invalid or inconsistent reported II")
    count = config["rows"] * config["cols"]
    rows = (run / "kernel.sch").read_text().splitlines()
    need(len(rows) == 1 + count * ii and rows[-1].strip() == str(count * ii),
         "invalid or truncated kernel length/footer")
    traces = re.findall(r"^\*+Kernel Start\*+\n(.*?)^\*+Kernel End\*+\s*$", log, re.M | re.S)
    need(len(traces) == 1, "missing kernel completion on stdout")
    cells = []
    for row in traces[0].splitlines():
        if re.fullmatch(r"Time:\s*\d+", row.strip()):
            continue
        cells.extend(row.split())
    need(len(cells) == count * ii, "stdout kernel shape mismatch")
    rf = [tuple(map(int, row.split())) for row in (run / "rfConfig.txt").read_text().splitlines()]
    need(len(rf) == count and [pe for pe, _ in rf] == list(range(count)) and
         all(0 <= used <= config["registers"] for _, used in rf), "invalid RF configuration")
    slots = []
    for i, row in enumerate(rows[:-1]):
        node, used, time = map(int, row.split())
        cycle, pe = divmod(i, count)
        if node == -1:
            need(used == time == 0 and cells[i] == "F", "invalid idle kernel cell")
            continue
        need(0 <= used <= rf[pe][1] and cells[i].strip() == f"{node}({used})",
             "register count or stdout/kernel cell mismatch")
        slots.append((node, pe, cycle, time))
    unresolved = placement(ii, slots, nodes, edges, config, ramp=True)
    return ii, slots, unresolved


def verdict(tool, log, run, config, returncode=0, timed_out=False, graph_data=None):
    candidate = bool(re.search(r"^SAT\s*$", log, re.M))
    result = {"candidate_sat": candidate, "mapping_completed": False,
              "validation": "not_validated", "status": "mapping_failed"}
    if timed_out:
        return dict(result, status="timeout")
    if returncode:
        return dict(result, reason=f"process exit {returncode}")
    if tool in {"research", "research-demo"}:
        if tool == "research":
            passed = re.search(rf"^{config['expected_tests']} passed in ", log, re.M)
            return dict(result, status="tests_passed" if passed else "mapping_failed",
                        validation="test_suite")
        feasible = re.search(rf"^PROVEN_FEASIBLE {config['expected_ii']} ", log, re.M)
        return dict(result, status="feasibility_proven" if feasible else "mapping_failed",
                    validation="declared_proof_scope")
    if tool.startswith("original") and not (run / "original-witness.json").is_file():
        return dict(result, status="candidate_sat" if candidate else "mapping_failed",
                    reason="Original did not return from mapping and assembly")
    if tool in {"lite", "original", "original-legacy"} and not candidate:
        return dict(result, reason="no candidate SAT")
    try:
        nodes, edges = graph_data if graph_data is not None else graph(tool)
        if tool == "lite":
            ii, slots, gaps = lite(log, nodes, edges, config)
            unverified = ["independent cross-cycle value retention where applicable"] if gaps else []
        elif tool.startswith("original"):
            ii, slots, gaps = original(log, run / "original-witness.json", nodes, edges, config)
            unverified = ["physical register namespace and constraints, liveness/interference, instruction semantics, textual assembly correspondence"]
        else:
            ii, slots, gaps = ramp(log, run, nodes, edges, config)
            unverified = ["transformed routing paths, RF liveness, memory-bus and link conflicts"]
        result.update(
            status="witness_partially_validated" if unverified else "witness_fully_validated",
            validation="partial" if unverified else "full", mapping_completed=True,
            ii=ii, placements=[dict(zip(("node", "pe", "cycle", "time"), row)) for row in slots],
            unchecked_edges=gaps, unverified=unverified,
        )
    except (ValueError, OSError, KeyError, TypeError) as error:
        result.update(status="invalid_witness", reason=str(error))
    return result

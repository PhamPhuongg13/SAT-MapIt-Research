"""Exact OR predicates for indexed C3 support clauses."""

from collections import defaultdict

from src.cgra_encoding_stage6 import _build_pe_time_index, iter_factorized_c3_clauses

O3_VARIANTS = ("O3-A", "O3-B", "O3-C")


def iter_range_support_c3_clauses(
    placements, var_info, edges, connections, II, next_var=None,
    mode="adaptive", *, variant, stats=None,
):
    """Replace indexed support disjunctions while streaming the same other C3 clauses.

    Pass the first free ID after C1/C2 when composing their clauses with C3.
    """
    if variant not in O3_VARIANTS:
        raise ValueError(f"unknown O3 variant: {variant}")
    next_var = max(max(var_info, default=0) + 1, next_var or 1)
    predicates = {}
    reuse = 0
    if variant != "O3-A":
        index, _ = _build_pe_time_index(placements, var_info, II)
        groups = [literals for _, literals in index.values()]
        positions = {
            literal: (group, pos)
            for group, literals in enumerate(groups)
            for pos, literal in enumerate(literals)
        }

    def define_or(children, next_id):
        nonlocal reuse
        if len(children) == 1:
            return children[0], next_id
        if children in predicates:
            reuse += 1
            return predicates[children], next_id
        predicates[children] = next_id
        yield [-next_id, *children]
        for literal in children:
            yield [-literal, next_id]
        return next_id, next_id + 1

    def segment(group, start, end, next_id):
        nonlocal reuse
        if end - start == 1:
            return groups[group][start], next_id
        mid = (start + end) // 2
        key = group, start, end
        if key in segments:
            reuse += 1
            return segments[key], next_id
        left, next_id = yield from segment(group, start, mid, next_id)
        right, next_id = yield from segment(group, mid, end, next_id)
        predicate, next_id = yield from define_or((left, right), next_id)
        segments[key] = predicate
        return predicate, next_id

    def cover(low, high, start, end):
        if low <= start and end <= high:
            yield start, end
            return
        mid = (start + end) // 2
        if low < mid:
            yield from cover(low, high, start, mid)
        if high > mid:
            yield from cover(low, high, mid, end)

    segments = {}

    def encode_support(clause, next_id):
        source, *allowed = clause
        if len(allowed) <= 1:
            yield clause
            return next_id
        if variant == "O3-A":
            predicate, next_id = yield from define_or(tuple(sorted(set(allowed))), next_id)
            yield [source, predicate]
            return next_id

        by_group = defaultdict(list)
        for literal in allowed:
            group, pos = positions[literal]
            by_group[group].append(pos)
        support = []
        for group, offsets in by_group.items():
            ordered = sorted(set(offsets))
            start = ordered[0]
            for pos, following in zip(ordered, [*ordered[1:], ordered[-1] + 2]):
                if following == pos + 1:
                    continue
                end = pos + 1
                if variant == "O3-B":
                    predicate, next_id = yield from define_or(tuple(groups[group][start:end]), next_id)
                    support.append(predicate)
                else:
                    for left, right in cover(start, end, 0, len(groups[group])):
                        predicate, next_id = yield from segment(group, left, right, next_id)
                        support.append(predicate)
                start = following
        yield [source, *support]
        return next_id

    next_var = yield from iter_factorized_c3_clauses(
        placements, var_info, edges, connections, II, next_var, mode,
        stats=stats, encode_support=encode_support,
    )
    if stats is not None:
        stats.update(support_aux_vars=len(predicates), shared_predicate_reuse=reuse)
    return next_var

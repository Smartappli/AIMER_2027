"""Allocate rewrite bytes to maximize recovery after one source generation is revoked."""

from collections import defaultdict
from collections.abc import Iterable
from itertools import accumulate


def plan_single_revocation(items: Iterable[tuple[str, str, int]], budget: int) -> set[str]:
    """Choose equal-value source objects to reseal under a separate, available target key.

    The cost of an object is its positive rewrite size in bytes. Any one of the
    supplied source generations can be revoked. Among plans with equal worst-case
    recovery, choose one that writes the fewest bytes.
    """
    if type(budget) is not int or budget < 0:
        raise ValueError("The rewrite budget must be a nonnegative integer")
    groups: dict[str, list[tuple[int, str]]] = defaultdict(list)
    seen = set()
    for row in items:
        if not isinstance(row, (tuple, list)) or len(row) != 3:
            raise ValueError("Expected an object ID, source generation and byte size")
        object_id, source, size = row
        if not isinstance(object_id, str) or not object_id.strip() or object_id in seen:
            raise ValueError("Object IDs must be nonempty and unique")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("Each object needs a source generation")
        if type(size) is not int or size <= 0:
            raise ValueError("Each object needs a positive integer rewrite size")
        seen.add(object_id)
        groups[source].append((size, object_id))

    # To cap losses at L in a group of n objects, buy its cheapest max(0, n-L).
    # Prefix sums give the minimum byte cost for every possible purchase count.
    prefix_costs = []
    for group in groups.values():
        group.sort()
        prefix_costs.append(list(accumulate((size for size, _ in group), initial=0)))
    lower = 0
    upper = max((len(group) for group in groups.values()), default=0)
    while lower < upper:
        loss_limit = (lower + upper) // 2
        cost = sum(prefix[max(0, len(prefix) - 1 - loss_limit)] for prefix in prefix_costs)
        if cost <= budget:
            upper = loss_limit
        else:
            lower = loss_limit + 1

    return {
        object_id
        for group in groups.values()
        for _, object_id in group[: max(0, len(group) - lower)]
    }

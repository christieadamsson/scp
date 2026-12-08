from __future__ import annotations
import time
from collections import Counter
from scp_reader import Instance, read_instance

# DO NOT REMOVE
"This is the code for our first solution. It does not generate the best solution and is not yet optimised, however works as a first one. "


def total_cost(selected, instance: Instance) -> int:
    return sum(instance.cost[j] for j in selected)


def tie_breaking_rule(subset_index: int, uncovered: set[int], instance: Instance) -> float:   
    # How many subsets in the instance covers every new uncovered element in this subset. 
    # lower average = more unique (therefore harder to cover) element. 
    
    counts = [
        len(instance.covered_by[elem])
        for elem in instance.covers[subset_index]
        if elem in uncovered
    ]
    if not counts:
        return float("inf")
    
    return sum(counts) / len(counts)


def dispatch_rule(selected: set[int], uncovered: set[int], instance: Instance) -> int:
    # Chooses the subset that gives the lowest cost per new uncovered element.
    # If two has the same cost, we will choose the one that has is more uniqe e.g., element who is covered by the least subsets. 
    # lowest average wins 
    # if still the same lowest index wins 
    best_j = None
    best_ratio = float("inf")
    best_tie = float("inf")

    for j in range(instance.n):
        if j in selected:
            continue

        new_covered = 0
        for elem in instance.covers[j]:
            if elem in uncovered:
                new_covered += 1

        if new_covered > 0:
            ratio = instance.cost[j] / new_covered

            if ratio < best_ratio:
                best_ratio = ratio
                best_tie = tie_breaking_rule(j, uncovered, instance)
                best_j = j
            elif ratio == best_ratio:
                tie_val = tie_breaking_rule(j, uncovered, instance)
                if tie_val < best_tie:
                    best_tie = tie_val
                    best_j = j
                elif tie_val == best_tie:
                    if best_j is None or j < best_j:
                        best_j = j

    if best_j is None:
        raise ValueError("Couldn't find a subset that covers rest of all subsets.")

    return best_j

# GREEDY HEURISTICS
def greedy_heuristics(instance: Instance) -> set[int]:
    # Begins empty and adds a new subset at a time until every element is covered. 
    
    selected = set()
    uncovered = set(range(instance.m))

    while uncovered:
        j = dispatch_rule(selected, uncovered, instance)
        selected.add(j)
        for elem in instance.covers[j]:
            uncovered.discard(elem)

    return selected


def count_coverage(selected: set[int], instance: Instance) -> list[int]:
    # Counts how many of the chosen subsets that covers each element, 
    # this is for the redundancy removal and should not be confused with tie-breaking rule. 
    
    coverage = [0] * instance.m
    for j in selected:
        for elem in instance.covers[j]:
            coverage[elem] += 1
    return coverage

# REDUNDANCY REMOVAL
def remove_redundant_greedy(solution: set[int], instance: Instance) -> set[int]:
    # Old method: from the most expensive subset to the cheapest, remove a subset
    # if all its elements are still covered at least twice.
    selected = set(solution)
    coverage = count_coverage(selected, instance)

    for j in sorted(selected, key=lambda j: instance.cost[j], reverse=True):
        if all(coverage[elem] >= 2 for elem in instance.covers[j]):
            selected.remove(j)
            for elem in instance.covers[j]:
                coverage[elem] -= 1

    return selected


def find_groups(order: list[int], crit: dict[int, set[int]]) -> list[list[int]]:
    # Subsets that share a critical element (directly or through other subsets) form one group.
    # Each group is grown like a flood fill and keeps the order of `order`.
    groups, done = [], set()
    for first in order:
        if first in done:
            continue
        group, todo = {first}, [first]
        while todo:
            j = todo.pop()
            for k in order:
                if k not in group and crit[j] & crit[k]:
                    group.add(k)
                    todo.append(k)
        done |= group
        groups.append([j for j in order if j in group])
    return groups


def best_removal(group, crit, coverage, instance, start, deadline) -> list[int]:
    # Branch and bound in one group: for each subset (most expensive first) try "remove" and
    # "keep", and skip a branch when it cannot save more than the best removal found so far.
    best, best_saving = list(start), sum(instance.cost[j] for j in start)
    nodes, stop = 0, False

    def search(i, saving, remaining, removed):
        # i: next subset to decide; remaining: cost of the subsets not decided yet
        nonlocal best, best_saving, nodes, stop
        nodes += 1
        if nodes % 1000 == 0 and time.perf_counter() > deadline:
            stop = True  # safety net: keep the best removal found so far
        if stop or saving + remaining <= best_saving:
            return
        if i == len(group):
            best, best_saving = list(removed), saving
            return
        j = group[i]
        if all(coverage[e] >= 2 for e in crit[j]):  # option 1: remove j
            for e in crit[j]:
                coverage[e] -= 1
            search(i + 1, saving + instance.cost[j], remaining - instance.cost[j], removed + [j])
            for e in crit[j]:
                coverage[e] += 1
        search(i + 1, saving, remaining - instance.cost[j], removed)  # option 2: keep j

    search(0, 0, sum(instance.cost[j] for j in group), [])
    return best


def remove_redundant(solution: set[int], instance: Instance, time_limit: float = 0.005) -> set[int]:
    # Exact redundancy removal: removes the combination of redundant subsets that saves the most.
    # 1. Start from the old method.  2. Split the redundant subsets into independent groups.
    # 3. Improve each group with branch and bound (never worse than the old method).
    selected = set(solution)
    coverage = count_coverage(selected, instance)
    old_removed = selected - remove_redundant_greedy(selected, instance)

    order = sorted((j for j in selected if all(coverage[e] >= 2 for e in instance.covers[j])),
                   key=lambda j: instance.cost[j], reverse=True)

    # Critical elements: covered only by redundant subsets, so only they can become uncovered
    covered_by_redundant = Counter(e for j in order for e in instance.covers[j])
    crit = {j: {e for e in instance.covers[j] if coverage[e] == covered_by_redundant[e]} for j in order}

    deadline = time.perf_counter() + time_limit
    to_remove = []
    for group in find_groups(order, crit):
        start = [j for j in group if j in old_removed]
        to_remove += best_removal(group, crit, coverage, instance, start, deadline)

    return selected - set(to_remove)
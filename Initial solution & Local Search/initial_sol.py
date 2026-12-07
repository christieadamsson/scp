from __future__ import annotations
import time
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
    # Old method (kept for comparison and used as the starting point of the exact method):
    # goes through the chosen subsets from most expensive to least and removes a subset
    # if all its elements are covered at least twice.

    selected = set(solution)
    coverage = count_coverage(selected, instance)

    expensive_first = sorted(selected, key=lambda j: instance.cost[j], reverse=True)

    for j in expensive_first:
        if all(coverage[elem] >= 2 for elem in instance.covers[j]):
            selected.remove(j)
            for elem in instance.covers[j]:
                coverage[elem] -= 1

    return selected


def remove_redundant(solution: set[int], instance: Instance, time_limit: float = 0.005) -> set[int]:
    # Exact redundancy removal: removes the combination of redundant subsets with the
    # highest total cost, so the remaining solution is as cheap as possible.
    #
    # 1. Only subsets that are redundant at the start can ever be removed
    #    (removing subsets never increases coverage).
    # 2. An element only matters if it is covered by redundant subsets alone; otherwise a
    #    subset that always stays covers it. Redundant subsets that share such elements are
    #    put in the same group; groups do not affect each other, so each is solved separately.
    # 3. Each group starts from the result of the old method and is then improved by an
    #    exact search (branch and bound). The time limit is only a safety net: if it is
    #    reached, the best combination found so far is used (never worse than the old method).

    selected = set(solution)
    coverage = count_coverage(selected, instance)

    redundant = [j for j in selected
                 if all(coverage[elem] >= 2 for elem in instance.covers[j])]
    if not redundant:
        return selected

    # How many redundant subsets cover each element
    red_count: dict[int, int] = {}
    for j in redundant:
        for elem in instance.covers[j]:
            red_count[elem] = red_count.get(elem, 0) + 1

    # "Critical" elements: covered only by redundant subsets (no subset that stays covers them)
    critical = {elem for elem, cnt in red_count.items() if coverage[elem] == cnt}

    # Build the groups: redundant subsets linked through critical elements
    parent = {j: j for j in redundant}

    def find(j):
        while parent[j] != j:
            parent[j] = parent[parent[j]]
            j = parent[j]
        return j

    first_subset_of: dict[int, int] = {}
    for j in redundant:
        for elem in instance.covers[j]:
            if elem in critical:
                if elem in first_subset_of:
                    parent[find(j)] = find(first_subset_of[elem])
                else:
                    first_subset_of[elem] = j

    groups: dict[int, list[int]] = {}
    for j in redundant:
        groups.setdefault(find(j), []).append(j)

    deadline = time.perf_counter() + time_limit
    to_remove: list[int] = []

    for group in groups.values():
        # A group with a single subset shares no critical element with any other
        # redundant subset, so it can always be removed
        if len(group) == 1:
            to_remove.append(group[0])
            continue

        # Critical elements of each subset in the group
        crit_elems = {j: [e for e in instance.covers[j] if e in critical] for j in group}

        # Local coverage of the critical elements of this group
        cov = {e: coverage[e] for j in group for e in crit_elems[j]}
        order = sorted(group, key=lambda j: instance.cost[j], reverse=True)

        # Starting point: old method (most expensive first) inside the group
        best_removed = []
        tmp = dict(cov)
        for j in order:
            if all(tmp[e] >= 2 for e in crit_elems[j]):
                best_removed.append(j)
                for e in crit_elems[j]:
                    tmp[e] -= 1
        best_saving = sum(instance.cost[j] for j in best_removed)

        # Exact search (branch and bound) with an explicit stack instead of recursion,
        # so very large groups cannot exceed Python's recursion limit.
        # Each stack entry: (position i, saving so far, cost still undecided, step)
        removed: list[int] = []
        stack = [(0, 0, sum(instance.cost[j] for j in order), "enter")]
        nodes = 0

        while stack:
            i, saving, remaining, step = stack.pop()
            j = order[i] if i < len(order) else None

            if step == "undo":          # take back "remove j" before trying "keep j"
                for e in crit_elems[j]:
                    cov[e] += 1
                removed.pop()
                continue
            if step == "keep":          # option 2: keep j
                stack.append((i + 1, saving, remaining - instance.cost[j], "enter"))
                continue

            nodes += 1
            if nodes % 1000 == 0 and time.perf_counter() > deadline:
                break               # safety net: keep the best combination found so far

            # Even removing everything that is left cannot beat the best found: stop here
            if saving + remaining <= best_saving:
                continue
            if i == len(order):
                best_saving = saving
                best_removed = list(removed)
                continue

            stack.append((i, saving, remaining, "keep"))
            # Option 1: remove j (only if its critical elements stay covered)
            if all(cov[e] >= 2 for e in crit_elems[j]):
                for e in crit_elems[j]:
                    cov[e] -= 1
                removed.append(j)
                stack.append((i, saving, remaining, "undo"))
                stack.append((i + 1, saving + instance.cost[j], remaining - instance.cost[j], "enter"))

        to_remove.extend(best_removed)

    for j in to_remove:
        selected.remove(j)

    return selected
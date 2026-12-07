# Compares the old (cost-ordered) and the new (exact) redundancy removal inside VND,
# on all instances, with 3 random seeds per instance.
# Run it from the folder "Initial solution & Local Search".

import contextlib
import glob
import io
import os
import random
import statistics
import time

import initial_sol
import moves
from feasibility import is_feasible
from scp_reader import read_instance
from vnd import variable_neighborhood_descent


def remove_redundant_greedy(solution, instance):
    # Old method, used only in this comparison: goes through the chosen subsets from most
    # expensive to least and removes a subset if all its elements are covered at least twice.

    selected = set(solution)
    coverage = initial_sol.count_coverage(selected, instance)

    expensive_first = sorted(selected, key=lambda j: instance.cost[j], reverse=True)

    for j in expensive_first:
        if all(coverage[elem] >= 2 for elem in instance.covers[j]):
            selected.remove(j)
            for elem in instance.covers[j]:
                coverage[elem] -= 1

    return selected


VERSIONS = {
    "old": remove_redundant_greedy,
    "exact": initial_sol.remove_redundant,
}
SEEDS = [1, 2, 3]
FILES = sorted(glob.glob(os.path.join("..", "instances", "*.txt")))

results = {}  # (version, instance, seed) -> (cost, time)

for path in FILES:
    instance = read_instance(path)
    name = os.path.basename(path)

    for version, removal in VERSIONS.items():
        # The moves call remove_redundant after every move: point them to the version being tested
        moves.remove_redundant = removal

        start = removal(initial_sol.greedy_heuristics(instance), instance)

        for seed in SEEDS:
            random.seed(seed)  # same seed = same random order of the candidates
            t0 = time.perf_counter()
            with contextlib.redirect_stdout(io.StringIO()):  # hide the prints of the local search
                solution = variable_neighborhood_descent(instance, start)
            elapsed = time.perf_counter() - t0

            assert is_feasible(solution, instance)
            cost = initial_sol.total_cost(solution, instance)
            results[(version, name, seed)] = (cost, elapsed)
            print(f"{version:5s} {name:12s} seed {seed}: cost {cost}, {elapsed:.2f} s")

# Summary
print()
for version in VERSIONS:
    costs = [c for (v, _, _), (c, _) in results.items() if v == version]
    times = [t for (v, _, _), (_, t) in results.items() if v == version]
    print(f"{version:5s}: mean cost {statistics.mean(costs):.2f}, mean time {statistics.mean(times):.2f} s")

better = worse = equal = 0
for path in FILES:
    name = os.path.basename(path)
    for seed in SEEDS:
        old_cost = results[("old", name, seed)][0]
        new_cost = results[("exact", name, seed)][0]
        if new_cost < old_cost:
            better += 1
        elif new_cost > old_cost:
            worse += 1
        else:
            equal += 1
print(f"exact vs old: better {better}, worse {worse}, equal {equal}")
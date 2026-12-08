import random
from main_1st_sol import remove_redundant, tie_breaking_rule, total_cost
from vnd import *
from vns import *
from scp_reader import *


def get_scored_candidates(selected, uncovered, instance):
    scored = []
    for subset_idx in range(instance.n):
        if subset_idx in selected:
            continue

        new_covered = sum(1 for elem in instance.covers[subset_idx] if elem in uncovered)
        if new_covered > 0:
            cost_per_new_elem = instance.cost[subset_idx] / new_covered
            uniqueness_tie = tie_breaking_rule(subset_idx, uncovered, instance)
            scored.append((cost_per_new_elem, uniqueness_tie, subset_idx))

    if not scored:
        raise ValueError("Couldn't find a subset that covers rest of all subsets.")

    scored.sort(key=lambda cand: (cand[0], cand[1], cand[2]))
    return [(subset_idx, cost_per_new_elem) for cost_per_new_elem, _, subset_idx in scored]


def grasp_construction(instance, alpha = 0.25, rng: random.Random | None = None):
    # Minimeringsfall: lägre score(j) = bättre.
    # RCL består av kandidater där score(j) <= s_min + alpha * (s_max - s_min).
    if not (0.0 <= alpha <= 1.0):
        raise ValueError("alpha måste ligga mellan 0.0 och 1.0.")

    rng = rng or random
    selected = set()
    uncovered = set(range(instance.m))

    while uncovered:
        candidates = get_scored_candidates(selected, uncovered, instance)
        s_min = candidates[0][1]
        s_max = candidates[-1][1]
        limit = s_min + alpha * (s_max - s_min)

        rcl = [j for j, score in candidates if score <= limit]
        chosen = rng.choice(rcl)

        selected.add(chosen)
        for elem in instance.covers[chosen]:
            uncovered.discard(elem)

    return set(remove_redundant(selected, instance))

#Not needed but can be used to compare alpha with lower run time. 
"""
def multi_start_grasp_vnd(instance, n_starts, alpha: float = 0.25, seed: int = 42):
    rng = random.Random(seed)
    best_sol = set()
    best_cost = float("inf")

    for i in range(n_starts):
        init_sol = grasp_construction(instance, alpha=alpha, rng=rng)
        improved = set(variable_neighborhood_descent(instance, init_sol))
        cost = total_cost(improved, instance)

        if cost < best_cost:
            best_sol, best_cost = improved, cost

    return best_sol"""


def multi_start_grasp_vns(instance, n_starts: int = 3, alpha: float = 0.25, vns_k_max: int = 5, vns_max_iters: int = 6, seed: int = 42):
    rng = random.Random(seed)
    best_sol = set()
    best_cost = float("inf")

    for start_index in range(n_starts):
        init_sol = grasp_construction(instance, alpha=alpha, rng=rng)
        init_cost = total_cost(init_sol, instance)

        improved = set(variable_neighborhood_search(
                instance,
                init_sol,
                k_max=vns_k_max,
                max_iters=vns_max_iters,
            )
        )
        cost = total_cost(improved, instance)

        print(
            f"  Start {start_index + 1}/{n_starts}: "
            f"GRASP start={init_cost} -> after VNS={cost}"
        )

        if cost < best_cost:
            best_sol, best_cost = improved, cost

    return best_sol
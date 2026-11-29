import random
from main_1st_sol import remove_redundant, tie_breaking_rule, total_cost
from vnd import *
from vns import *
from scp_reader import *


def get_ranked_candidates(selected: set[int], uncovered: set[int], instance: Instance) -> list[int]:
    # Returns candidates sorted by the dispatch rule
    scored = []
    for j in range(instance.n):
        if j in selected:
            continue

        new_covered = sum(1 for elem in instance.covers[j] if elem in uncovered)
        if new_covered > 0:
            ratio = instance.cost[j] / new_covered
            tie_val = tie_breaking_rule(j, uncovered, instance)
            scored.append((ratio, tie_val, j))

    if not scored:
        raise ValueError("Couldn't find a subset that covers rest of all subsets.")

    scored.sort(key=lambda item: (item[0], item[1], item[2]))
    return [item[2] for item in scored]


def grasp_construction(instance: Instance, rcl_size: int = 3, rng: random.Random | None = None) -> set[int]:

    # Builds a solution by randomly choose between top rcl candidates. 
    rng = rng or random
    selected: set[int] = set()
    uncovered: set[int] = set(range(instance.m))

    while uncovered:
        ranked = get_ranked_candidates(selected, uncovered, instance)
        rcl = ranked[: min(rcl_size, len(ranked))]
        chosen = rng.choice(rcl)

        selected.add(chosen)
        for elem in instance.covers[chosen]:
            uncovered.discard(elem)

    return set(remove_redundant(selected, instance))


def multi_start_grasp_vnd(instance: Instance, n_starts: int = 3, rcl_size: int = 3,seed: int = 42):

    # runs n_start GRASP construction followed by VND and keeps the best solution 
    rng = random.Random(seed)
    best_sol: set[int] | None = None
    best_cost = float("inf")

    for _ in range(n_starts):
        init_sol = grasp_construction(instance, rcl_size=rcl_size, rng=rng)
        improved = set(variable_neighborhood_descent(instance, init_sol))
        cost = total_cost(improved, instance)

        if cost < best_cost:
            best_sol, best_cost = improved, cost

    return best_sol




def multi_start_grasp_vns(
    instance,
    n_starts: int = 3,
    rcl_size: int = 3,
    vns_k_max: int = 4,
    vns_max_iters: int = 5,
    seed: int = 42,
):
    """Bygger GRASP-startlösningar och kör VNS på varje start."""
    rng = random.Random(seed)
    best_sol = None
    best_cost = float("inf")

    for start_idx in range(n_starts):
        init_sol = grasp_construction(instance, rcl_size=rcl_size, rng=rng)
        init_cost = total_cost(init_sol, instance)

        improved = set(
            variable_neighborhood_search(
                instance,
                init_sol,
                k_max=vns_k_max,
                max_iters=vns_max_iters,
            )
        )
        cost = total_cost(improved, instance)

        print(
            f"  Start {start_idx + 1}/{n_starts}: "
            f"GRASP init={init_cost} -> VNS={cost}"
        )

        if cost < best_cost:
            best_sol, best_cost = improved, cost

    return best_sol
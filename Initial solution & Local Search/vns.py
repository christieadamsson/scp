import random

from main_1st_sol import is_feasible, remove_redundant, total_cost
from moves import remove_and_repair_move, repair_uncovered
from vnd import variable_neighborhood_descent


"""def shake(solution, instance, k):
    Tar bort upp till k slumpmässiga subsets och reparerar lösningen.
    sol = set(solution)
    if not sol:
        return sol

    num_drop = min(k, len(sol))
    for drop_sub in random.sample(list(sol), num_drop):
        sol.discard(drop_sub)

    repaired = repair_uncovered(sol, instance)
    return set(remove_redundant(repaired, instance))"""
    

def shake(solution, instance, k):
    """Tar bort k slumpmässiga subsets, lägger till upp till k nya, reparerar och rensar redundans."""
    sol = set(solution)
    if not sol:
        return sol

    # 1. Ta bort upp till k befintliga subsets
    num_drop = min(k, len(sol))
    for drop_sub in random.sample(list(sol), num_drop):
        sol.discard(drop_sub)

    # 2. Lägg till upp till k slumpmässiga nya subsets för att bryta mönstret
    available = [j for j in range(instance.n) if j not in sol]
    if available:
        num_add = min(k, len(available))
        sol.update(random.sample(available, num_add))

    # 3. Reparera eventuell otäckt yta och rensa redundans
    repaired = repair_uncovered(sol, instance)
    return set(remove_redundant(repaired, instance))


def variable_neighborhood_search(instance, initial_solution, k_max: int = 6,max_iters: int = 20):

    # Simple VNS with VND as local search 
    current = set(variable_neighborhood_descent(instance, initial_solution))
    current_cost = total_cost(current, instance)

    for _ in range(max_iters):
        k = 1
        while k <= k_max:
            shaken = shake(current, instance, k)
            candidate = set(variable_neighborhood_descent(instance, shaken))
            candidate_cost = total_cost(candidate, instance)

            if candidate_cost < current_cost:
                current, current_cost = candidate, candidate_cost
                k = 1
            else:
                k += 1

    return current
import random

from main_1st_sol import is_feasible, remove_redundant, total_cost
from moves import remove_and_repair_move, repair_uncovered
from vnd import variable_neighborhood_descent
    
def shake(solution, instance, k):
    # Removes k random subsets, adds up to k new random subsets, repairs and removes reduandant subsets
    sol = set(solution)
    if not sol:
        return sol

    # 1. Removes up to k random subsets
    num_drop = min(k, len(sol))
    for drop_sub in random.sample(list(sol), num_drop):
        sol.discard(drop_sub)

    # 2. Adds up to k random new subsets to break the old pattern
    available = [j for j in range(instance.n) if j not in sol]
    if available:
        num_add = min(k, len(available))
        sol.update(random.sample(available, num_add))

    # 3. Repairs uncovered elements if needed and removes redunandcy
    repaired = repair_uncovered(sol, instance)
    return set(remove_redundant(repaired, instance))


def variable_neighborhood_search(instance, initial_solution, k_max: int = 6,max_iters: int = 100):
    # Simple VNS with VND as local search 
    current = set(variable_neighborhood_descent(instance, initial_solution))
    current_cost = total_cost(current, instance)

    for _ in range(max_iters):
        print("New iteration")
        k = 1
        while k <= k_max:
            print("Shake")
            shaken = shake(current, instance, k)
            candidate = set(variable_neighborhood_descent(instance, shaken))
            candidate_cost = total_cost(candidate, instance)

            if candidate_cost < current_cost:
                current, current_cost = candidate, candidate_cost
                k = 1
            else:
                k += 1

    return current
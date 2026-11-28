import random

from main_1st_sol import is_feasible, remove_redundant, total_cost
from moves import remove_and_repair_move, repair_uncovered
from vnd import variable_neighborhood_descent


"""def shake(solution, instance, k):
    # Removes k random subsets and repairs cover
    sol = set(solution)
    if not sol:
        return sol

    for drop_sub in random.sample(list(sol), min(k, len(sol))):
        sol.remove(drop_sub)

        # If the solution is feasible after drop_sub has been removed we can continue to drop,
        # otherwise we repair it with the remove_and_repair function
        if not is_feasible(sol, instance):
            sol.add(drop_sub)
            sol = set(remove_and_repair_move(sol, drop_sub, instance))
        

    return set(remove_redundant(list(sol), instance))
"""
def shake(solution, instance, k):
    """Tar bort upp till k slumpmässiga subsets och reparerar lösningen."""
    sol = set(solution)
    if not sol:
        return sol

    num_drop = min(k, len(sol))
    for drop_sub in random.sample(list(sol), num_drop):
        sol.discard(drop_sub)

    repaired = repair_uncovered(sol, instance)
    return set(remove_redundant(repaired, instance))


def variable_neighborhood_search(instance, initial_solution, k_max: int = 5,max_iters: int = 15):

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
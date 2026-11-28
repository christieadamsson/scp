from main_1st_sol import total_cost
from local_search import (
    local_search_swap_1_1,
    local_search_add_then_drop,
    local_search_remove_and_repair,
    local_search_swap_2_1,
)


def variable_neighborhood_descent(instance, initial_solution, neighborhoods=None):
    # Variable Neighborhood Descent (VND).
    # Cycles through the ordered list of neighborhood searches.
    # Returns to the first neighborhood whenever a strictly better solution is found.

    # Starting with the move who had the lowest runtime 
    if neighborhoods is None:
        neighborhoods = [
            local_search_swap_1_1,
            local_search_remove_and_repair,
            local_search_add_then_drop,
            local_search_swap_2_1,
        ]

    current = set(initial_solution)
    current_cost = total_cost(current, instance)

    k = 0
    while k < len(neighborhoods):
        ls_func = neighborhoods[k]
        candidate = set(ls_func(instance, current))
        candidate_cost = total_cost(candidate, instance)

        if candidate_cost < current_cost:
            current = candidate
            current_cost = candidate_cost
            k = 0  # Improvement found --> restart from the first neighborhood
        else:
            k += 1  # No improvement --> move to the next neighborhood

    return current
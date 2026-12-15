from __future__ import annotations
from scp_reader import Instance

def is_feasible(solution, instance):
    sol_list = list(solution)
    sol_set = set(sol_list)

    if len(sol_set) != len(sol_list):
        return False

    for j in sol_list:
        if not (0 <= j < instance.n):
            return False

    for i in range(instance.m):
        if not any(j in sol_set for j in instance.covered_by[i]):
            return False

    return True


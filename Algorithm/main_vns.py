import time
from pathlib import Path

from main_1st_sol import *
from vnd import variable_neighborhood_descent
from vns import variable_neighborhood_search


def main():
    base_dir = Path(__file__).resolve().parent.parent
    instances_dir = base_dir / "instances"

    
     # this is for when we want to look at a few instances 
    test_files = ["scpc4.txt"]
    instances = [read_instance(str(instances_dir / f)) for f in test_files]
    
    # Use this to go through all of the instances 
    #instances = read_all(str(instances_dir))

    for inst in instances:
        greedy_sol = greedy_heuristics(inst)
        init_sol = remove_redundant(greedy_sol, inst)
        init_cost = total_cost(init_sol, inst)

        print("VND reference")
        t0 = time.perf_counter()
        vnd_sol = variable_neighborhood_descent(inst, init_sol)
        t_vnd = time.perf_counter() - t0
        assert is_feasible(vnd_sol, inst)

        print("VNS start")
        t0 = time.perf_counter()
        vns_sol = variable_neighborhood_search(inst, init_sol, k_max=6, max_iters=100)
        t_vns = time.perf_counter() - t0
        assert is_feasible(vns_sol, inst)

        print(
            f"Instance {inst.name}: "
            f"Initial={init_cost} | "
            f"VND={total_cost(vnd_sol, inst)} ({t_vnd:.2f}s) | "
            f"VNS={total_cost(vns_sol, inst)} ({t_vns:.2f}s)"
        )


if __name__ == "__main__":
    main()
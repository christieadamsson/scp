from initial_sol import *
from scp_reader import *
from feasibility import *
from pathlib import Path

# DO NOT REMOVE
# Main function for the first initial solution

if __name__ == "__main__":
    start_time = time.perf_counter()

    base_dir = Path(__file__).resolve().parent.parent
    instances_dir = base_dir / "instances"

    # this is for when we want to look at a few instances 
    test_files = ["scp42.txt", "scp43.txt", "scp51.txt"]
    instances = [read_instance(str(instances_dir / f)) for f in test_files]
    
    # Use this to go through all of the instances 
    #instances = read_all(str(instances_dir))

    for inst in instances:
        greedy_sol = greedy_heuristics(inst)
        after_greedy_time = time.perf_counter() - start_time

        final_sol = remove_redundant(greedy_sol, inst)
        total_time = time.perf_counter() - start_time

        print(f"Instance: {inst.name} (m={inst.m}, n={inst.n})")
        print(
            f"After greedy: {len(greedy_sol)} subsets, "
            f"Cost = {total_cost(greedy_sol, inst)}, "
            f"Feasible = {is_feasible(greedy_sol, inst)}, "
            f"Computation time = {after_greedy_time:.4f} s"
        )
        print(
            f"After redundancy removal: {len(final_sol)} subsets, "
            f"Cost = {total_cost(final_sol, inst)}, "
            f"Feasible = {is_feasible(final_sol, inst)}, "
            f"Time = {total_time:.4f} s"
        )
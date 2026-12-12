import sys
import time
from pathlib import Path

from grasp import *
from scp_reader import read_instance
from main_1st_sol import is_feasible, total_cost


def main():
    #instance_files = [
    #    base_dir / "instances" / "scp43.txt",
    #    base_dir / "instances" / "scp51.txt",]
    base_dir = Path(__file__).resolve().parent.parent
    instances_dir = base_dir / "instances"
    
    instances = read_all(str(instances_dir))

    # Optional: run only the instances given on the command line (e.g. python main_grasp.py A.1 B.2)
    wanted = sys.argv[1:]
    if wanted:
        instances = [inst for inst in instances if inst.name in wanted]

    alpha = 0.10
    n_starts = 5
    seed = 42

    for inst in instances:
        t0 = time.perf_counter()
        best_sol = multi_start_grasp_vns(
            inst,
            n_starts=n_starts,
            alpha=alpha,
            seed=seed,
        )
        elapsed = time.perf_counter() - t0

        print(
            f"{inst.name} (alpha={alpha}): Best Cost={total_cost(best_sol, inst)} | "
            f"Feasible={is_feasible(best_sol, inst)} | Time={elapsed:.2f}s"
        )


if __name__ == "__main__":
    main()
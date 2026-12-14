# Temporary test (not for the repo): GRASP+VNS with different alpha values on the pilot
# instances, with the same settings as the 42-instance run (5 starts, k_max = 5, 6 iterations, seed 42).
import sys
import time
from pathlib import Path

from grasp import multi_start_grasp_vns
from scp_reader import read_instance
from main_1st_sol import is_feasible, total_cost

ALPHAS = [float(a) for a in sys.argv[1:]]
FILES = ["scp42.txt", "scp43.txt", "scp51.txt"]

base_dir = Path(__file__).resolve().parent.parent
instances = [read_instance(str(base_dir / "instances" / f)) for f in FILES]

for alpha in ALPHAS:
    for inst in instances:
        t0 = time.perf_counter()
        sol = multi_start_grasp_vns(inst, n_starts=5, alpha=alpha, vns_k_max=5, vns_max_iters=6, seed=42)
        dt = time.perf_counter() - t0
        print(f"{inst.name} (alpha={alpha}): Best Cost={total_cost(sol, inst)} | "
              f"Feasible={is_feasible(sol, inst)} | Time={dt:.2f}s", flush=True)
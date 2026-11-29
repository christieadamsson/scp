import time
from pathlib import Path

from grasp import *
from scp_reader import read_instance
from main_1st_sol import is_feasible, total_cost


def main() -> None:
    base_dir = Path(__file__).resolve().parent.parent
    instance_files = [
        base_dir / "instances" / "scp42.txt",
        base_dir / "instances" / "scp43.txt",
        base_dir / "instances" / "scp51.txt",
    ]

    for path in instance_files:
        inst = read_instance(str(path))
        t0 = time.perf_counter()
        best_sol = multi_start_grasp_vns(inst, n_starts=3, rcl_size=3, seed=42)
        elapsed = time.perf_counter() - t0

        print(
            f"{inst.name}: Best Cost={total_cost(best_sol, inst)} | "
            f"Feasible={is_feasible(best_sol, inst)} | Time={elapsed:.2f}s"
        )


if __name__ == "__main__":
    main()
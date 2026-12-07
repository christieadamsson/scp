"""Run independent SCP extensions, comparing GRASP and VNS.

Example: python main_extensions.py --instance instances/scp42.txt --extension both
Run from the root of your team's repository, keeping the provided .py files together.
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path
from scp_reader import read_instance
import multicover
import conflicts


def main():
    parser = argparse.ArgumentParser(description="SCP extensions: Multicover & Conflicts")
    parser.add_argument("--instance", default="instances/scp42.txt", help="Path to an OR-Library SCP instance")
    parser.add_argument("--extension", choices=("multicover", "conflicts", "both"), default="both")
    parser.add_argument("--coverage", type=int, default=2, help="Required per-element coverage for multicover")
    parser.add_argument("--conflict-pairs", type=int, default=100, help="Number of synthetic incompatible pairs")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--starts", type=int, default=3)
    parser.add_argument("--k-max", type=int, default=3)
    parser.add_argument("--iterations", type=int, default=4)
    args = parser.parse_args()

    path = Path(args.instance)
    if not path.is_file():
        parser.error(f"Instance not found: {path.resolve()}")
    inst = read_instance(str(path))
    print(f"Instance {inst.name}: {inst.m} elements; {inst.n} subsets")

    if args.extension in ("multicover", "both"):
        model = multicover.make_uniform(inst, args.coverage)
        print(f"\nMULTICOVER: minimum coverage per element = {args.coverage}")
        methods = [
            ("GRASP", lambda: multicover.solve_grasp(model, starts=args.starts, seed=args.seed)),
            ("VNS", lambda: multicover.solve_vns(model, k_max=args.k_max, max_iters=args.iterations, seed=args.seed)),
        ]
        for name, func in methods:
            t0 = time.perf_counter()
            sol = func()
            elapsed = time.perf_counter() - t0
            print(f"  {name:<6} cost={multicover.cost(model, sol):>6} feasible={multicover.feasible(model, sol)} "
                  f"sets={len(sol):>4} seconds={elapsed:.3f}")

    if args.extension in ("conflicts", "both"):
        model = conflicts.make_random_conflicts(inst, args.conflict_pairs, seed=args.seed)
        print(f"\nCONFLICTS: {len(model.pairs)} synthetic incompatible pairs; seed={args.seed}")
        methods = [
            ("GRASP", lambda: conflicts.solve_grasp(model, starts=args.starts, seed=args.seed)),
            ("VNS", lambda: conflicts.solve_vns(model, k_max=args.k_max, max_iters=args.iterations, seed=args.seed)),
        ]
        for name, func in methods:
            t0 = time.perf_counter()
            sol = func()
            elapsed = time.perf_counter() - t0
            print(f"  {name:<6} cost={conflicts.cost(model, sol):>6} feasible={conflicts.feasible(model, sol)} "
                  f"sets={len(sol):>4} seconds={elapsed:.3f}")


if __name__ == "__main__":
    main()

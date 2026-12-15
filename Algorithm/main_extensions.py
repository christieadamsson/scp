"""Run independent SCP extensions, comparing GRASP and VNS.

Example:
    python main_extensions.py --instance instances/scp42.txt --extension both --seeds 42 43 44
"""
from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import conflicts
import multicover
from scp_reader import read_instance


def main() -> None:
    parser = argparse.ArgumentParser(description="SCP extensions: Multicover & Conflicts")
    parser.add_argument("--instance", default="instances/scp42.txt", help="Path to an OR-Library SCP instance")
    parser.add_argument("--extension", choices=("multicover", "conflicts", "both"), default="both")
    parser.add_argument("--coverage", type=int, default=2, help="Required per-element coverage for multicover")
    parser.add_argument("--conflict-pairs", type=int, default=100, help="Number of synthetic incompatible pairs")
    parser.add_argument("--conflict-seed", type=int, default=42, help="Fixed seed used to generate conflict pairs")
    parser.add_argument("--seeds", type=int, nargs="+", default=[42], help="Random seeds for GRASP and VNS runs")
    parser.add_argument("--alpha", type=float, default=0.10, help="RCL threshold alpha in [0.0, 1.0]")
    parser.add_argument("--starts", type=int, default=5, help="Number of GRASP starts")
    parser.add_argument("--k-max", type=int, default=5, help="Maximum VNS neighborhood k")
    parser.add_argument("--iterations", type=int, default=6, help="Maximum VNS iterations")
    parser.add_argument("--output-csv", default=None, help="Optional CSV path to save run metrics")
    args = parser.parse_args()

    path = Path(args.instance)
    if not path.is_file():
        parser.error(f"Instance not found: {path.resolve()}")
    inst = read_instance(str(path))
    print(f"Instance {inst.name}: {inst.m} elements; {inst.n} subsets")

    rows: list[dict[str, object]] = []

    if args.extension in ("multicover", "both"):
        model = multicover.make_uniform(inst, args.coverage)
        print(f"\nMULTICOVER: minimum coverage per element = {args.coverage}, alpha = {args.alpha}")
        for seed in args.seeds:
            methods = [
                ("GRASP", lambda s=seed: multicover.solve_grasp(model, starts=args.starts, alpha=args.alpha, seed=s)),
                (
                    "VNS",
                    lambda s=seed: multicover.variable_neighborhood_search(
                        model, k_max=args.k_max, max_iters=args.iterations, alpha=args.alpha, seed=s
                    ),
                ),
            ]
            for name, func in methods:
                t0 = time.perf_counter()
                sol = func()
                elapsed = time.perf_counter() - t0
                is_feas = multicover.is_feasible(model, sol)
                sol_cost = multicover.total_cost(model, sol)
                print(
                    f"  seed={seed:<4} {name:<6} cost={sol_cost:>6} feasible={is_feas} "
                    f"sets={len(sol):>4} seconds={elapsed:.3f}"
                )
                rows.append(
                    {
                        "instance": inst.name,
                        "extension": "multicover",
                        "param": args.coverage,
                        "conflict_seed": "",
                        "seed": seed,
                        "algorithm": name,
                        "cost": sol_cost,
                        "feasible": is_feas,
                        "sets": len(sol),
                        "seconds": round(elapsed, 6),
                    }
                )

    if args.extension in ("conflicts", "both"):
        model = conflicts.make_random_conflicts(inst, args.conflict_pairs, seed=args.conflict_seed)
        print(
            f"\nCONFLICTS: {len(model.pairs)} synthetic incompatible pairs "
            f"(conflict_seed={args.conflict_seed}), alpha={args.alpha}"
        )
        for seed in args.seeds:
            methods = [
                ("GRASP", lambda s=seed: conflicts.solve_grasp(model, starts=args.starts, alpha=args.alpha, seed=s)),
                (
                    "VNS",
                    lambda s=seed: conflicts.variable_neighborhood_search(
                        model, k_max=args.k_max, max_iters=args.iterations, alpha=args.alpha, seed=s
                    ),
                ),
            ]
            for name, func in methods:
                t0 = time.perf_counter()
                sol = func()
                elapsed = time.perf_counter() - t0
                is_feas = conflicts.is_feasible(model, sol)
                sol_cost = conflicts.total_cost(model, sol)
                print(
                    f"  seed={seed:<4} {name:<6} cost={sol_cost:>6} feasible={is_feas} "
                    f"sets={len(sol):>4} seconds={elapsed:.3f}"
                )
                rows.append(
                    {
                        "instance": inst.name,
                        "extension": "conflicts",
                        "param": args.conflict_pairs,
                        "conflict_seed": args.conflict_seed,
                        "seed": seed,
                        "algorithm": name,
                        "cost": sol_cost,
                        "feasible": is_feas,
                        "sets": len(sol),
                        "seconds": round(elapsed, 6),
                    }
                )

    if args.output_csv and rows:
        out_path = Path(args.output_csv)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not out_path.exists()
        with out_path.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            if write_header:
                writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()

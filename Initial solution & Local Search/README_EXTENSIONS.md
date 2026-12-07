# SCP Problem Extensions: A Multicover and B Conflicts

These four code files are **additions** to the team's standard SCP repository, not replacements.
Keep the team's `scp_reader.py` and `initial_sol.py` unchanged.

Files to copy into the same folder as the team's existing `.py` modules:
- `multicover.py`
- `conflicts.py`
- `main_extensions.py`
- `test_extensions.py` (optional regression tests)

Requirements: Python 3.10+ and standard library only.

## Run (from repository root)

```powershell
python main_extensions.py --instance instances/scp42.txt --extension both
python main_extensions.py --instance instances/scp42.txt --extension multicover --coverage 2
python main_extensions.py --instance instances/scp42.txt --extension conflicts --conflict-pairs 100 --seed 42
python test_extensions.py
```

Note: Depending on your installation, replace `python` with `py`.

## Definitions

**A Multicover:** minimize sum(c_j*x_j), subject to sum(a_ij*x_j) >= b_i for each element. The example uses b_i=2 for every element; feasible only if each element has at least b_i candidate covering subsets.

**B Conflicts:** minimize sum(c_j*x_j), subject to standard coverage and x_j+x_k<=1 for every incompatible pair (j,k). Synthetic pairs are sampled with seed 42. A known feasible standard-SCP cover is protected from internal conflicts to guarantee the extended instance has at least one feasible solution. Report this deliberate generation choice as an experimental assumption; it may make conflict scenarios easier than arbitrary conflict sets.

## Adaptations

- Feasibility: check each coverage threshold, or all conflicts.
- Construction: use cost/newly-met-coverage ratio, or choose only subsets compatible with current selection.
- Repair: restore missing coverage with the extended constraints; under conflicts, repair can fail because greedy choices may block all remaining coverage. `None` means failed greedy path, *not* proof of instance infeasibility.
- Local improvement: randomized add-then-drop and remove-and-repair, using extension-safe redundancy removal. For practical runtime, sample at most 100 add candidates and 50 remove candidates per pass; this is a sampled first-improvement search, not an exhaustive exploration of every neighbor.
- VNS shaking: remove k selected sets, reconstruct a complete solution, and apply local improvement; reset k after improvement.
- GRASP: multiple randomized restricted-candidate-list constructions followed by local improvement. Under conflicts, valid starts that fail are skipped and the preserved feasible witness is used as fallback.

These are **extension-specific, simplified implementations** of GRASP/VNS. They do not reuse every move of the original VND (`swap_1_1` / `swap_2_1`). This limitation should be disclosed when comparing performance against the standard algorithm. For strict apples-to-apples experimental comparison, port those moves too or make the same neighborhood selection in both implementations.

## Suggested experiments

- Compare both metaheuristics on at least 3 instances with several seeds, report mean cost, best cost, mean CPU time, and feasibility rate.
- A: b=1 as a consistency check, b=2 and optionally b=3 (when feasible). Higher b should not reduce the true optimum, but heuristic outputs are not necessarily monotone.
- B: pair counts e.g. 0, 50, 100, 250; fix seed and report the graph-generation rule. Compare costs only for the same exact graph (same instance + seed + pair count).
- Do not use best-known *standard SCP* costs as optimal benchmarks for these extensions; they are different optimization problems.
- Report CPU, seed, machine, iteration budgets and the possibility that a randomized construction can fail on a feasible conflicts instance.

# SCP Problem Extensions — Multicover and Conflicts

Two extensions of the standard Set Covering Problem (SCP) were implemented to investigate how additional constraints affect solution cost and computational performance.

The implementation is contained in `multicover.py` and `conflicts.py`, with `main_extensions.py` used to run the experiments and `test_extensions.py` for basic validation.

## 1. Multicover

In the standard SCP, each element must be covered at least once. Multicover requires a minimum number of coverings for each element.

The objective remains to minimize the total cost of the selected subsets.

**Coverage constraint:**

Σⱼ aᵢⱼ × xⱼ ≥ bᵢ

Here, bᵢ represents the minimum coverage requirement for element i.

The construction, feasibility checking, redundancy removal and repair procedures were adapted to preserve this requirement.

## 2. Conflicts

This extension introduces incompatible pairs of subsets that cannot be selected simultaneously.

**Conflict constraint:**

xⱼ + xₖ ≤ 1

Synthetic conflict pairs are generated using a fixed seed. A known feasible solution is protected from internal conflicts to ensure that the generated instance remains feasible.

The construction, feasibility checking, repair and local search procedures account for these incompatibilities.

## 3. Algorithms

Both extensions use adapted GRASP and VNS implementations.

GRASP generates randomized solutions through a restricted candidate list and improves them using local search.

VNS applies perturbations, repairs the resulting solution and performs local improvement to search for better solutions.

The extensions use Add-then-Drop and Remove-and-Repair operations with sampled candidate neighborhoods. They do not include all five neighborhood moves from the original VND implementation.

## 4. Running the Experiments

From the `Initial solution & Local Search` directory:

**Multicover:**

```powershell
python main_extensions.py --instance "../instances/scp42.txt" --extension multicover --coverage 2
```

**Conflicts:**

```powershell
python main_extensions.py --instance "../instances/scp42.txt" --extension conflicts --conflict-pairs 100 --conflict-seed 42
```

**Multiple random seeds and CSV output:**

```powershell
python main_extensions.py --instance "../instances/scp42.txt" --extension both --seeds 42 123 2026 --output-csv extensions_results.csv
```

**Validation tests:**

```powershell
python test_extensions.py
```

## 5. Experimental Evaluation

The extensions were initially evaluated on instances 4.2, 4.3 and 5.1, the same pilot instances used in our intermediate presentation.

Multicover was tested with coverage requirements of 1, 2 and 3. Conflicts was tested with 0, 100, 500 and 1,000 incompatible pairs.

The main performance indicators are solution cost, feasibility, selected subsets and execution time.

These initial experiments show that Multicover substantially increases solution costs, whereas the tested conflict configurations generally have a smaller effect.

The results are preliminary because each initial scenario was evaluated once. Additional repetitions are necessary for statistically reliable comparisons.
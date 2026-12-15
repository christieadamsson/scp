# Set Covering Problem (SCP)

Operations Management group project developed at the Faculty of Engineering of the University of Porto (FEUP).

The project investigates the Set Covering Problem using constructive heuristics, local search thorugh VND and imporvement through VNS and GRASP. The algorithms were implemented in Python and evaluated using OR-Library benchmark instances.

## 1. Problem Definition

The Set Covering Problem consists of selecting a combination of subsets that covers every element while minimizing the total selection cost.

Each subset has a positive cost and covers a given number of elements. A solution is feasible when every element is covered by at least one selected subset.

The objective is:

**Minimize Z = Σⱼ cⱼ × xⱼ**

Subject to:

**Σⱼ aᵢⱼ × xⱼ ≥ 1**, for every element i

Where cⱼ represents the cost of subset j, xⱼ indicates whether it is selected, and aᵢⱼ indicates whether subset j covers element i.

## 2. Implemented Methods

The solution was developed progressively, starting from a constructive heuristic and introducing more advanced optimization methods.

### Greedy Construction

An initial feasible solution is constructed by repeatedly selecting the subset with the lowest cost per newly covered element until all elemets are covered.

When several subsets have the same score, a tie-breaking rule prioritizes subsets covering less frequently represented elements.

### Redundancy Removal

After construction, unnecessary subsets are removed with a redundancy removal while preserving feasibility.

Two approaches were compared:

- **Greedy removal:** checks subsets in decreasing order of cost and removes them when possible.
- **Branch-and-bound removal:** explores combinations of redundant subsets to improve cost savings, subject to a computational time limit.

### Local Search

Five neighbourhood structures were implemented to improve feasible solutions:

- Add
- Swap 1–1
- Swap 1–2
- Swap 2–1
- Remove-and-Repair

The methods use a first-improvement strategy, accepting the first feasible move that reduce the total cost.

### Variable Neighbourhood Descent (VND)

VND combines the five neighbourhoods into a single improvement procedure.

The neighbourhoods are explored sequentially. Whenever an improvement is found, the search restarts from the first neighbourhood. The procedure stops when no neighbourhood can further improve the solution.

### Variable Neighbourhood Search (VNS)

VNS extends VND by introducing random perturbations to escape local optima.

The final shaking procedure removes randomly selected subsets, inserts new random subsets, repairs the solution and applies VND. Only improving solutions are accepted.

### GRASP Multi-Start with VNS

GRASP introduces randomness into the greedy construction through a Restricted Candidate List (RCL).

Several independent starting solutions are generated and improved using VNS. The lowest-cost solution is retained.

The final benchmark configuration uses five starts, α = 0.10 and VNS with a maximum shaking size of five and six iterations.

## 3. Problem Extensions

Two extensions were implemented to investigate the impact of additional constraints.

**Multicover:** Each element must be covered by at least a specified number of selected subsets.

**Conflicts:** Certain pairs of subsets are incompatible and cannot be selected simultaneously.

Both extensions preserve the original cost-minimization objective and use adapted GRASP and VNS implementations.

The extended methods use a smaller set of sampled neighbourhood operations than the standard SCP implementation.

Further implementation details are provided in `Initial solution & Local Search/README_EXTENSIONS.md`.

## 4. Project Structure

The repository is organized into two main directories.

```text
scp/
├── instances/
│   └── OR-Library benchmark instances
│
├── Initial solution & Local Search/
│   ├── scp_reader.py
│   ├── initial_sol.py
│   ├── moves.py
│   ├── local_search.py
│   ├── vnd.py
│   ├── vns.py
│   ├── grasp.py
│   │
│   ├── main_1st_sol.py
│   ├── main_local_search.py
│   ├── main_vnd.py
│   ├── main_vns.py
│   ├── main_grasp.py
│   │
│   ├── multicover.py
│   ├── conflicts.py
│   ├── main_extensions.py
│   ├── test_extensions.py
│   └── README_EXTENSIONS.md
│
└── README.md
```

The `main_*.py` files are used to execute the different methods and experimental comparisons.

## 5. Running the Algorithms

**Requirements:** Python 3.10 or later. No third-party Python packages are required for the core implementation.

Clone the repository:

```bash
git clone https://github.com/christieadamsson/scp.git
cd scp
```

Navigate to the source directory:

```bash
cd "Initial solution & Local Search"
```

**Greedy construction:**

```bash
python main_local_search.py
```
**Local search (compare moves):**

```bash
python main_local_search.py
```

**VND experiments:**

```bash
python main_vnd.py
```

**VNS experiments:**

```bash
python main_vns.py
```

**GRASP Multi-Start with VNS:**

```bash
python main_grasp.py 4.2 4.3 5.1
```

To run the GRASP Multi-Start benchmark on all available instances:

```bash
python main_grasp.py
```

**Multicover example:**

```bash
python main_extensions.py --instance "../instances/scp42.txt" --extension multicover --coverage 2
```

**Conflicts example:**

```bash
python main_extensions.py --instance "../instances/scp42.txt" --extension conflicts --conflict-pairs 100 --conflict-seed 42
```

**Extension validation tests:**

```bash
python test_extensions.py
```

Depending on the operating system, `python3` or `py` may be required instead of `python`.

## 6. Experimental Evaluation

The algorithms were evaluated using the 42 SCP benchmark instances provided through the OR-Library.

The main performance indicators were:

- Total solution cost
- Gap to the best-known solution
- Computational time
- Feasibility
- Solution quality across different algorithms and parameter settings

The experiments compared the initial greedy solution, redundancy removal procedures, individual neighbourhoods, VND, VNS and GRASP Multi-Start with VNS.

The problem extensions were evaluated separately on instances 4.2, 4.3 and 5.1.

The standard SCP benchmark results and the extension experiments are presented in the final project report.

## 7. Authors

Group 8 — Operations Management Project, FEUP

Christie Adamsson, Karolina Olejniczak, Guillaume Strabach, Hanna Svensson and Eduardo Vieira.

**Academic year:** 2026–2027
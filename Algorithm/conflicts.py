"""SCP extension B: incompatible pairs of selected subsets, GRASP + VNS.

Conflict scenarios are synthetic and seeded. The generator safeguards feasibility
by excluding conflicts between sets of one known feasible witness solution.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional

from initial_sol import greedy_heuristics, remove_redundant as exact_scp_remove_redundant
from scp_reader import Instance


@dataclass(frozen=True)
class Conflicts:
    instance: Instance
    pairs: frozenset[tuple[int, int]]
    witness: frozenset[int]

    def __post_init__(self):
        inst = self.instance
        for a, b in self.pairs:
            if not (0 <= a < b < inst.n):
                raise ValueError(f"Invalid conflict pair {(a, b)}")
        if not self.witness or not feasible_coverage(inst, set(self.witness)):
            raise ValueError("The witness must cover all elements")
        if any(a in self.witness and b in self.witness for a, b in self.pairs):
            raise ValueError("Conflicts forbid the provided witness")


def feasible_coverage(instance: Instance, selected: set[int]) -> bool:
    if any(not isinstance(j, int) or not 0 <= j < instance.n for j in selected):
        return False
    return all(any(j in selected for j in instance.covered_by[i]) for i in range(instance.m))


def make_random_conflicts(
    instance: Instance,
    n_pairs: int,
    seed: int = 42,
    witness_seed: Optional[int] = None,
) -> Conflicts:
    if n_pairs < 0:
        raise ValueError("n_pairs must be >= 0")
    witness_sets = exact_scp_remove_redundant(greedy_heuristics(instance), instance)
    witness = frozenset(witness_sets)
    max_pairs = instance.n * (instance.n - 1) // 2 - len(witness) * (len(witness) - 1) // 2
    if n_pairs > max_pairs:
        raise ValueError(f"At most {max_pairs} conflict pairs can coexist with witness")
    rng = random.Random(seed if witness_seed is None else seed)
    pairs: set[tuple[int, int]] = set()
    while len(pairs) < n_pairs:
        a, b = rng.sample(range(instance.n), 2)
        a, b = sorted((a, b))
        if a in witness and b in witness:
            continue
        pairs.add((a, b))
    return Conflicts(instance, frozenset(pairs), witness)


def neighbors(model: Conflicts) -> list[set[int]]:
    adj = [set() for _ in range(model.instance.n)]
    for a, b in model.pairs:
        adj[a].add(b)
        adj[b].add(a)
    return adj


def total_cost(model: Conflicts, selected: set[int]) -> int:
    return sum(model.instance.cost[j] for j in selected)


def is_feasible(model: Conflicts, selected: set[int]) -> bool:
    return (
        feasible_coverage(model.instance, selected)
        and not any(a in selected and b in selected for a, b in model.pairs)
    )


def repair(
    model: Conflicts,
    selected: set[int],
    rng: Optional[random.Random] = None,
    alpha: float = 0.0,
    adj: Optional[list[set[int]]] = None,
) -> Optional[set[int]]:
    """Greedy constrained repair with value-based RCL (alpha in [0.0, 1.0]).
    Returns None on a blocked partial cover; greedy failure does not prove infeasibility.
    """
    if not (0.0 <= alpha <= 1.0):
        raise ValueError("alpha must be between 0.0 and 1.0")
    inst = model.instance
    adj = adj if adj is not None else neighbors(model)
    sol = set(selected)
    if any(adj[j] & sol for j in sol):
        return None
    covered = set()
    for j in sol:
        covered.update(inst.covers[j])
    uncovered = set(range(inst.m)) - covered
    while uncovered:
        scored = []
        for j in range(inst.n):
            if j in sol or adj[j] & sol:
                continue
            gain = sum(i in uncovered for i in inst.covers[j])
            if gain:
                scored.append((inst.cost[j] / gain, -gain, j))
        if not scored:
            return None
        scored.sort()
        if rng is None or alpha == 0.0 or len(scored) == 1:
            j = scored[0][2]
        else:
            s_min = scored[0][0]
            s_max = scored[-1][0]
            limit = s_min + alpha * (s_max - s_min)
            rcl = [cand[2] for cand in scored if cand[0] <= limit]
            j = rng.choice(rcl if rcl else [scored[0][2]])
        sol.add(j)
        uncovered.difference_update(inst.covers[j])
    return sol


def remove_redundant(model: Conflicts, selected: set[int], time_limit: float = 0.005) -> set[int]:
    return exact_scp_remove_redundant(set(selected), model.instance, time_limit=time_limit)


def local_improve(
    model: Conflicts,
    initial: set[int],
    rng: random.Random,
    max_passes: int = 4,
    adj: Optional[list[set[int]]] = None,
) -> set[int]:
    adj = adj if adj is not None else neighbors(model)
    current = remove_redundant(model, initial)
    for _ in range(max_passes):
        improved = False
        additions = [j for j in range(model.instance.n) if j not in current and not adj[j] & current]
        rng.shuffle(additions)
        for j in additions[:100]:
            candidate = remove_redundant(model, current | {j})
            if total_cost(model, candidate) < total_cost(model, current):
                current, improved = candidate, True
                break
        if improved:
            continue
        drops = sorted(current)
        rng.shuffle(drops)
        for j in drops[:50]:
            candidate = repair(model, current - {j}, alpha=0.0, adj=adj)
            if candidate is None:
                continue
            candidate = remove_redundant(model, candidate)
            if total_cost(model, candidate) < total_cost(model, current):
                current, improved = candidate, True
                break
        if not improved:
            break
    return current


def solve_grasp(
    model: Conflicts,
    starts: int = 5,
    alpha: float = 0.10,
    seed: int = 42,
) -> set[int]:
    if starts < 1:
        raise ValueError("starts must be >= 1")
    rng = random.Random(seed)
    adj = neighbors(model)
    best = remove_redundant(model, set(model.witness))
    for _ in range(starts):
        initial = repair(model, set(), rng, alpha=alpha, adj=adj)
        if initial is None:
            continue
        candidate = local_improve(model, initial, rng, adj=adj)
        if total_cost(model, candidate) < total_cost(model, best):
            best = candidate
    assert is_feasible(model, best)
    return best


def variable_neighborhood_search(
    model: Conflicts,
    k_max: int = 5,
    max_iters: int = 6,
    alpha: float = 0.10,
    seed: int = 42,
) -> set[int]:
    if k_max < 1 or max_iters < 1:
        raise ValueError("k_max and max_iters must be positive")
    rng = random.Random(seed)
    adj = neighbors(model)
    best = local_improve(model, set(model.witness), rng, adj=adj)
    for _ in range(max_iters):
        k = 1
        while k <= k_max:
            if not best:
                break
            dropped = set(rng.sample(sorted(best), min(k, len(best))))
            shaken = repair(model, best - dropped, rng, alpha=alpha, adj=adj)
            if shaken is None:
                k += 1
                continue
            candidate = local_improve(model, shaken, rng, adj=adj)
            if total_cost(model, candidate) < total_cost(model, best):
                best, k = candidate, 1
            else:
                k += 1
    assert is_feasible(model, best)
    return best

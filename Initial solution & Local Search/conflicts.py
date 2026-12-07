"""SCP extension B: incompatible pairs of selected subsets, GRASP + VNS.

Conflict scenarios are synthetic and seeded. The generator safeguards feasibility
by excluding conflicts between sets of one known feasible witness solution.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional
from scp_reader import Instance
from initial_sol import greedy_heuristics, remove_redundant as standard_remove_redundant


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


def make_random_conflicts(instance: Instance, n_pairs: int, seed: int = 42) -> Conflicts:
    if n_pairs < 0:
        raise ValueError("n_pairs must be >= 0")
    witness = frozenset(standard_remove_redundant(greedy_heuristics(instance), instance))
    max_pairs = instance.n * (instance.n - 1) // 2 - len(witness) * (len(witness) - 1) // 2
    if n_pairs > max_pairs:
        raise ValueError(f"At most {max_pairs} conflict pairs can coexist with witness")
    rng = random.Random(seed)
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


def cost(model: Conflicts, selected: set[int]) -> int:
    return sum(model.instance.cost[j] for j in selected)


def feasible(model: Conflicts, selected: set[int]) -> bool:
    return (feasible_coverage(model.instance, selected) and
            not any(a in selected and b in selected for a, b in model.pairs))


def repair(model: Conflicts, selected: set[int], rng: Optional[random.Random] = None,
           rcl_size: int = 1, adj: Optional[list[set[int]]] = None) -> Optional[set[int]]:
    """Greedy constrained repair; returns None on a blocked partial cover.
    Important: greedy failure does not prove that the instance is infeasible.
    """
    if rcl_size < 1:
        raise ValueError("rcl_size must be >= 1")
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
        size = min(rcl_size, len(scored))
        j = scored[0][2] if rng is None or size == 1 else rng.choice(scored[:size])[2]
        sol.add(j)
        uncovered.difference_update(inst.covers[j])
    return sol


def remove_redundant(model: Conflicts, selected: set[int]) -> set[int]:
    inst = model.instance
    sol = set(selected)
    cv = [0] * inst.m
    for j in sol:
        for i in inst.covers[j]:
            cv[i] += 1
    for j in sorted(sol, key=lambda x: (-inst.cost[x], x)):
        if all(cv[i] >= 2 for i in inst.covers[j]):
            sol.remove(j)
            for i in inst.covers[j]:
                cv[i] -= 1
    return sol


def local_improve(model: Conflicts, initial: set[int], rng: random.Random,
                  max_passes: int = 4, adj: Optional[list[set[int]]] = None) -> set[int]:
    adj = adj if adj is not None else neighbors(model)
    current = remove_redundant(model, initial)
    for _ in range(max_passes):
        improved = False
        # One-add-then-drop, only if compatible with selected sets.
        additions = [j for j in range(model.instance.n) if j not in current and not adj[j] & current]
        rng.shuffle(additions)
        for j in additions[:100]:  # sample at most 100 candidates for large OR-Library instances
            candidate = remove_redundant(model, current | {j})
            if cost(model, candidate) < cost(model, current):
                current, improved = candidate, True
                break
        if improved:
            continue
        # Remove-and-repair, skipping failed repairs.
        drops = sorted(current)
        rng.shuffle(drops)
        for j in drops[:50]:
            candidate = repair(model, current - {j}, adj=adj)
            if candidate is None:
                continue
            candidate = remove_redundant(model, candidate)
            if cost(model, candidate) < cost(model, current):
                current, improved = candidate, True
                break
        if not improved:
            break
    return current


def solve_grasp(model: Conflicts, starts: int = 5, rcl_size: int = 3,
                seed: int = 42) -> set[int]:
    if starts < 1:
        raise ValueError("starts must be >= 1")
    rng = random.Random(seed)
    adj = neighbors(model)
    best = set(model.witness)
    for _ in range(starts):
        initial = repair(model, set(), rng, rcl_size, adj)
        if initial is None:
            continue  # Some randomized greedy paths hit a dead end.
        candidate = local_improve(model, initial, rng, adj=adj)
        if cost(model, candidate) < cost(model, best):
            best = candidate
    assert feasible(model, best)
    return best


def solve_vns(model: Conflicts, k_max: int = 4, max_iters: int = 8,
              seed: int = 42) -> set[int]:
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
            # Remove k selected sets, then rebuild a compatible full cover.
            dropped = set(rng.sample(sorted(best), min(k, len(best))))
            shaken = repair(model, best - dropped, rng, rcl_size=3, adj=adj)
            if shaken is None:
                k += 1
                continue
            candidate = local_improve(model, shaken, rng, adj=adj)
            if cost(model, candidate) < cost(model, best):
                best, k = candidate, 1
            else:
                k += 1
    assert feasible(model, best)
    return best

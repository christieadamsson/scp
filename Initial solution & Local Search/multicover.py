"""SCP extension A: minimum b_i-fold coverage, with GRASP and VNS.

Uses the team's zero-based scp_reader.Instance. No third-party dependencies.
Every subset covers any particular element at most once.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional
from scp_reader import Instance


@dataclass(frozen=True)
class Multicover:
    instance: Instance
    requirement: tuple[int, ...]

    def __post_init__(self):
        inst = self.instance
        if len(self.requirement) != inst.m:
            raise ValueError("Exactly one coverage requirement per element is required")
        if any(not isinstance(b, int) or b < 1 for b in self.requirement):
            raise ValueError("Coverage requirements must be positive integers")
        for i, b in enumerate(self.requirement):
            if b > len(set(inst.covered_by[i])):
                raise ValueError(f"Element {i+1}: required {b}, only {len(set(inst.covered_by[i]))} subsets available")


def make_uniform(instance: Instance, b: int = 2) -> Multicover:
    return Multicover(instance, (b,) * instance.m)


def cost(model: Multicover, selected: set[int]) -> int:
    return sum(model.instance.cost[j] for j in selected)


def counts(model: Multicover, selected: set[int]) -> list[int]:
    result = [0] * model.instance.m
    for j in selected:
        for i in model.instance.covers[j]:
            result[i] += 1
    return result


def feasible(model: Multicover, selected: set[int]) -> bool:
    inst = model.instance
    if any(not isinstance(j, int) or not 0 <= j < inst.n for j in selected):
        return False
    return all(c >= b for c, b in zip(counts(model, selected), model.requirement))


def repair(model: Multicover, selected: set[int], rng: Optional[random.Random] = None,
           rcl_size: int = 1) -> set[int]:
    """Complete a partial selection using cost/newly-met-coverage-unit ratio.
    RCL=1: deterministic greedy; RCL>1: randomized top-RCL choice.
    """
    if rcl_size < 1:
        raise ValueError("rcl_size must be >= 1")
    inst = model.instance
    sol = set(selected)
    cv = counts(model, sol)
    while True:
        unmet = {i for i in range(inst.m) if cv[i] < model.requirement[i]}
        if not unmet:
            return sol
        scored = []
        for j in range(inst.n):
            if j in sol:
                continue
            gain = sum(i in unmet for i in inst.covers[j])
            if gain:
                scored.append((inst.cost[j] / gain, -gain, j))
        if not scored:
            raise ValueError("Cannot meet the requested multi-coverage")
        scored.sort()
        size = min(rcl_size, len(scored))
        j = scored[0][2] if rng is None or size == 1 else rng.choice(scored[:size])[2]
        sol.add(j)
        for i in inst.covers[j]:
            cv[i] += 1


def remove_redundant(model: Multicover, selected: set[int]) -> set[int]:
    inst = model.instance
    sol = set(selected)
    cv = counts(model, sol)
    for j in sorted(sol, key=lambda x: (-inst.cost[x], x)):
        if all(cv[i] - 1 >= model.requirement[i] for i in inst.covers[j]):
            sol.remove(j)
            for i in inst.covers[j]:
                cv[i] -= 1
    return sol


def local_improve(model: Multicover, initial: set[int], rng: random.Random,
                  max_passes: int = 4) -> set[int]:
    """First-improvement: add-then-drop and remove-and-repair neighborhoods."""
    current = remove_redundant(model, initial)
    inst = model.instance
    for _ in range(max_passes):
        improved = False
        # Add-then-drop: an added subset can make several old ones redundant.
        additions = [j for j in range(inst.n) if j not in current]
        rng.shuffle(additions)
        for j in additions[:100]:  # sample at most 100 candidates for large OR-Library instances
            candidate = remove_redundant(model, current | {j})
            if cost(model, candidate) < cost(model, current):
                current, improved = candidate, True
                break
        if improved:
            continue
        # Drop-then-repair: remove one selected set and greedily restore coverage.
        removals = sorted(current)
        rng.shuffle(removals)
        for j in removals[:50]:
            candidate = remove_redundant(model, repair(model, current - {j}))
            if cost(model, candidate) < cost(model, current):
                current, improved = candidate, True
                break
        if not improved:
            break
    return current


def solve_grasp(model: Multicover, starts: int = 5, rcl_size: int = 3,
                seed: int = 42) -> set[int]:
    if starts < 1:
        raise ValueError("starts must be >= 1")
    rng = random.Random(seed)
    best = None
    for _ in range(starts):
        initial = remove_redundant(model, repair(model, set(), rng, rcl_size))
        candidate = local_improve(model, initial, rng)
        if best is None or cost(model, candidate) < cost(model, best):
            best = candidate
    assert best is not None and feasible(model, best)
    return best


def solve_vns(model: Multicover, k_max: int = 4, max_iters: int = 8,
              seed: int = 42) -> set[int]:
    if k_max < 1 or max_iters < 1:
        raise ValueError("k_max and max_iters must be positive")
    rng = random.Random(seed)
    current = local_improve(model, repair(model, set()), rng)
    for _ in range(max_iters):
        k = 1
        while k <= k_max:
            if not current:
                break
            removed = set(rng.sample(sorted(current), min(k, len(current))))
            shaken = remove_redundant(model, repair(model, current - removed, rng, rcl_size=3))
            candidate = local_improve(model, shaken, rng)
            if cost(model, candidate) < cost(model, current):
                current = candidate
                k = 1
            else:
                k += 1
    assert feasible(model, current)
    return current

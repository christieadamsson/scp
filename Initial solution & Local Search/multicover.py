"""SCP extension A: minimum b_i-fold coverage, with GRASP and VNS.

Uses the team's zero-based scp_reader.Instance. No third-party dependencies.
Every subset covers any particular element at most once.
"""
from __future__ import annotations

import random
import time
from collections import Counter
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
                raise ValueError(
                    f"Element {i + 1}: required {b}, only {len(set(inst.covered_by[i]))} subsets available"
                )


def make_uniform(instance: Instance, b: int = 2) -> Multicover:
    return Multicover(instance, (b,) * instance.m)


def total_cost(model: Multicover, selected: set[int]) -> int:
    return sum(model.instance.cost[j] for j in selected)


def counts(model: Multicover, selected: set[int]) -> list[int]:
    result = [0] * model.instance.m
    for j in selected:
        for i in model.instance.covers[j]:
            result[i] += 1
    return result


def is_feasible(model: Multicover, selected: set[int]) -> bool:
    inst = model.instance
    if any(not isinstance(j, int) or not 0 <= j < inst.n for j in selected):
        return False
    return all(c >= b for c, b in zip(counts(model, selected), model.requirement))


def repair(
    model: Multicover,
    selected: set[int],
    rng: Optional[random.Random] = None,
    alpha: float = 0.0,
) -> set[int]:
    """Complete a partial selection using cost/newly-met-coverage-unit ratio
    and value-based RCL controlled by alpha in [0.0, 1.0].
    """
    if not (0.0 <= alpha <= 1.0):
        raise ValueError("alpha must be between 0.0 and 1.0")
    inst = model.instance
    req = model.requirement
    sol = set(selected)
    cv = counts(model, sol)
    while True:
        unmet = {i for i in range(inst.m) if cv[i] < req[i]}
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
        if rng is None or alpha == 0.0 or len(scored) == 1:
            j = scored[0][2]
        else:
            s_min = scored[0][0]
            s_max = scored[-1][0]
            limit = s_min + alpha * (s_max - s_min)
            rcl = [cand[2] for cand in scored if cand[0] <= limit]
            j = rng.choice(rcl if rcl else [scored[0][2]])
        sol.add(j)
        for i in inst.covers[j]:
            cv[i] += 1


def _remove_redundant_greedy(model: Multicover, selected: set[int]) -> set[int]:
    inst = model.instance
    req = model.requirement
    sol = set(selected)
    cv = counts(model, sol)
    for j in sorted(sol, key=lambda x: (-inst.cost[x], x)):
        if all(cv[i] - 1 >= req[i] for i in inst.covers[j]):
            sol.remove(j)
            for i in inst.covers[j]:
                cv[i] -= 1
    return sol


def _find_groups(order: list[int], crit: dict[int, set[int]]) -> list[list[int]]:
    groups, done = [], set()
    for first in order:
        if first in done:
            continue
        group, todo = {first}, [first]
        while todo:
            j = todo.pop()
            for k in order:
                if k not in group and crit[j] & crit[k]:
                    group.add(k)
                    todo.append(k)
        done |= group
        groups.append([j for j in order if j in group])
    return groups


def _best_removal(
    group: list[int],
    crit: dict[int, set[int]],
    cv: list[int],
    model: Multicover,
    start: list[int],
    deadline: float,
) -> list[int]:
    inst = model.instance
    req = model.requirement
    best, best_saving = list(start), sum(inst.cost[j] for j in start)
    nodes, stop = 0, False

    def search(i: int, saving: int, remaining: int, removed: list[int]) -> None:
        nonlocal best, best_saving, nodes, stop
        nodes += 1
        if nodes % 1000 == 0 and time.perf_counter() > deadline:
            stop = True
        if stop or saving + remaining <= best_saving:
            return
        if i == len(group):
            best, best_saving = list(removed), saving
            return
        j = group[i]
        if all(cv[e] - 1 >= req[e] for e in crit[j]):
            for e in crit[j]:
                cv[e] -= 1
            search(i + 1, saving + inst.cost[j], remaining - inst.cost[j], removed + [j])
            for e in crit[j]:
                cv[e] += 1
        search(i + 1, saving, remaining - inst.cost[j], removed)

    search(0, 0, sum(inst.cost[j] for j in group), [])
    return best


def remove_redundant(model: Multicover, selected: set[int], time_limit: float = 0.005) -> set[int]:
    inst = model.instance
    req = model.requirement
    sol = set(selected)
    cv = counts(model, sol)
    old_removed = sol - _remove_redundant_greedy(model, sol)

    order = sorted(
        (j for j in sol if all(cv[i] - 1 >= req[i] for i in inst.covers[j])),
        key=lambda j: inst.cost[j],
        reverse=True,
    )
    covered_by_redundant = Counter(e for j in order for e in inst.covers[j])
    crit = {j: {e for e in inst.covers[j] if cv[e] - covered_by_redundant[e] < req[e]} for j in order}

    deadline = time.perf_counter() + time_limit
    to_remove: list[int] = []
    for group in _find_groups(order, crit):
        start = [j for j in group if j in old_removed]
        to_remove += _best_removal(group, crit, cv, model, start, deadline)

    return sol - set(to_remove)


def local_improve(
    model: Multicover,
    initial: set[int],
    rng: random.Random,
    max_passes: int = 4,
) -> set[int]:
    """First-improvement: add-then-drop and remove-and-repair neighborhoods."""
    current = remove_redundant(model, initial)
    inst = model.instance
    for _ in range(max_passes):
        improved = False
        additions = [j for j in range(inst.n) if j not in current]
        rng.shuffle(additions)
        for j in additions[:100]:
            candidate = remove_redundant(model, current | {j})
            if total_cost(model, candidate) < total_cost(model, current):
                current, improved = candidate, True
                break
        if improved:
            continue
        removals = sorted(current)
        rng.shuffle(removals)
        for j in removals[:50]:
            candidate = remove_redundant(model, repair(model, current - {j}, alpha=0.0))
            if total_cost(model, candidate) < total_cost(model, current):
                current, improved = candidate, True
                break
        if not improved:
            break
    return current


def solve_grasp(
    model: Multicover,
    starts: int = 5,
    alpha: float = 0.10,
    seed: int = 42,
) -> set[int]:
    if starts < 1:
        raise ValueError("starts must be >= 1")
    rng = random.Random(seed)
    best = None
    for _ in range(starts):
        initial = remove_redundant(model, repair(model, set(), rng, alpha=alpha))
        candidate = local_improve(model, initial, rng)
        if best is None or total_cost(model, candidate) < total_cost(model, best):
            best = candidate
    assert best is not None and is_feasible(model, best)
    return best


def variable_neighborhood_search(
    model: Multicover,
    k_max: int = 5,
    max_iters: int = 6,
    alpha: float = 0.10,
    seed: int = 42,
) -> set[int]:
    if k_max < 1 or max_iters < 1:
        raise ValueError("k_max and max_iters must be positive")
    rng = random.Random(seed)
    current = local_improve(model, repair(model, set(), alpha=0.0), rng)
    for _ in range(max_iters):
        k = 1
        while k <= k_max:
            if not current:
                break
            removed = set(rng.sample(sorted(current), min(k, len(current))))
            shaken = remove_redundant(model, repair(model, current - removed, rng, alpha=alpha))
            candidate = local_improve(model, shaken, rng)
            if total_cost(model, candidate) < total_cost(model, current):
                current = candidate
                k = 1
            else:
                k += 1
    assert is_feasible(model, current)
    return current

"""Toy model for the 2026-12 critique (docs/research/critique-2026-12.md).

Not a preregistered experiment and not the FRONTIER runner. A few hundred
lines of numpy that isolate one question each:

  dp      Exact Bayes-optimal value vs greedy posterior mean on tiny instances
          (does "one-step look-ahead is optimal" survive a hard budget?).
  prior   Round-robin, Thompson (cost/p index, as in frontier-sched), greedy
          posterior mean and a variant that learns one temperature for
          all hints from outcomes, with a correct
          prior and with catalog-like confidently wrong hints.
  cost    Same policies when generation, not verification, dominates cost
          and failed attempts cost more than successes (the LLM case).

    python research/exploratory/critique-2026-12/toy_allocation.py all

Every arm is a task with a per-attempt success probability p; a success
retires the task (reward 1). Attempts are i.i.d. Bernoulli(p) given p.
"""

from __future__ import annotations

import itertools
import json
import sys
from functools import lru_cache

import numpy as np

# ---------------------------------------------------------------- exact DP


def dp_compare(n_instances: int = 300, seed: int = 1) -> dict:
    """3 tasks, Beta(a_i, b_i) priors, T unit-cost attempts. Returns how often
    greedy (highest posterior mean) is optimal and its worst relative gap."""
    rng = np.random.default_rng(seed)
    worst, n_opt, gaps = 0.0, 0, []
    for _ in range(n_instances):
        ab = [(float(rng.choice([0.2, 0.5, 1, 2])), float(rng.choice([0.2, 0.5, 1, 2, 5]))) for _ in range(3)]
        T = int(rng.integers(2, 9))

        def mean(i, f):
            a, b = ab[i]
            return a / (a + b + f)

        @lru_cache(maxsize=None)
        def V(state, t):  # state: per task failures, or -1 if solved
            if t == 0:
                return 0.0
            best = 0.0
            for i, f in enumerate(state):
                if f < 0:
                    continue
                p = mean(i, f)
                s_ok = state[:i] + (-1,) + state[i + 1:]
                s_no = state[:i] + (f + 1,) + state[i + 1:]
                best = max(best, p * (1 + V(s_ok, t - 1)) + (1 - p) * V(s_no, t - 1))
            return best

        @lru_cache(maxsize=None)
        def G(state, t):  # greedy, ties to lowest index
            if t == 0:
                return 0.0
            live = [(mean(i, f), -i, i) for i, f in enumerate(state) if f >= 0]
            if not live:
                return 0.0
            _, _, i = max(live)
            f, p = state[i], mean(i, state[i])
            return p * (1 + G(state[:i] + (-1,) + state[i + 1:], t - 1)) + (1 - p) * G(state[:i] + (f + 1,) + state[i + 1:], t - 1)

        v, g = V((0, 0, 0), T), G((0, 0, 0), T)
        gap = (v - g) / v if v > 0 else 0.0
        gaps.append(gap)
        n_opt += gap < 1e-12
        worst = max(worst, gap)
    return {"instances": n_instances, "greedy_optimal_share": n_opt / n_instances,
            "mean_relative_gap": float(np.mean(gaps)), "worst_relative_gap": worst}


# ---------------------------------------------------------------- campaign sim


def make_world(rng, kind: str, n: int = 34):
    """Returns (true p, hint m). 'calibrated': p ~ Beta(2m, 2(1-m)) given m, so
    the policies' prior is the true one. 'catalog': hints shaped like catalog
    v2 (13 low, 7 mid, 3 at 0.92-0.98, 11 at 0.999), with 3 of the 0.999 tasks
    and 5 of the low ones dead, and low-hint solvable tasks drawn like
    mid-difficulty ones (the probe's zero count is uninformative)."""
    if kind == "calibrated":
        m = np.clip(rng.choice([0.001, 0.2, 0.5, 0.8, 0.999], size=n), 1e-3, 1 - 1e-3)
        p = rng.beta(2 * m, 2 * (1 - m))
        return p, m
    m = np.array([0.001] * 13 + [0.723] * 7 + [0.924, 0.924, 0.979] + [0.999] * 11)
    p = np.empty(n)
    p[:13] = rng.beta(0.6, 1.2, 13)          # low hint: genuinely mixed
    p[8:13] = 0.0                             # 5 dead among the low hints
    p[13:23] = rng.beta(1.0, 1.0, 10)
    p[23:31] = rng.beta(2.0, 0.6, 8)
    p[31:] = 0.0                              # 3 confident-hint dead tasks
    return p, m



T_GRID = np.linspace(0.05, 1.0, 20)


def tempered_hints(m, fails, solved, tried, k):
    """MAP logit-temperature for the hints given the beta-geometric marginal
    likelihood of each tried task's history (f failures, then solved or not)."""
    from math import lgamma
    lg = np.vectorize(lgamma)
    logit = np.log(m / (1 - m))
    sel = tried > 0
    if not sel.any():
        return m
    best_t, best_ll = 1.0, -np.inf
    for t in T_GRID:
        mt = np.clip(1 / (1 + np.exp(-t * logit[sel])), 1e-3, 1 - 1e-3)
        a, b, f = k * mt, k * (1 - mt), fails[sel]
        # log B(a + s, b + f) - log B(a, b), s = 1 if solved
        s_ = solved[sel].astype(float)
        ll = (lg(a + s_) + lg(b + f) - lg(a + b + s_ + f)) - (lg(a) + lg(b) - lg(a + b))
        ll = ll.sum() - 2.0 * (np.log(t)) ** 2  # weak log-normal prior on t
        if ll > best_ll:
            best_t, best_ll = t, ll
    return np.clip(1 / (1 + np.exp(-best_t * logit)), 1e-3, 1 - 1e-3)


def run_campaign(p, m, policy, budget, rng, gen_cost, ver_cost, fail_mult, k=2.0):
    """Charges gen_cost (x fail_mult on failure) + ver_cost per attempt.
    A task's observed mean cost feeds the index, as in frontier-sched."""
    n = len(p)
    fails = np.zeros(n)
    solved = np.zeros(n, bool)
    cost_sum = np.zeros(n)
    cost_n = np.zeros(n)
    spent, rr_next, solves = 0.0, 0, 0
    pool_s = pool_n = 0.0
    while True:
        live = np.flatnonzero(~solved)
        if live.size == 0:
            break
        a = k * m[live]
        b = k * (1 - m[live]) + fails[live]
        if policy == "pooled":
            # Learn one calibration temperature t for all hints from every
            # outcome so far (m' = sigmoid(t * logit(m)), t on a grid, MAP
            # with a weak prior centred on t = 1), then act greedily. Failures
            # on confident high hints lower t, which also lifts the low tail.
            mm = tempered_hints(m, fails, solved, cost_n, k)[live]
            a = k * mm
            b = k * (1 - mm) + fails[live]
        mean_c = np.where(cost_n[live] > 0, cost_sum[live] / np.maximum(cost_n[live], 1),
                          (cost_sum.sum() / cost_n.sum()) if cost_n.sum() else gen_cost + ver_cost)
        if policy == "rr":
            i = live[np.searchsorted(live, rr_next % n) % live.size]
            rr_next = i + 1
        elif policy == "thompson":
            i = live[np.argmin(mean_c / np.maximum(rng.beta(a, b), 1e-9))]
        else:  # greedy posterior mean ("greedy"), also used by "pooled"
            i = live[np.argmin(mean_c / (a / (a + b)))]
        ok = rng.random() < p[i]
        c = gen_cost * (1 if ok else fail_mult) + ver_cost
        if spent + c > budget:
            break
        spent += c
        cost_sum[i] += c
        cost_n[i] += 1
        if ok:
            solved[i] = True
            solves += 1
        else:
            fails[i] += 1
    return solves


def campaign_table(kind, gen_cost, ver_cost, fail_mult, budgets_per_task=(1, 3, 8), seeds=400):
    pols = ("rr", "thompson", "greedy", "pooled")
    out = {}
    for bpt in budgets_per_task:
        res = {q: [] for q in pols}
        for s in range(seeds):
            world_rng = np.random.default_rng(10_000 + s)
            p, m = make_world(world_rng, kind)
            budget = bpt * len(p) * (gen_cost + ver_cost)
            for q in pols:
                res[q].append(run_campaign(p, m, q, budget, np.random.default_rng([s, 7]), gen_cost, ver_cost, fail_mult))
        rr = np.array(res["rr"], float)
        row = {"rr_mean": round(float(rr.mean()), 2)}
        for q in pols[1:]:
            d = np.array(res[q], float) - rr
            row[q + "_minus_rr"] = f"{d.mean():+.2f} +/- {1.96 * d.std(ddof=1) / np.sqrt(seeds):.2f}"
        out[f"{bpt}_attempts_per_task"] = row
    return out


def main(which: str) -> None:
    out = {}
    if which in ("dp", "all"):
        out["dp"] = dp_compare()
    if which in ("prior", "all"):
        # Verification-dominated cost, as in exp-010..013 (V ~ 11 x G).
        out["prior_calibrated"] = campaign_table("calibrated", 1.0, 11.0, 1.0)
        out["prior_catalog_like"] = campaign_table("catalog", 1.0, 11.0, 1.0)
    if which in ("cost", "all"):
        # Generation-dominated cost, failures 2x dearer (Su et al. 2505.00127).
        out["cost_llm_like_catalog"] = campaign_table("catalog", 10.0, 1.0, 2.0)
        out["cost_llm_like_calibrated"] = campaign_table("calibrated", 10.0, 1.0, 2.0)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")

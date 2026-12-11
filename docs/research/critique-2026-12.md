# Critique of FRONTIER's claims and concepts (2026-12)

Status: **review, not a result.** Written 2026-12-11, after exp-013, while
Stage 2 waits for a provider key. It challenges every substantive claim in
the README, [`scope.md`](scope.md), the literature and calibration notes and
the results of exp-000 to exp-013, checks them against outside work, and
runs a few cheap, **exploratory** checks that need no API key. Nothing here
is preregistered, no frozen verdict changes, and no code or published result
was edited. The checks and their inputs are in
[`research/exploratory/critique-2026-12/`](../../research/exploratory/critique-2026-12/README.md).

Access date for all sources: 2026-12-11. A source listed in §9 was read
(abstract or body, as stated); anything else is marked UNVERIFIED.

## 1. Summary

1. **Under a correct prior, the allocation problem has a known optimal
   rule, and it is greedy, not exploratory.** A task that retires on its
   first success and whose posterior success rate falls with every failure
   is a *deteriorating* bandit arm. For those, Gittins (1979, §5 and §10)
   shows that the one-step look-ahead rule is optimal. An exact dynamic
   program on 300 small instances with a hard budget agrees (greedy optimal
   in 300 of 300, §5.1). So any gap between adaptive allocation and
   round-robin is a statement about **the prior**, not about the cleverness
   of the policy, and Thompson sampling's randomness is useful here only as
   a hedge against a wrong prior.
2. **The hint is a coarse, overconfident estimator.** `probe_hint` maps the
   number of visible-example hits *k* in 200 probe samples through
   1 − (1 − k/200)^256 and clips to [0.001, 0.999]. It can take only five
   values (0.001, 0.723, 0.924, 0.979, 0.999). All 13 low-tail tasks are
   tasks with **zero** probe hits, and a zero count in 200 samples is
   consistent with a per-attempt success rate anywhere from 0 to about 0.98.
   The "pessimistic low tail" that exp-013 identified is therefore mostly an
   estimator artefact, not a property of the tasks.
3. **Fixing the estimator, with no tuned parameter, does about as well as
   exp-013's best tempering.** Replacing k/200 by the Jeffreys estimate
   (k + 0.5)/201 moves every zero-hit hint from 0.001 to 0.471 and leaves
   everything else nearly unchanged. On the exp-013 seeds, hinted Thompson
   against round-robin goes from −0.84 to **−0.34 [−0.56, −0.13]** at
   1,320 CU and from −0.64 to −0.10 [−0.27, +0.06] at 2,640 CU, while
   keeping +2.28 at 330 CU (§5.3). exp-013's tuned HL cell gave −0.25,
   −0.07 and +2.53. The gap is narrowed, not closed.
4. **"Confident hints on dead problems" is not the main real-task failure
   mode under measured cost.** Counted by *compute* instead of *attempts*,
   dead tasks take 40% of hinted Thompson's budget at 1,320 CU against 35%
   for round-robin; most of hinted Thompson's extra dead-task attempts are
   reused rejections that cost about 0.2 CU each. The larger shift is
   **starvation of low-hint solvable tasks**: 11% of compute against 30%
   (§5.2). The README's takeaway 2 and exp-013's 53% attempt-share headline
   overstate the dead-task story.
5. **A November 2026 paper already reports the core single-step
   finding.** Bae (arXiv 2611.06372) finds, on public math, code and proof
   samples, that the prior's quality rather than the policy decides whether
   adaptive allocation beats round-robin; that without a good prior no
   tested policy beats round-robin; that the gain vanishes at prior rank
   correlations of about 0.3–0.55; and that tempering the prior avoids
   losses. Catalog v2's hint has a Spearman correlation of **0.41** with
   the calibration success rate, inside that break-even band. exp-010 to
   exp-013 are a careful, audited replication of that pattern, not a new
   effect.
6. **The cost structure will invert in Stage 2.** In every measured-cost
   experiment, verification is 85–90% of compute (V ≈ 11 CU against
   G ≈ 0.2–2.6 CU per attempt). With an LLM writing code, a call at the
   plan's price points costs roughly 10× to 1,000× more than a sandboxed
   check (§3.4). The cost-specific findings will not transfer. A toy model
   with LLM-like costs suggests the prior effect does: a bad prior still
   loses at moderate budget, and the scarce-budget gain gets larger (§5.4).
7. **The statistics describe seed noise on one fixed catalog.** All
   intervals bootstrap over seeds with the 34 tasks fixed, and the
   allocation story is driven by a handful of tasks (3 high-hint dead, 8
   zero-hit solvable). exp-010 to exp-013 iterated on the same catalog,
   with each design chosen after seeing the previous result. Fresh seeds do
   not protect against tuning to the tasks.
8. **The dependency result (exp-007) is real but its baseline is weak.**
   Round-robin is blind to structure, and the static hint index gets almost
   all of the gain. The comparison that would show the value of
   *adaptivity* on DAGs is against a structure-aware fixed policy, which has
   not been run.

## 2. Claim inventory and ratings

Ratings: **holds** (survives the challenge as stated); **holds, narrowly**
(true for the setting tested, but the wording reaches further); **weak**
(the evidence supports a smaller or different claim); **untested**.

| # | Claim (where) | Rating | Main challenge |
|---|---|---|---|
| C1 | Adaptive allocation helps most when budget is scarce (README takeaway 1; exp-004, exp-010, exp-013) | **Holds** | Matches outside work: UAB (2605.26849) gains most at N = 2–4; Zuo et al. report the largest gains at small budgets; Bae's inverted-U analysis explains why. At ~1 attempt per task the prior decides which tasks are tried at all. |
| C2 | At moderate single-step budgets hinted Thompson loses to round-robin (exp-010 to exp-013, four replications) | **Holds, narrowly** | Replicated over seeds, never over tasks. It is a property of this catalog's hint (ρ = 0.41), as Bae's threshold predicts, not of adaptive allocation. |
| C3 | The loss comes mostly from the pessimistic low tail of the hint prior (exp-013) | **Holds, reinterpreted** | The low tail is the zero-count case of a five-level estimator. A Jeffreys estimate removes most of the loss without tuning (§5.3). The README's "the hint miscalibration is the catalog's, by design" is true of the high-hint dead tasks, not of the low tail. |
| C4 | Confident hints on unsolvable problems are the main failure mode (README takeaway 2; exp-002) | **Weak** on real tasks | True in the simulator (exp-002). On real tasks under measured cost the dead-task compute gap is 5 points; the low-hint starvation gap is 18 points (§5.2). |
| C5 | Hints and learning interact; hinted Thompson beats both the static index and hint-free Thompson at scarce budget (takeaway 2) | **Holds** | Consistent with the Gittins argument: with a good-enough prior, greedy and Thompson tie at 330 CU (+2.35 vs +2.44); with a wrong prior, Thompson's sampling hedges (§5.3). |
| C6 | On dependency-structured tasks hinted Thompson more than doubles round-robin's yield (exp-007, exp-008, exp-010) | **Holds, narrowly** | Round-robin is structure-blind; greedy_prior gets +4.26 of +4.44. Catalog v3, its trap routes and its hints were all written by the project. LEVER (2610.11862) already does cost-aware search over AND/OR proof graphs with LLM priors. |
| C7 | Under measured cost the stronger suite costs ~0.5 true solves, not 4; fail-fast's benefit was a charge artefact (exp-009, exp-009L, exp-010) | **Holds** for this worker and host | The measured constants are one Windows host's; Linux's fixed cost is ~4.8× smaller and was never used as a charge. The finding is about a regime (V ≫ G) that an LLM worker will not be in. |
| C8 | 85–90% of compute is verification (exp-010) | **Holds, narrowly** | A fact about DSL generation at 0.01 CU per sample. For LLM workers it will be closer to 0.1–10% (§3.4). |
| C9 | A 2% per-check false-positive rate makes 8–25% of accepted results false; more attempts amplify it (exp-001) | **Holds; prior art** | Stroebl et al. (2411.17501) show the same ceiling; Bae finds 2% false acceptance cuts the allocation gain by ~40%. Already acknowledged in the literature review. |
| C10 | Suite v2 gives zero false solves (exp-006, exp-008, exp-010 to exp-013) | **Holds, narrowly** | Zero false solves of *DSL programs* on *project-written* tasks. LLM code fails differently (EvalPlus, HardTests); it is not evidence for Stage 2's verifier. |
| C11 | Infrastructure details can silently bias comparisons (takeaway 4; errata) | **Holds** | Well documented. One more instance is in §4.2: the attempt-share metric. |
| C12 | H1-sim rejected under the frozen rule (exp-000) | **Holds** | The simulator draws i.i.d. Bernoulli attempts given a Beta(α, β) task rate. Real repeated samples are correlated (§3.5), so the simulator overstates the information per attempt. |
| C13 | "Cheaper tokens vs cheaper research" bound (scope.md) | **Holds** as algebra | With an LLM worker, g (generation's share) will be large, so the bound is loose and H2's potential is larger than the DSL numbers suggest. Measure g in Stage 2 before using the bound. |
| C14 | Candidate contribution: "a tested combination applied to dependency-structured evidence graphs, with full-system accounting" (scope.md, literature review §7) | **Weak** for single-step allocation; **open** for the rest | Bae (2611.06372) covers single-step prior-vs-policy; DynScaling, UAB, Damani et al. and Zuo et al. cover allocation across queries. What remains distinctive: the audited, replayable harness; verification cost and reused rejections inside the allocation problem; and dependency structure, if a structure-aware baseline is beaten. |
| C15 | H1 with LLM workers | **Untested** | See §7 for what Stage 2 must measure before its result can be interpreted. |

## 3. Challenges to the underlying concepts

### 3.1 What the optimal policy is, and what that implies

The objective is the number of tasks solved under a hard budget. An attempt
on task *i* costs *c_i* and succeeds with unknown probability *p_i*; a
success retires the task. With a Beta prior, every failure lowers the
posterior mean, and the only other transition is retirement. In Gittins'
terms the arm is deteriorating: its index equals its immediate expected
reward rate, *E[p_i]/c_i*, and Gittins (1979) states that in this case "the
one-step look-ahead policy is optimal", and gives a search problem with
Beta-Bernoulli arms whose reward comes from a first success as an example
(§10). Banks and Sundaram (1992) give a related class with myopic optimal
strategies.

Two caveats: Gittins' theorem is for discounted, infinite-horizon problems
with independent arms, and a hard budget is a knapsack constraint. The exact
dynamic program in §5.1 checks the finite-budget case with unit costs: the
greedy posterior-mean rule matched the optimum in every one of 300 random
three-task instances (mean gap 0, to rounding). It does not check unequal
costs or dependency structure.

Consequences:

- The repository's `thompson` is a *sampled* version of this index (it
  minimises sampled cost/p over approaches). With a correct prior it should
  be no better than the deterministic index, and the toy model in §5.4
  agrees (+1.49 against +1.74 at three attempts per task).
- **Exploration has no value of its own here**; it is insurance against a
  wrong prior. That reframes exp-010 to exp-013: the moderate-budget loss is
  the cost of a wrong prior, and the fixes tried (cost-blind index,
  per-novel cost, tempering) are all, in effect, prior repairs.
- The `oracle_index` is correctly labelled "not an upper bound". A proper
  Bayes benchmark is computable: run the greedy posterior-mean index with
  the prior *the data actually support* (for example, a hint-to-rate
  calibration fitted on calibration seeds). That gives a ceiling for "what a
  perfect use of this hint would achieve".
- Prior sensitivity is a known property of Thompson sampling: Liu and Li
  (2016) prove that frequentist regret grows as √(T/p) when the true model
  has small prior mass p, with matching lower bounds. A hint of 0.001 with
  prior strength 2 is Beta(0.002, 1.998): it puts almost no mass where the
  truth is.

### 3.2 The hint

From `python/frontier_py/realtasks/worker.py`: the hint is
1 − (1 − k/200)^256, clipped to [0.001, 0.999], where *k* counts probe
samples that reproduce the visible examples. Three things follow.

1. **Five values only.** k = 0, 1, 2, 3 and ≥ 4 give 0.001, 0.723, 0.924,
   0.979 and 0.999. The exp-013 "tails" are k = 0 and k ≥ 3.
2. **The zero count is uninformative.** With 200 samples and k = 0, the
   usual 95% upper bound on the per-sample rate is about 3/200. Pushed
   through the 256-sample transform, that is an attempt success rate up to
   about 0.98. Catalog v2's zero-hit tasks include `count_odd`
   (p̂ = 0.72), `sum_squares` (0.285) and `max_abs` (0.25), each labelled
   0.001. The plug-in estimate turns "we could not tell" into "almost
   certainly impossible", and prior strength 2 lets that dominate.
3. **The hint predicts the wrong event.** It estimates P(visible pass), not
   P(correct). That is intended for the trap tasks (`count_above_7`,
   `noisy_sum`, `hashed_bucket`, `sum_negatives` overfit the visible
   examples), and it is a fair model of a real difficulty signal. It means
   the high-tail error is *structural* (no amount of probing fixes it),
   while the low-tail error is *statistical* (more probes, or a better
   estimator, fix it). exp-013 tempered both the same way.

Rank correlation between hint and p̂ over all 34 tasks is 0.41 (0.56 over
the 26 live ones). Bae's break-even for Thompson is ρ ≈ 0.3–0.4, and near
0.55 for a myopic index. That predicts what exp-010 to exp-013 found: a gain
where the prior's ranking matters most (scarce budget), small losses where
it doesn't. Note that the Jeffreys fix leaves the ranks unchanged and still
removes most of the loss: with a per-task Beta prior, **calibration**, not
only ranking, matters. That is a point Bae's rank-based analysis does not
cover, and FRONTIER could make it properly.

### 3.3 What "waste on dead tasks" measures

`high_dead_share` and `dead_share` count attempts. A reused rejection is an
attempt that is not re-verified, so on a cheap dead task it costs only its
generation charge (about 0.2 CU, against about 11.6 CU for a verified
attempt). Hinted Thompson's 179 attempts per run at 1,320 CU include about
76 reused rejections. The comparison that matters for yield is compute, and
§5.2 shows it tells a different story. P1 of exp-013 and the "53% of
attempts" sentence are correct as stated, but readers will take them as
compute.

### 3.4 Cost model and transfer to LLM workers

- **Ratio.** The harness charges V ≈ 10.6 + 0.0046·cases ≈ 11.6 CU per
  verification and G = 0.05 + 0.01·samples ≈ 0.2–2.6 CU per attempt, so
  V/G ≈ 5–50. At the Stage 2 plan's assumed prices (300 input and 100
  output tokens per call), a call costs about $0.00007 at price point A and
  $0.0024 at C. A sandboxed check of a small program that takes on the order
  of a second of one vCPU costs on the order of $0.00001 at typical cloud
  prices (an assumption, not measured here). So V/G is about 0.1–0.2 at A
  and well under 0.01 at C: two to four orders of magnitude from the
  harness.
- **Failures cost more.** Su et al. (2505.00127, already in
  [`calibration.md`](calibration.md)) report incorrect answers using
  1.3–2.5× the tokens of correct ones; Bae finds correct samples shorter,
  and that charging by length *increases* the gain of adaptive allocation.
  In the DSL worker, failed searches also cost more (256 samples), but that
  is swamped by the verification charge.
- **Host.** exp-010 to exp-013 charge Windows constants. exp-009L measured
  Linux's fixed cost about 4.8× smaller. Because the constants are
  hard-coded in `server.py`, no experiment has used them. exp-013 ran on
  Linux with Windows charges, which is correct under its protocol but means
  the measured-cost conclusions are about one host's cost structure.
- **Reuse.** Exact repeats are common in DSL search (about half of hinted
  Thompson's attempts at some budgets). LLM samples also collapse onto few
  distinct answers (Bay and Yearick, 2606.28661, report 256 MATH-500
  samples collapsing to about 13 distinct answers), but distinct *programs*
  with the same behaviour will not be caught by artifact-digest reuse.

The *size* of every measured-cost effect depends on this ratio, and the
cost-specific findings (fail-fast, the suite-cost artefact, the per-novel
pricing of exp-012) will not carry over. The toy model in §5.4 suggests the
*sign* of the prior effect does carry over: with LLM-like costs, a
catalog-like prior still loses at moderate budget and a calibrated one
still wins. So Stage 2 should expect the moderate-budget result to track
the quality of its hint, not its cost structure.

### 3.5 The i.i.d. attempt assumption

The simulator and the posterior both treat attempts on a task as i.i.d.
Bernoulli given *p*. The DSL worker is close to that (seeded search), but
LLM attempts are not:

- Within-task correlation is large. Bay and Yearick estimate a correlation
  ρ of about 0.4–0.6 between attempts on benchmark problems, so the
  effective number of independent attempts tends to 1/ρ ≈ 2. A Beta
  posterior that counts each failure as independent becomes overconfident
  that a task is hard after a few failures, which is the opposite error to
  the current hint's low tail.
- Per-problem success rates are heavy-tailed (Schaeffer et al.,
  2502.17578; `calibration.md` finds α < 1 in every fit). A large mass of
  tasks with tiny but non-zero *p* makes "give up" and "keep trying"
  genuinely hard to tell apart at moderate budgets.
- An LLM worker may use feedback (the failing case, an error trace). Then
  attempts are not exchangeable at all, and a stationary-*p* posterior is
  the wrong model. Stage 2's codegen-v1 prompt does not use feedback, which
  keeps the model valid but makes the setting less like real agent use.

### 3.6 Dependencies

exp-007's gain is the largest in the program, and its own notes say most
of it is "structure awareness plus hints, not learning alone". Round-robin
rotates over runnable tasks inside each problem, including direct-goal
attempts on problems that are practically only solvable through lemmas, so
it is a weak baseline *for DAGs*. A fair test of adaptivity on dependency
tasks needs a non-adaptive, structure-aware baseline: for example the
expected-remaining-cost index with flat hints (structure only, no learning,
no hints), and round-robin over approaches ordered by route length. Without
it, the +4.44 measures "knowing the graph and the hints" against "ignoring
both". LEVER (2610.11862) already combines LLM cost priors, realised costs
and AND/OR proof structure on PutnamBench, so novelty here must come from
the controlled comparison and accounting, not from the idea.

### 3.7 Statistics and research process

- **Unit of inference.** Every interval resamples seeds with the 34 tasks
  fixed. That is right for "is this difference real on this catalog", and
  silent on "would it hold on other tasks". Three dead tasks and eight
  zero-hit live tasks decide the allocation story. A task-level
  sensitivity analysis (leave one task out and re-run; or resample tasks
  into synthetic catalogs) would show how fragile it is, at no API cost.
- **Adaptive analysis on one catalog.** exp-010's moderate-budget loss was
  unplanned; exp-011, exp-012 and exp-013 each chose a mechanism after
  seeing the last. Each used fresh seeds and was preregistered, which is
  good, but the *tasks* were the same, and the thresholds (0.9 / 0.1) and
  factor (0.5) were chosen with knowledge of this catalog's hints. That is
  the "garden of forking paths" (Gelman and Loken, 2013) and the reusable
  holdout problem (Dwork et al., 2015) at the task level. A confirmation
  needs a catalog written before looking at any result for it.
- **Multiplicity across experiments.** Holm is applied within exp-013 only.
  Across exp-010 to exp-013 about 40 contrasts were reported; the headline
  ones are large enough that this does not matter, but the ±0.1–0.3 effects
  (high-tail tempering, per-novel pricing) are within what multiplicity
  alone would produce.
- **Margins.** The −0.3 non-inferiority margin is a sensible habit. It
  should be stated relative to the budget regime (0.3 of ~19 solves is 1.5%;
  at 330 CU it would be 3.5%).

### 3.8 Verification

The program's handling of verifier quality is its strongest part. Two
additions from outside work. Bae finds false *rejections* cheap and false
*acceptances* expensive for allocation (2% false acceptance cut the gain by
about 40%, 5% erased it). And because a false acceptance retires a task, it
also stops the allocator from learning about it; false accepts and
allocation interact, they do not just add. Stage 2 should measure false
acceptance on LLM code with an extended suite before reading any allocation
result.

## 4. Smaller points

1. The README's takeaway 2 still quotes exp-004's +1.86; under measured cost
   the scarce-budget figure is +2.44 to +2.47 (exp-010, exp-013).
2. `HopelessElimination` is not used in any real-task experiment, but it is
   the one policy that implements "give up", which Bae finds is where the
   value is on hard workloads. It deserves a measured-cost run.
3. `ucb` with β = 0 is the greedy posterior-mean index and is already
   implemented; it has never been run on real tasks before §5.3. It should
   be a standard arm, because it separates "value of the prior" from "value
   of randomisation".
4. Stage 2's model-selection rule (at least 40% of hard-stratum tasks with
   p̂ in [0.05, 0.8]) chooses the regime where allocation matters most. That
   is reasonable, but it should be reported as a selection, and a second
   model outside the band would show how much the conclusion depends on it.
5. Stage 2 pools 32 samples per task. Any policy that wants more than 32
   attempts on a task cannot have them, which caps the cost of persisting on
   dead tasks and so may flatter adaptive policies at large budgets. State
   the cap and keep budgets well below 32 attempts per task on average.

## 5. Exploratory checks (no API key, not preregistered)

All runs used the frozen exp-013 harness at `977841a` with a clean tree, on
a 4-vCPU Linux container. They reuse exp-013's seeds (9001–9100), so they
pair with its published runs; the hinted-Thompson and round-robin numbers
reproduce exp-013's exactly (−0.84 and −0.64), which checks the setup.
Intervals are the frozen `paired_bootstrap` over seeds.

### 5.1 Exact optimum on small instances

`toy_allocation.py dp`: three tasks with random Beta(a, b) priors (a in
{0.2, 0.5, 1, 2}, b in {0.2, 0.5, 1, 2, 5}), unit costs, budgets of 2–8
attempts, value = expected number solved. The greedy posterior-mean rule
achieved the Bayes-optimal value in **300 of 300** instances (largest
relative gap 4e-16).

### 5.2 Where hinted Thompson's compute goes (b1320, 30 seeds)

From the event logs of single campaigns (`compute_by_stratum.py`), share of
committed compute by hint tail and ground truth:

| Stratum | RR | TH | HL | NH |
|---|---|---|---|---|
| High-hint dead (3 tasks) | 0.090 | **0.319** | 0.185 | 0.132 |
| Low-hint dead (5 tasks) | 0.255 | 0.082 | 0.181 | 0.242 |
| **All dead** | **0.345** | **0.401** | 0.366 | 0.374 |
| Low-hint live (8 tasks) | 0.298 | **0.114** | 0.224 | 0.265 |
| Mid-hint live (7 tasks) | 0.175 | 0.231 | 0.198 | 0.171 |
| High-hint live (11 tasks) | 0.183 | 0.253 | 0.211 | 0.190 |

Attempts on high-hint dead tasks: RR 16.4, TH 92.3, of which only 9.9 and
34.5 were verified. Hinted Thompson moves compute from low-hint tasks of
both kinds to high-hint tasks of both kinds. Its total dead-task compute is
only 5.6 points above round-robin's, because it also *avoids* the low-hint
dead tasks. The cost is the 18-point starvation of low-hint live tasks.

### 5.3 A better hint estimator, and the greedy index, on the real harness

`catalog-v2-jeffreys.json` differs from catalog v2 only in the `hint`
field: the same probe hits *k*, with (k + 0.5)/201 in place of k/200. Zero-hit
hints become 0.471, one-hit hints 0.853, two 0.959, three 0.989; k ≥ 4 stays
0.999. Every other field and every seed is unchanged. Solves against
round-robin (round-robin: 8.48, 19.44, 22.91):

| Hint | Policy | 330 CU | 1,320 CU | 2,640 CU |
|---|---|---|---|---|
| v2 (published) | thompson | +2.44 [2.11, 2.77] | −0.84 [−1.19, −0.49] | −0.64 [−0.93, −0.36] |
| v2 (published) | greedy posterior mean (`ucb`, β = 0) | +2.35 [2.03, 2.67] | −0.98 [−1.34, −0.63] | −0.21 [−0.44, 0.02] |
| Jeffreys | thompson | +2.28 [1.98, 2.59] | **−0.34** [−0.56, −0.13] | −0.10 [−0.27, 0.06] |
| Jeffreys | greedy posterior mean | +2.36 [2.04, 2.69] | −0.60 [−0.88, −0.32] | −0.17 [−0.38, 0.03] |
| *exp-013 HL, for reference* | *thompson, both tails × 0.5* | *+2.53* | *−0.25* | *−0.07* |

Readings, all exploratory:

- The estimator fix does about as much as exp-013's tuned two-tail
  tempering, with nothing tuned, and keeps almost all of the scarce-budget
  gain.
- The deterministic greedy index is no better than Thompson with either
  hint at 1,320 CU: the prior is still wrong on the high-hint dead tasks,
  and greedy cannot hedge. With a correct prior the order should reverse
  (§5.4).
- The gap to round-robin at 1,320 CU is still negative. What remains is the
  *structural* error, the dead tasks whose visible examples are easy.

### 5.4 Toy campaigns: correct prior, catalog-like prior, LLM-like cost

`toy_allocation.py prior` and `cost`: 34 tasks, 400 seeds per cell, budget
given as attempts per task. "Calibrated": the true *p* is drawn from the
same Beta(2m, 2(1 − m)) prior the policies use. "Catalog-like": hints with
catalog v2's shape and errors (13 zero-hit tasks of which 5 dead, 3 dead
tasks at 0.999). "Learned temperature" fits one logit temperature for all
hints from every outcome so far and then acts greedily (a stand-in for a
hierarchical, empirical-Bayes prior). Verification-dominated cost (G = 1,
V = 11):

| World | Attempts per task | RR solves | Thompson − RR | Greedy − RR | Learned temperature − RR |
|---|---|---|---|---|---|
| Calibrated | 1 | 16.77 | +2.25 ± 0.25 | +2.62 ± 0.21 | +2.66 ± 0.21 |
| Calibrated | 3 | 22.62 | +1.49 ± 0.18 | +1.74 ± 0.15 | +1.72 ± 0.15 |
| Calibrated | 8 | 24.72 | +0.98 ± 0.13 | +1.04 ± 0.11 | +1.03 ± 0.11 |
| Catalog-like | 1 | 13.88 | −0.05 ± 0.24 | −0.09 ± 0.21 | −0.09 ± 0.22 |
| Catalog-like | 3 | 21.41 | −4.00 ± 0.20 | −4.18 ± 0.19 | **−0.71** ± 0.18 |
| Catalog-like | 8 | 24.15 | −4.99 ± 0.15 | −6.37 ± 0.14 | **−0.50** ± 0.13 |

(± is a 95% normal interval over seeds.) With an honest prior, adaptive
allocation beats round-robin **at every budget** and greedy beats Thompson,
as §3.1 predicts. With catalog-like hints, both lose badly; learning one
calibration parameter from outcomes recovers most of the loss. The toy's
losses are larger than the real harness's because it has no cheap reused
rejections and no visible-example gate; only the signs and orderings are
meant to transfer.

LLM-like cost (G = 10, V = 1, failures 2× dearer):

| World | Attempts per task | RR solves | Thompson − RR | Greedy − RR | Learned temperature − RR |
|---|---|---|---|---|---|
| Calibrated | 1 | 11.22 | +5.44 ± 0.29 | +6.19 ± 0.26 | +6.15 ± 0.26 |
| Calibrated | 3 | 20.46 | +2.28 ± 0.22 | +2.35 ± 0.18 | +2.39 ± 0.18 |
| Calibrated | 8 | 23.73 | +1.22 ± 0.15 | +1.37 ± 0.13 | +1.36 ± 0.12 |
| Catalog-like | 1 | 6.65 | +4.77 ± 0.29 | +5.05 ± 0.25 | +5.05 ± 0.25 |
| Catalog-like | 3 | 18.31 | −2.02 ± 0.24 | −2.01 ± 0.23 | **−0.32** ± 0.22 |
| Catalog-like | 8 | 22.86 | −4.76 ± 0.18 | −5.31 ± 0.17 | **−0.73** ± 0.17 |

(Budget is in units of one successful attempt per task, so a failure-heavy
policy gets fewer attempts.) Two things change and one does not. The
scarce-budget gain roughly doubles, because a wasted generation is now the
expensive part and the prior saves more of them. The moderate-budget loss
under a catalog-like prior **stays**: it is a prior effect, not a
verification-cost effect, and only a better prior (here, the learned
temperature) removes it. What the toy cannot show is the real harness's
reuse discount, which helped round-robin less than hinted Thompson; in an
LLM setting distinct-but-equivalent programs will not get that discount.

## 6. Follow-up experiments that need no API key

Each is small, uses the existing harness or simulator, and is stated with a
prediction so it can be preregistered.

1. **Smoothed probe hint (confirmatory version of §5.3).** Preregister the
   Jeffreys hint on fresh seeds. Prediction: hinted Thompson − round-robin
   at 1,320 CU has CI above −0.6 and point above −0.5; the 330 CU gain stays
   above +2.0.
2. **Learned hint calibration in `frontier-sched`.** A `thompson_calibrated`
   policy that fits one logit temperature (or a monotone calibration map) to
   all outcomes so far, then samples. Prediction: ≥ +0.3 over the Jeffreys
   hint at 1,320 CU, no worse than −0.2 at 330 CU. Compare against Bae's
   mixture tempering (weight *w* on the hint prior, 1 − *w* exchangeable).
3. **Greedy posterior mean as a standard arm.** Add `ucb` β = 0 to every
   future experiment, so each reports the value of the prior and the value
   of randomisation separately.
4. **Report compute, not attempts.** Add per-stratum compute shares to the
   scoring scripts (a reading of the existing event logs; no runner change).
5. **A held-out catalog (v4).** Write 30–40 new DSL tasks, freeze their
   hints and status before any run, and re-test exp-013's HL and the
   Jeffreys hint there. This is the only way to tell "fix for catalog v2"
   from "fix for probe hints".
6. **Task-level sensitivity.** Re-run exp-013's b1320 with each task left
   out in turn (34 × 600 runs, a few hours on 4 cores), and report how the
   TH − RR gap moves. Prediction: removing any one of the three high-hint
   dead tasks, or `count_odd`, moves it by more than 0.2.
7. **Cost-ratio sweep.** Make the measured-verification constants a server
   flag (a code change that needs its own review), then run TH, HL, Jeffreys
   and RR with Linux constants (≈ 2.2 CU fixed), with V = G, and with
   V = 0.1 G and a 2× failure multiplier. Prediction: the moderate-budget
   loss shrinks as V/G falls.
8. **Structure-aware baseline for dependency tasks.** Run catalog v3 with
   the remaining-cost index on flat hints and with round-robin over
   approaches by route length. Prediction: most of exp-007's +4.4 is
   matched by the structure-aware fixed policy at 120 CU; adaptivity adds
   value mainly at 1,920 CU, where greedy_prior fell behind.
9. **Correlated attempts in the simulator.** Add a within-task correlation
   (a beta-binomial with an intra-class correlation, or a finite pool of
   distinct programs per task) and a hint with controllable rank
   correlation. Reproduce Bae's break-even band in FRONTIER's own simulator
   and find where catalog v2 sits in it.
10. **`HopelessElimination` under measured cost.** Run it on catalog v2 at
    the three exp-013 budgets; it is the only "give up" rule in the
    repository.

## 7. What Stage 2 must test before its H1 result can be read

1. **Where the prior comes from, and what it cost.** If hints come from
   calibration samples of the same model, either charge them to the budget
   or cross-fit them on disjoint tasks; otherwise the adaptive arm is
   spending information round-robin never paid for. Report the hint's rank
   correlation and calibration on held-out tasks; preregister "no gain
   expected" if ρ < 0.4 (Bae).
2. **The cost structure.** Measure G and V per call (tokens, USD, sandbox
   CPU and wall time), the failure-cost multiplier, and generation's share
   g. Expect V ≪ G. Re-state which earlier results apply.
3. **Correlation between attempts.** Per task: distinct programs, distinct
   behaviours on the hidden suite, and the intra-class correlation of
   success. If the effective number of attempts is small, the Beta-Bernoulli
   posterior is overconfident and needs a correction.
4. **False acceptance on model-written code**, with an extended
   ground-truth check, per stratum. Read allocation results only if false
   acceptance is well below the pass rate.
5. **Per-task reporting and a held-out stratum** so that a few tasks cannot
   decide the result unseen.
6. **Pool cap.** Keep mean attempts per task well below the 32-sample pool
   and report how often a policy hits the cap.
7. **The hint fix chosen before calibration data are seen.** Whatever
   comes out of follow-ups 1–2 should be frozen before Stage 2's calibration
   calls, not tuned on them.

## 8. What FRONTIER can still claim as its own

- An audited, replayable harness in which every reported number is
  recomputed from a hash-chained log. None of the allocation papers read
  for this review offers that.
- Verification cost and reused rejections *inside* the allocation problem.
  Bae argues verification "acts as a smaller budget" when every attempt is
  verified once; FRONTIER's reuse rule makes verification cost depend on
  the policy, and §5.2 shows that changes what "waste" means.
- Calibration, not only ranking, of the prior (§3.2 and §5.3), with a
  principled fix.
- Dependency-structured tasks, *if* adaptivity beats a structure-aware
  fixed baseline (follow-up 8).

## 9. Sources read for this review

| Source | Read | Used for |
|---|---|---|
| Gittins, "Bandit processes and dynamic allocation indices", JRSS B 41(2), 1979 | body (§5, §10) | Deteriorating arms; one-step look-ahead optimal in a Beta-Bernoulli search problem |
| Banks and Sundaram, "A class of bandit problems yielding myopic optimal strategies", J. Appl. Prob. 29(3), 1992 | abstract | Myopic optimality |
| Liu and Li, "On the prior sensitivity of Thompson sampling", ALT 2016, arXiv:1506.03378 | body | √(T/p) regret under a poor prior |
| Kveton et al., "Meta-Thompson sampling", arXiv:2102.06129 | body | Learning the prior across tasks |
| Bae, "Give up to get more: priors, not policies, govern test-time compute allocation", arXiv:2611.06372 | body | Prior-vs-policy, rank-correlation break-even, tempering, false acceptance |
| Zuo et al., "Strategic scaling of test-time compute: a bandit learning approach", arXiv:2506.12721 | abstract (body read for `calibration.md`) | Existing baseline |
| Nguyen, Gupta and Le, "Uncertainty-aware budget allocation for adaptive test-time reasoning", arXiv:2605.26849 | abstract | Gains largest at small budgets |
| Wang et al., "DynScaling", arXiv:2506.16043 | abstract and method | Bandit allocation across queries without a verifier |
| Damani et al., "Learning how hard to think", arXiv:2410.04707 (ICLR 2025) | abstract | Predicting the marginal value of compute per input |
| Lugoloobi et al., "LLMs encode their failures", arXiv:2602.09924; Lugoloobi and Russell, arXiv:2510.18147 | body; abstract | Difficulty probes rank well, calibration not shown; model difficulty harder to decode than human difficulty |
| Kadavath et al., "Language models (mostly) know what they know", arXiv:2207.05221 | search result only, UNVERIFIED detail | Self-assessed success as a hint source |
| Stroebl, Kapoor and Narayanan, arXiv:2411.17501 | body | Imperfect verifiers cap resampling |
| Bay and Yearick, "When more sampling hurts", arXiv:2606.28661 | abstract | Within-problem correlation, effective sample size |
| Zhou et al., repeated-run reliability on programming tasks, arXiv:2606.00920 | body | Polarised per-problem outcomes |
| Schaeffer et al., "How do large language monkeys get their power (laws)?", arXiv:2502.17578 | abstract | Heavy-tailed per-problem success |
| Brown et al., "Large language monkeys", arXiv:2407.21787 | abstract | Coverage with repeated sampling; verifier dependence |
| Jain et al., "LEVER: adaptive cost-aware proof search over AND/OR graphs", arXiv:2610.11862 | body | Prior art for dependency-structured allocation |
| Badanidiyuru, Kleinberg and Slivkins, "Bandits with knapsacks", arXiv:1305.2545 | search result only | Budget-constrained bandits (background) |
| Xia et al., "Thompson sampling for budgeted multi-armed bandits", IJCAI 2015, arXiv:1505.00146 | search result only | Cost-aware Thompson sampling (background) |
| Gelman and Loken, "The garden of forking paths", 2013 (unpublished manuscript) | summary page | Adaptive analysis on one catalog |
| Dwork et al., "Generalization in adaptive data analysis and holdout reuse", arXiv:1506.02629 | abstract | Holdout reuse |

One further paper, "Budget-aware predict-and-verify theorem proving with
heterogeneous LLM solvers" (arXiv:2611.26906), looked relevant but could not
be read (the fetch service's rate limit); it is not relied on here.

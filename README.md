# FRONTIER

[![ci](https://github.com/Kesh3805/frontier/actions/workflows/ci.yml/badge.svg)](https://github.com/Kesh3805/frontier/actions/workflows/ci.yml)
![license](https://img.shields.io/badge/license-Apache--2.0-blue)

**Does deciding *which attempt runs next* get more independently verified
results out of a fixed compute budget?**

FRONTIER is a research program of Ostrium Labs. It tests, with
preregistered experiments, whether adaptive allocation of compute across
many verifier-checked research attempts beats strong fixed-allocation
baselines. It also asks how much verification quality and cost change the
answer. It is built so that a skeptical reviewer can re-run and audit every
number.

> **What this is not.** FRONTIER makes no scientific-discovery claims.
> Most results so far are from simulation or from a deterministic
> **non-LLM** worker on small algorithm tasks, and they are labelled as
> such. Hybrid latent/text reasoning (HybridAgent) has not been tested yet:
> there is no GPU here, and no matched text-only baseline has been released.

---

## Findings so far

Each line links to a preregistered experiment with its frozen protocol,
scoring script, raw per-run data and an honest scorecard, including
failed predictions.

| # | Kind | Finding | Status |
|---|---|---|---|
| [exp-000](results/exp-000/README.md) | simulation | Adaptive (Thompson) allocation beat round-robin in 5 of 6 primary cells but **lost** in one. | H1-sim **rejected** as stated (unchanged on kernel 0.3) |
| [exp-001](results/exp-001/README.md) | simulation | The loss replicates. The advantage survives correlated failures and noisy verifiers. **A 2% per-check false-positive rate makes 8–25% of accepted results false.** | — |
| [exp-002](results/exp-002/README.md) | simulation | Mechanism: optimistic hints on *undetected dead problems* (+47 wasted attempts). Flag those problems and the loss becomes a gain. | mechanism **supported** |
| [exp-003](results/exp-003/README.md) | real tasks | First pilot on 34 real tasks with a real subprocess verifier. The predicted waste on dead tasks reproduced; real verifier false acceptances measured. | superseded by exp-004 |
| [exp-004](results/exp-004/README.md) | real tasks | **Task order leaked into the baselines** (FIFO −9.0 when shuffled). With order shuffled, hinted Thompson wins clearly at a scarce budget (**+1.86 [1.47, 2.26]** of 26 live tasks on kernel 0.3), is not significant at 240 and gains +0.25 [0.09, 0.41] at 480. | H1 pilot **inconclusive** |
| [exp-005](results/exp-005/README.md) | verification | The 40-case hidden suite accepted 1.8% of wrong programs (boundary bugs). 40 cases with small values accepted none. | frozen verdict **refuted** (floor effect); led to suite v2 |
| [exp-006](results/exp-006/README.md) | real tasks | A stronger hidden suite (199 checks, 4.6× the cost) removed every false solve, but **cost 1–4 true solves per run**; with expensive verification, hinted Thompson's scarce-budget margin roughly doubles (+3.41). | strong verification **costs yield** |
| [exp-007](results/exp-007/README.md) | real tasks, dependencies | On 24 lemma-structured problems, hinted Thompson **more than doubles** round-robin's verified yield at a scarce budget (**+4.44 [4.12, 4.76]** of 19 live problems) and gains +4.45 at a moderate one. A static hint index matches it early but falls behind at a large budget (−1.92). | H1-deps pilot **supported** |
| [exp-008](results/exp-008/README.md) | real tasks | Charging failing candidates only for the cases they ran keeps the strong suite's verdicts (0 false solves in 3,900 runs) and recovers **71–96%** of round-robin's lost yield. Hinted Thompson's dependency-task margin holds (**+5.07 [4.75, 5.39]** at 120 CU); its single-step margin shrinks to +2.29. | fail-fast **recovers yield** (6/6 predictions) |
| [exp-009](results/exp-009/README.md) | real tasks, measured cost | With a verifier that really stops at the first failing case, measured verification time falls only **6.4% [5.1, 7.8]** on failing candidates; the charge model said 93%. About 92% of a verification (~120 ms here) is fixed per-call overhead. Early stop changes no verdict, charge or campaign outcome. | modelled fail-fast saving **does not hold physically** (6/6 predictions) |
| [exp-009L](results/exp-009L/README.md) | real tasks, measured cost, 2nd host | exp-009 part M repeated on a GitHub-hosted Linux runner. A verification costs about 25 ms fixed plus 0.017 ms per case (Windows: 120 ms + 0.05 ms), so it is still **mostly fixed overhead (88% vs 92%)**. Early stop saves **33.6% [32.9, 34.1]** on failing candidates, not 6%: most of that is the verifier overlapping its expected-output work with child start-up, not stopping. Modelled saving is still 93%. | **partial**: overhead dominance generalises, saving size is host-specific |
| [exp-010](results/exp-010/README.md) | real tasks, measured cost | Charging verification at its measured cost (10.6 CU per call + 0.0046 CU per case) shrinks the strong suite's yield cost from −3.93 to **−0.55 [−0.68, −0.43]** and fail-fast's recovery from +2.78 to +0.38, with 0 false solves in 5,400 v2 runs. Hinted Thompson's scarce-budget gain holds (**+2.47** single-step, **+3.99** dependencies), but at moderate single-step budgets it now **loses** to round-robin (−0.93, −0.66; not preregistered). | suite-cost finding **was a charge artefact**; allocation gain **robust** (6/6 predictions) |
| [exp-011](results/exp-011/README.md) | real tasks, measured cost | On fresh seeds, hinted Thompson's moderate-budget loss replicates (**−0.86 [−1.18, −0.54]** at 1,320 CU). A cost-blind index recovers only +0.10 [−0.09, 0.30] and cuts dead-task attempts by ~5%; most of the dead-task excess sits with the hints (descriptive). 0 false solves in 3,000 runs. | loss **replicated**; cost-bias explanation **unclear** (4/7 predictions) |
| [exp-012](results/exp-012/README.md) | real tasks, measured cost | Pricing a task per *novel* candidate (G/q + V) and/or ignoring reused rejections, within hinted Thompson. The loss replicates again (**−0.70 [−1.03, −0.36]**); per-novel pricing gives +0.05 [−0.11, 0.22] at 1,320 CU (dead-task share −1.2 points) and +0.38 at 2,640 CU (descriptive). Ignoring reuse does not help. 0 false solves in 1,800 runs. | **unclear** (5/8 predictions); evidence points away from the cost index, towards the hint prior |
| [exp-013](results/exp-013/README.md) | real tasks, measured cost | A 2×2 that pulls the high (≥ 0.9) and low (≤ 0.1) hint tails half-way to 0.5 within hinted Thompson. The loss replicates a fourth time (**−0.84 [−1.19, −0.49]** at 1,320 CU). Tempering the low tail adds **+0.50 [0.22, 0.79]** (Holm) and cuts high-hint dead-task attempts by 45 per run; tempering the high tail adds +0.09 [−0.02, 0.20]. Both together recover +0.59 but stay −0.25 [−0.49, −0.02] behind round-robin. The scarce-budget gain survives. 0 false solves in 1,800 runs. | low tail **supported**, high tail **shifts allocation without a yield gain**; gap narrowed, **not closed** (7/8 predictions) |
| [rerun-k0.3](results/rerun-k0.3/README.md) | all | Corrected re-runs after errata E1/E2. **No frozen verdict changed**; exp-004's P3/P4 now hold; some magnitudes moved (exp-000 R2-scarce +1.46 → +0.33; real-task hint-free loss −0.95 → −0.12, n.s.). | errata applied |

**Takeaways so far, each with its uncertainty:**

1. Adaptive allocation is **not uniformly better** than a good round-robin
   baseline. It helps most when the budget is scarce.
2. **Difficulty hints and learning interact.** On real tasks, hinted
   Thompson (+1.86) clearly beats both a static hint index (+0.29, not
   significant) and hint-free Thompson (−0.12, not significant) at a scarce
   budget. Confident hints on unsolvable problems are the main failure
   mode found so far.
3. **Verification quality and verification cost both matter.** Weak
   hidden suites let wrong answers through, and more attempts amplify that.
   A 4.6× costlier suite removed about 0.05 false solves per run at the
   price of 1–4 true ones, but most of that price was paid on failures:
   charging a failing candidate only for the cases it ran recovered
   71–96% of the loss (exp-008). That recovery did not survive measurement:
   most of a verification's real cost here is fixed per-call overhead,
   so stopping early saves about 6% of wall time (exp-009). Charged at that
   measured cost, the stronger suite costs about half a true solve at the
   scarcest budget, not four, and keeps zero false solves (exp-010). So the
   "strong verification costs yield" finding was mostly an artefact of the
   per-case charge. Verification cost belongs inside the allocation problem:
   under measured cost, 85–90% of compute is verification.
4. **Infrastructure details can silently bias a comparison.** Task order
   and lowest-index tie-breaking did here. Platform-dependent floating
   point broke cross-binary reproducibility, though not a conclusion. Two
   runner bugs, found by independent review, stranded budget and
   mis-counted repeated failures ([errata](docs/research/errata.md)). Each
   was disclosed, fixed and re-run; no frozen verdict changed.

Program-level hypothesis status is kept in
[`docs/research/scope.md`](docs/research/scope.md). A critical review of
these claims, with exploratory checks that are not preregistered, is in
[`docs/research/critique-2026-12.md`](docs/research/critique-2026-12.md).

---

## How it works

```mermaid
flowchart LR
  S[Sealed problem specs<br/>content-hashed] --> G[Task DAG]
  G --> P[Scheduling policy<br/>sees receipts only]
  P --> L[Budget ledger<br/>reserve before dispatch]
  L --> W[Worker<br/>simulated or real]
  W --> A[Artifact<br/>content-addressed]
  A --> V[Independent verifier<br/>separate process]
  V --> R[Receipt]
  R --> E[Evidence store<br/>accepts only matching receipts]
  E --> P
  P -.-> LOG[(Hash-chained event log)]
  V -.-> LOG
  LOG --> AU[Audit and replay]
```

- **Rust control plane** (`crates/`):
  - sealed problem specs;
  - a task DAG with lifecycle states;
  - a hard-cap budget ledger, where every attempt reserves its worst-case
    cost before it starts;
  - a content-addressed evidence store;
  - nine allocation policies;
  - a discrete-event runner;
  - an append-only, hash-chained event log.
- **Python execution layer** (`python/`):
  - a property-test verifier that runs untrusted candidates in a separate
    interpreter;
  - the real-task suite and a deterministic DSL program-search worker;
  - paired-bootstrap statistics;
  - adapters for hosted models and HybridAgent (interface only).
- **Interface:** versioned JSON/JSONL contracts (`schemas/`). A Python
  service is driven by the Rust runner over stdin/stdout.

## Evidence standards

- **Acceptance is earned only through verifier receipts.** A receipt must
  be bound to the sealed spec digest and the exact artifact, and meet the
  required trust class. Model confidence is recorded but never read by
  acceptance logic.
- **Claims are tiered:** `plausible_candidate` < `mechanically_verified` <
  `empirically_reproduced` < `independently_reviewed` <
  `scientifically_accepted`. Software can reach `mechanically_verified` at
  most. All published real-task results use **trust class V1**: subprocess
  isolation without an OS sandbox, which is acceptable only because the
  programs are the project's own DSL output. A **V2** mode (Docker sandbox:
  no network, read-only filesystem, resource limits, fails closed) exists
  and is tested in CI ([ADR-0007](docs/decisions/ADR-0007-v2-sandboxed-verifier.md)).
  It is required before any model-written code is run.
- **Every reported metric is recomputed from the event log** (`frontier
  audit`). The audit rejects tampering, budget overruns, unsupported
  acceptances and double solves.
- **Preregistration:** hypotheses, configs, analysis and scoring scripts are
  hashed and committed *before* a run. Deviations, confounds and errata are
  written into the results, never retro-fitted.

---

## Quick start

Requirements: Rust ≥ 1.85, Python ≥ 3.11 with `numpy`, `jsonschema` and
`pytest`. CPU only.

```bash
cargo test --workspace
```

```bash
python -m pytest python -q
```

```bash
cargo build --release -p frontier-cli
```

```bash
bash scripts/qualify.sh
```

`qualify.sh` runs a simulated campaign, audits it, replays it bit-for-bit,
checks that a forged verdict is rejected, and runs a real-task campaign
twice to confirm the logs are identical.

**Run a simulated campaign, audit it and replay it:**

```bash
target/release/frontier run --config configs/smoke.json --out runs/smoke
```

```bash
target/release/frontier audit --events runs/smoke/events.jsonl --summary runs/smoke/summary.json
```

```bash
target/release/frontier replay --config configs/smoke.json --events runs/smoke/events.jsonl
```

**Run one campaign on real tasks.** Real candidate programs go through the
real verifier:

```bash
target/release/frontier real-run --config research/realtasks/dev.json --seed 1 --policy-index 1 --out runs/real
```

Dependency-structured real tasks (catalog v3) work the same way. Each
problem can be solved directly or through lemma tasks; verified lemmas are
passed to dependent attempts as helper functions, and the artifact commits
to them (`python/frontier_py/realtasks/deps.py` describes the design):

```bash
target/release/frontier real-run --config research/realtasks/dev-v3.json --seed 1 --policy-index 1 --out runs/real-v3
```

**Reproduce a preregistered experiment and its analysis:**

```bash
target/release/frontier real-experiment --config research/preregistration/exp-004/b60.json --out runs/exp-004/b60
```

```bash
python research/preregistration/exp-004/evaluate_primary.py runs/exp-004
```

## Reproducibility

- **Determinism:**
  - all randomness comes from in-tree SplitMix64 streams keyed by
    (seed, label);
  - the math is portable (fdlibm `ln`/`exp`; see ADR-0003 and
    `crates/frontier-core/src/detmath.rs`);
  - a pinned smoke-run log head is checked in CI on Linux, and matches the
    Windows result.
- **Paired comparisons:** the k-th attempt on a task has the same outcome
  under every policy (common random numbers), so policy differences are
  measured on identical luck.
- **Provenance:** every experiment manifest records the source commit, a
  dirty-tree flag, the config digest, the results hash and the host.
  Per-run CSVs keep each run's log head, so any single run can be
  regenerated and checked.
- **Real-task logs are platform-specific:** receipt reasons name the OS
  harness.

## Repository layout

| Path | Contents |
|---|---|
| `crates/frontier-core` | Specs, task DAG, budget ledger, evidence, event log, deterministic RNG and math |
| `crates/frontier-sched` | Allocation policies: FIFO, fixed slice, round-robin, random, static prior, elimination, UCB, Thompson, oracle (diagnostic) |
| `crates/frontier-sim` | Synthetic environment, discrete-event runner, external real-task backend, audit, experiment grids |
| `crates/frontier-cli` | The `frontier` binary |
| `python/frontier_py` | Verifier, real-task suite and worker, worker service, statistics, model adapters |
| `research/preregistration/` | Frozen protocols, configs and scoring scripts (exp-000 to exp-013) |
| `research/realtasks/` | Task catalogs (v1, v2; v3 = dependency-structured problems with lemma routes) with hashed hidden-suite commitments |
| `results/` | Executed results, scorecards, per-run data, manifests |
| `docs/research/` | Scope, source audit, literature review, simulator calibration |
| `docs/decisions/` | Architecture decision records |
| `docs/archive/` | The original dossier (v0.1), verbatim |
| `schemas/` | JSON Schema data contracts |

## Limits

- **Worker:** the real-task worker is DSL program search, not an LLM. LLM
  attempts may have very different success and cost distributions.
- **Task suites:** 34 single-step tasks (catalogs v1/v2) and 24
  dependency-structured problems (catalog v3), all written by the project,
  including which routes are traps. The task definitions and hidden-suite
  generators are in this repository. That is fine for reproducing
  deterministic experiments, but it is **not** a sealed benchmark for a
  model-backed study.
- **Verifier isolation:** published results ran in V1. V2 (Docker) is
  CI-tested on Linux but has not been used for an experiment, and has not
  been tested on Windows. Containers share the host kernel; gVisor is the
  documented next step.
- **Cost:** experiment results use modelled compute units (per sample and
  per test case), not measured time or dollars. exp-009 showed the
  per-case verification charge misstates measured cost on this host: real
  cost is mostly fixed per-call overhead. exp-010 charges that measured
  cost, but only this Windows host's: Linux's fixed cost is about 4.8×
  smaller (exp-009L). No paid compute has been used.
- **Hypotheses:** H2 and H3 (hybrid latent/text reasoning) are untested.
  HybridAgent inference is not integrated: the adapter's `generate()` is a
  stub, and there is no GPU here.

## Roadmap

Done: the cost of stronger verification (exp-006), dependency-structured
tasks (exp-007), fail-fast verification charging (exp-008) and its
measured cost (exp-009, exp-009L), the allocation comparisons under that
measured cost (exp-010), the V2
sandbox, and corrected re-runs after errata E1/E2.

1. **Measured cost model:** under the measured charge, 85–90% of compute
   is verification and hinted Thompson loses to round-robin at moderate
   single-step budgets (exp-010). Next: test why that loss happens, gate
   submissions on the visible examples, and measure a warm-interpreter
   verifier (which needs its own isolation analysis).
2. **Stage 2, the first model-backed study:**
   - a text-only LLM worker behind the V2 sandbox;
   - a held-out task set the generator cannot see;
   - recorded transcripts for exact replay;
   - a hard dollar cap.

   *Requires an explicit spending authorisation (provider, model, cap).*
   Phase 0 (no spend) is implemented: pool store, replay service, ledger,
   prompt and parser, tested with a fake transport only
   ([ADR-0008](docs/decisions/ADR-0008-record-once-replay-for-model-workers.md)).
   The plan and cost estimate (about $0.20–$13, recommended cap $10) are in
   [`docs/research/stage2-plan.md`](docs/research/stage2-plan.md).
3. **HybridAgent:** reproduce the released 8B checkpoint, profile latent
   inference, and build a matched text-only baseline before any H2/H3
   claim. *Requires a GPU and, for the matched baseline, a training
   budget.*
4. Lean tasks with a pinned toolchain.

## License and attribution

Apache License 2.0; see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
Third-party papers, code and models are cited where used and keep their own
licenses. These include HybridAgent (MIT) and its checkpoints (MIT), the
fdlibm-derived math (Sun Microsystems notice preserved in `detmath.rs`),
and the benchmark and model terms of anything used later.

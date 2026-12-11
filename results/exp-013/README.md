# exp-013 results: which tail of the hint prior costs hinted Thompson its moderate-budget yield

**Kind: REAL TASKS, PILOT.** The worker is a non-LLM DSL search; the
verifier is trust class V1. This is not a confirmatory test.

**Protocol:** [`research/preregistration/exp-013/`](../../research/preregistration/exp-013/protocol.md),
frozen at harness commit `5a302a9` and merged to `main` as `b59d90b`. The
design came out of an exchange with ChatGPT, which also reviewed the draft.
The scoring script was frozen with the protocol, and every frozen file's
hash matched at `b59d90b` before the runs.

**Runs.** 1,800 audited campaigns from `b59d90b` with a clean tree:
6 policies × 100 fresh seeds (9001–9100) × 3 budgets (330, 1,320 and
2,640 CU), all under `--charge-model measured`. Every run passed the in-line
audit, and there were no protocol errors. They ran on a Linux VM
(instabox.sh, Debian 13, 4 vCPU), after `cargo test --workspace --locked`
and `scripts/qualify.sh` passed there. Wall time was about 5 minutes
(21.9 s, 88.9 s and 188.0 s per budget). A second Linux host reproduced
every run: the outcomes were identical and `evaluation.json` was
byte-identical. The raw `results_sha256` values differ between hosts only
through the `select_nanos` timing field.

Data: [`evaluation.json`](evaluation.json), `runs.csv.gz`,
[`manifests.json`](manifests.json).

## Cells

| Label | Policy | High tail (≥ 0.9) | Low tail (≤ 0.1) |
|---|---|---|---|
| RR | `round_robin` | | |
| TH | `thompson` (hints) | 1 | 1 |
| H | `thompson_tempered` | 0.5 | 1 |
| L | `thompson_tempered` | 1 | 0.5 |
| HL | `thompson_tempered` | 0.5 | 0.5 |
| NH | `thompson` (no hints), anchor | | |

## Scorecard (b1320 unless stated)

| Prediction | Result |
|---|---|
| P0: TH − RR: CI < 0 (the loss replicates) | ✔ −0.84 [−1.19, −0.49] |
| P1: high-tail effect on high-hint dead share and count: CI < 0 | ✔ −0.023 [−0.026, −0.020]; −4.95 [−5.71, −4.22] |
| P2: low-tail effect on low-hint solvable share and count: CI > 0 | ✔ +0.095 [0.091, 0.099]; +10.63 [10.09, 11.16] |
| P3: high-tail effect on solves: Holm CI > 0 | ✘ +0.09 [−0.015, 0.195] (95%, tested second) |
| P4: low-tail effect on solves: Holm CI > 0 | ✔ +0.50 [0.22, 0.79] (97.5%, tested first) |
| P5: HL − TH: CI > 0 | ✔ +0.59 [0.33, 0.86] |
| P6: H, L, HL − TH at b330: CI lower > −0.3 | ✔ lowest bound −0.28 (L) |
| P7: no false solve | ✔ 0 of 1,800 runs |
| **Decision, high tail** | **Shifts allocation without a demonstrated yield gain** |
| **Decision, low tail** | **Supported** |
| **Tempering closes the gap** | **No:** HL − RR −0.25 [−0.49, −0.02] |

The low tail is "supported" but not "materially beneficial": its
Holm-adjusted lower bound, +0.22, is below +0.3. Holm ordered the two
solve contrasts by bootstrap p-value (low tail 0.0002, high tail 0.11).

## Solves against round-robin

| Cell | b330 | b1320 | b2640 |
|---|---|---|---|
| TH | +2.44 [2.11, 2.77] | **−0.84** [−1.19, −0.49] | **−0.64** [−0.93, −0.36] |
| H | +2.73 [2.39, 3.07] | −0.83 [−1.19, −0.48] | −0.56 [−0.82, −0.31] |
| L | +2.31 [1.99, 2.63] | −0.42 [−0.67, −0.18] | −0.10 [−0.30, 0.09] |
| HL | +2.53 [2.21, 2.86] | −0.25 [−0.49, −0.02] | −0.07 [−0.25, 0.10] |
| NH | +0.18 [−0.19, 0.54] | −0.37 [−0.54, −0.20] | −0.04 [−0.16, 0.07] |

Round-robin's mean true solves: 8.48 / 19.44 / 22.91.

## Against hinted Thompson

| Cell | b330 | b1320 | b2640 |
|---|---|---|---|
| H | +0.29 [0.12, 0.46] | +0.01 [−0.14, 0.16] | +0.08 [−0.08, 0.25] |
| L | −0.13 [−0.28, 0.02] | **+0.42** [0.15, 0.70] | **+0.54** [0.30, 0.79] |
| HL | +0.09 [−0.09, 0.28] | **+0.59** [0.33, 0.86] | **+0.57** [0.33, 0.81] |
| NH | −2.26 [−2.63, −1.90] | +0.47 [0.14, 0.80] | +0.60 [0.34, 0.86] |

## The 2 × 2 (solves, paired by seed)

| Effect | b330 | b1320 | b2640 |
|---|---|---|---|
| High-tail main | +0.26 [0.13, 0.38] | +0.09 [−0.02, 0.20] | +0.06 [−0.03, 0.15] |
| Low-tail main | −0.17 [−0.29, −0.04] | **+0.50** [0.25, 0.76] | **+0.52** [0.30, 0.73] |
| Interaction | −0.07 [−0.35, 0.21] | +0.16 [−0.07, 0.39] | −0.05 [−0.25, 0.15] |

95% CIs. Only the b1320 main effects are tested (P3, P4, with Holm); the
rest are descriptive.

## Where the attempts go (b1320, means per run)

| Cell | Attempts | Dead-task share | High-hint dead attempts | Low-hint solvable attempts | Low-hint solvable solves |
|---|---|---|---|---|---|
| RR | 113.0 | 0.384 | 16.4 | 29.7 | 4.37 |
| TH | 179.3 | 0.578 | 95.3 | 10.8 | 1.97 |
| H | 177.0 | 0.571 | 92.4 | 11.0 | 1.98 |
| L | 141.1 | 0.490 | 51.9 | 20.9 | 3.36 |
| HL | 135.3 | 0.468 | 44.9 | 22.2 | 3.47 |
| NH | 122.3 | 0.438 | 28.7 | 26.8 | 4.07 |

The 3 high-hint dead tasks take 53% of hinted Thompson's attempts at this
budget (0.529 share), against 14% for round-robin.

## What it shows, and what it doesn't

1. **The moderate-budget loss replicated a fourth time.** It was −0.93 in
   exp-010, −0.86 in exp-011, −0.70 in exp-012 and −0.84 here, each on
   different seeds.
2. **The pessimistic low tail is the one that costs yield.** Tempering it
   adds +0.50 solves at 1,320 CU (P4) and +0.52 at 2,640 CU. Tempering the
   high tail adds +0.09, and the CI includes zero (P3 fails).
3. **The low tail also drives most of the dead-task excess.** Halving the
   low tail cuts attempts on the high-hint dead tasks by 45.5 per run,
   against 5.0 for halving the high tail itself. When the low-hint
   solvable tasks are starved, the spare attempts go to the cheap dead
   tasks. At factor 0.5, a 0.999 hint still enters the prior as 0.7495,
   which keeps the dead tasks attractive.
4. **Tempering narrows the gap but does not close it.** HL recovers +0.59
   over hinted Thompson at 1,320 CU, cutting the gap to round-robin from
   −0.84 to −0.25. HL is still below round-robin (CI [−0.49, −0.02]), and
   the lower bound misses the −0.3 margin. At 2,640 CU, L and HL are
   within 0.1 of round-robin, with CIs that include zero (descriptive).
5. **The scarce-budget gain survives (P6).** At 330 CU every tempered cell
   keeps a gain of +2.3 to +2.7 over round-robin. There, low-tail
   tempering costs a little (−0.17 [−0.29, −0.04], descriptive), and
   high-tail tempering helps a little (+0.26).
6. **HL behaves much like no hints at the larger budgets.** NH and HL have
   similar mean solves at 1,320 CU (19.07 and 19.19) and 2,640 CU (22.87
   and 22.84), but NH gives up the whole scarce-budget gain (+0.18 over
   round-robin at 330 CU, against +2.53). This comparison was not
   preregistered.
7. **Factor 0.5 is one point.** The result says nothing about other
   factors. A natural next test is stronger low-tail tempering, or a
   hint prior that fresh rejections can overturn on the dead tasks, run
   against round-robin with the same −0.3 margin.

## Limits

- **One host's cost:** the measured charge constants are the Windows
  host's (exp-009). Linux's fixed cost is about 4.8× smaller (exp-009L),
  which would change V relative to G. This run used those frozen Windows
  constants on a Linux host. Charges are modelled, so the host affects
  wall time only, as the identical second-host reproduction shows.
- **One catalog:** the hint miscalibration is the catalog's, by design. A
  different hint source would have different tails.
- **Thresholds:** the 0.9 / 0.1 thresholds put 3 more solvable tasks (hints
  0.92–0.98) in the high tail, so tempering it also lowers their prior.
- **Tests on the run host:** the Rust tests and `qualify.sh` passed on the
  VM; the Python test suite was not run there (pytest is not installed on
  it).
- **Worker, tasks and verifier:** non-LLM worker, tasks written by the
  project, V1 verifier (`--sandbox none`).

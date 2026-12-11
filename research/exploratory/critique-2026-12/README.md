# Exploratory checks for the 2026-12 critique

Inputs and scripts behind
[`docs/research/critique-2026-12.md`](../../../docs/research/critique-2026-12.md).
**Exploratory, not preregistered.** Nothing here is evidence for a frozen
hypothesis; each check that matters is listed as a follow-up to preregister.
The harness runs reuse exp-013's seeds (9001–9100) on purpose, so they pair
with its published runs; that also means they are not a fresh test.

All runs used commit `977841a` with a clean tree.

| File | What it is |
|---|---|
| `smoothed_catalog.py` | Builds `catalog-v2-jeffreys.json` from catalog v2: recovers each task's probe hits *k* from its hint, checks the round trip, and replaces k/200 by (k + 0.5)/201. Only `hint` changes. |
| `catalog-v2-jeffreys.json` | Output of the above (sha256 `d0f9ae64…2e48`). |
| `v2-b{330,1320,2640}.json`, `jeffreys-b{330,1320,2640}.json` | Run configs copied from exp-013's, with round-robin, hinted Thompson and greedy posterior mean (`ucb`, β = 0, hints), 100 seeds each. |
| `summarise.py` | Paired bootstrap against round-robin with the frozen `analysis.paired_bootstrap`. |
| `harness-summary.json` | Its output. |
| `compute_by_stratum.py` | Share of committed compute by hint tail and ground truth, from single-campaign event logs. |
| `compute-share-b1320.txt` | Its output for exp-013's b1320 policies RR, TH, HL and NH on seeds 9001–9030. |
| `toy_allocation.py` | Standalone toy model (numpy only): an exact dynamic program for small instances (`dp`), and 34-task campaigns with a correct or catalog-like prior under verification-dominated (`prior`) or LLM-like (`cost`) charges. |
| `toy-dp.json`, `toy-prior.json`, `toy-cost.json` | Its outputs. |

## Reproduce

```bash
cargo build --release
cd research/exploratory/critique-2026-12
python3 smoothed_catalog.py ../../.. catalog-v2-jeffreys.json
cd ../../..
for c in v2 jeffreys; do for b in 330 1320 2640; do
  target/release/frontier real-experiment \
    --config research/exploratory/critique-2026-12/$c-b$b.json --out /tmp/x/$c-b$b
done; done
python3 research/exploratory/critique-2026-12/summarise.py /tmp/x
python3 research/exploratory/critique-2026-12/toy_allocation.py all
```

The b1320 harness cell takes a few minutes on four cores; the toy
model's `prior` and `cost` modes take longer.

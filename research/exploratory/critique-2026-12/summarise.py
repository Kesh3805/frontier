"""Paired-by-seed summary of the exploratory critique runs.

    python research/exploratory/critique-2026-12/summarise.py RUNS_DIR

RUNS_DIR holds {v2,jeffreys}-b{330,1320,2640}/results.jsonl from
`frontier real-experiment` on the configs next to this file. Uses the frozen
`analysis.paired_bootstrap` so the intervals match the published ones.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "python"))
from frontier_py.analysis import Record, paired_bootstrap  # noqa: E402

RR = "round_robin"
TH = "thompson(k=2,hints=true)"
GR = "ucb(k=2,hints=true,beta=0)"


def load(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        out.setdefault(r["policy"], {})[r["seed"]] = r["sim_true_solved"]
    return out


def ci(d, pol):
    recs = [Record(s, arm, float(v)) for arm in (pol, RR) for s, v in d[arm].items()]
    r = paired_bootstrap(recs, pol, RR)
    return f"{r.diff:+.2f} [{r.ci_low:+.2f}, {r.ci_high:+.2f}]"


root = Path(sys.argv[1])
summary = {}
for cat in sys.argv[2:] or ("v2", "jeffreys"):
    for b in (330, 1320, 2640):
        d = load(root / f"{cat}-b{b}" / "results.jsonl")
        row = {"rr_mean": round(sum(d[RR].values()) / len(d[RR]), 2)}
        for name, pol in (("thompson", TH), ("greedy_posterior_mean", GR)):
            row[name + "_minus_rr"] = ci(d, pol)
        summary[f"{cat}-b{b}"] = row
print(json.dumps(summary, indent=1, default=str))

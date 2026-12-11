"""Write a copy of catalog v2 whose only change is the hint, recomputed from the
same 200-sample probe with a Jeffreys-smoothed hit rate (k + 0.5) / (n + 1)
instead of the plug-in k / n. Also prints the probe hit count per task."""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]) / "python"))
from frontier_py.realtasks.suite import SUITE
from frontier_py.realtasks.worker import MAX_SAMPLES, PROBE_SAMPLES, _rng, _sampler, matches

src = Path(sys.argv[1]) / "research/realtasks/catalog-v2.json"
cat = json.loads(src.read_text(encoding="utf-8"))
by_name = {t.name: t for t in SUITE}
for e in cat["tasks"]:
    task = by_name[e["name"]]
    rng = _rng("probe", task.name)
    draw = _sampler(task, ())
    k = sum(1 for _ in range(PROBE_SAMPLES) if (lambda s: s is not None and matches(s, list(task.visible)))(draw(rng)))
    q = (k + 0.5) / (PROBE_SAMPLES + 1)
    plug = min(max(1 - (1 - k / PROBE_SAMPLES) ** MAX_SAMPLES, 0.001), 0.999)
    assert abs(round(plug, 6) - e["hint"]) < 1e-6, (e["name"], plug, e["hint"])
    new = min(max(1 - (1 - q) ** MAX_SAMPLES, 0.001), 0.999)
    print(f"{e['name']:22s} hits={k:3d} hint={e['hint']:.3f} -> {new:.3f}  p_hat={e['p_hat']:.3f} dead={e['dead']}")
    e["hint"] = round(new, 6)
out = Path(sys.argv[2])
out.write_text(json.dumps(cat, indent=1) + "\n", encoding="utf-8")
print("sha256", hashlib.sha256(out.read_bytes()).hexdigest())

"""Per-stratum compute (generation + verification) from real-run event logs."""
import json, sys, collections, statistics
cat = json.load(open(sys.argv[1]))
st = {}
for t in cat["tasks"]:
    tail = "high" if t["hint"] >= 0.9 else "low" if t["hint"] <= 0.1 else "mid"
    st[t["problem_id"] + ".goal"] = f"{tail}_{'dead' if t['dead'] else 'solv'}"
agg = collections.defaultdict(lambda: collections.defaultdict(list))
for path in sys.argv[2:]:
    pol = path.split("/")[-2].split("_")[0]
    ev = [json.loads(l)["event"] for l in open(path)]
    task = {}
    comp = collections.Counter(); att = collections.Counter(); ver = collections.Counter()
    for e in ev:
        if e["type"] == "attempt_dispatched":
            task[e["attempt_id"]] = e["task_id"]
        elif e["type"] == "attempt_finished":
            s = st[task[e["attempt_id"]]]
            comp[s] += e["usage"]["compute_units"]; att[s] += 1
        elif e["type"] == "verification_finished":
            s = st[task[e["attempt_id"]]]
            comp[s] += e["receipt"]["cost_units"]; ver[s] += 1
    tot = sum(comp.values())
    for s in set(st.values()):
        agg[pol][s + "_cu_share"].append(comp[s] / tot)
        agg[pol][s + "_att"].append(att[s])
        agg[pol][s + "_ver"].append(ver[s])
for pol, d in sorted(agg.items()):
    print(pol, "n=%d" % len(d["high_dead_att"]))
    for k in sorted(d):
        print("   %-24s %.3f" % (k, statistics.mean(d[k])))

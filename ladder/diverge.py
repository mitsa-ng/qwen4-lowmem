"""Where do the greedy ids of two ladder rungs first differ, and how close were the two candidates there?
usage: diverge.py A.ids.json B.ids.json ..."""
import json, math, sys
runs = {p.split("/")[-1].removesuffix(".ids.json"): json.load(open(p)) for p in sys.argv[1:]}
names = list(runs)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        ta, tb = runs[a]["tokens"], runs[b]["tokens"]
        k = next((j for j, (x, y) in enumerate(zip(ta, tb)) if x != y), min(len(ta), len(tb)))
        line = f"{a} vs {b}: first {k} of {len(ta)} ids equal"
        if k < min(len(ta), len(tb)):
            for n in (a, b):
                top = runs[n]["probs"][k]["top_logprobs"]
                line += f" | {n} at {k}: " + ", ".join(f"{t['token']!r} p={math.exp(t['logprob']):.3f}" for t in top)
        print(line)

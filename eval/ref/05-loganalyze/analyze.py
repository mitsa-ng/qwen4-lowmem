import json
import math
import re
import sys
from collections import Counter, defaultdict

n = skipped = err = 0
cnt, lat = Counter(), defaultdict(list)
for line in open(sys.argv[1], encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.strip():
        continue
    f = line.split(" ")
    try:
        if len(f) != 5:
            raise ValueError
        status, ms = int(f[3]), float(f[4])
    except ValueError:
        skipped += 1
        continue
    p = "/".join(":id" if re.fullmatch(r"\d+", s) else s for s in f[2].split("?")[0].split("/"))
    n += 1
    err += status >= 500
    cnt[p] += 1
    lat[p].append(ms)
top = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
print(json.dumps({"requests": n, "skipped": skipped, "error_rate": round(err / n, 4) if n else 0.0,
                  "top_paths": [list(x) for x in top],
                  "p95_ms": {p: round(sorted(v)[math.ceil(0.95 * len(v)) - 1], 2) for p, v in lat.items()}}))

import json
import math
import sys
from collections import Counter, defaultdict


def normalize(path):
    path = path.split("?", 1)[0]
    return "/".join(":id" if seg.isdigit() else seg for seg in path.split("/"))


def main():
    requests = 0
    skipped = 0
    errors = 0
    counts = Counter()
    lats = defaultdict(list)
    with open(sys.argv[1]) as fh:
        for line in fh:
            if not line.strip():
                continue
            fields = line.split()
            if len(fields) != 5:
                skipped += 1
                continue
            try:
                status = int(fields[3])
                latency = float(fields[4])
            except ValueError:
                skipped += 1
                continue
            requests += 1
            if status >= 500:
                errors += 1
            norm = normalize(fields[2])
            counts[norm] += 1
            lats[norm].append(latency)
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    p95 = {
        p: round(sorted(v)[math.ceil(0.95 * len(v)) - 1], 2) for p, v in lats.items()
    }
    print(json.dumps({
        "requests": requests,
        "skipped": skipped,
        "error_rate": round(errors / requests, 4) if requests else 0.0,
        "top_paths": [[p, c] for p, c in top],
        "p95_ms": p95,
    }))


if __name__ == "__main__":
    main()

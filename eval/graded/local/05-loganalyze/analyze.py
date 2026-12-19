#!/usr/bin/env python3
"""Analyze a web server access log and print a JSON summary."""

import json
import math
import sys
from collections import defaultdict


def normalize(path):
    path = path.split("?", 1)[0]
    segs = path.split("/")
    for i, seg in enumerate(segs):
        if seg.isdigit():
            segs[i] = ":id"
    return "/".join(segs)


def main():
    with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    requests = 0
    skipped = 0
    errors = 0
    counts = defaultdict(int)
    latencies = defaultdict(list)

    for line in lines:
        if not line.strip():
            continue
        fields = line.strip().split(" ")
        if len(fields) != 5:
            skipped += 1
            continue
        _, method, path, status, lat = fields
        try:
            status = int(status)
        except ValueError:
            skipped += 1
            continue
        try:
            lat = float(lat)
        except ValueError:
            skipped += 1
            continue
        requests += 1
        if status >= 500:
            errors += 1
        norm = normalize(path)
        counts[norm] += 1
        latencies[norm].append(lat)

    top_paths = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    top_paths = [[p, c] for p, c in top_paths]

    p95 = {}
    for p, lats in latencies.items():
        lats.sort()
        rank = math.ceil(0.95 * len(lats))
        p95[p] = round(lats[rank - 1], 2)

    result = {
        "requests": requests,
        "skipped": skipped,
        "error_rate": round(errors / requests, 4) if requests else 0.0,
        "top_paths": top_paths,
        "p95_ms": p95,
    }
    print(json.dumps(result))


if __name__ == "__main__":
    main()

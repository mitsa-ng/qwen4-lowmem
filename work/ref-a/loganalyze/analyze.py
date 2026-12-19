"""Summarize a web server access log as JSON: python3 analyze.py LOGFILE"""
import json
import re
import sys
from collections import defaultdict

_STATUS = re.compile(r"[0-9]+")
_LATENCY = re.compile(r"[0-9]+(?:\.[0-9]*)?|\.[0-9]+")


def normalize(path):
    path = path.split("?", 1)[0]
    return "/".join(":id" if seg.isascii() and seg.isdigit() else seg for seg in path.split("/"))


def analyze(lines):
    latencies = defaultdict(list)
    requests = skipped = errors = 0
    for line in lines:
        line = line.rstrip("\r\n")
        if not line.strip():
            continue
        fields = line.split(" ")
        if len(fields) != 5 or not _STATUS.fullmatch(fields[3]) or not _LATENCY.fullmatch(fields[4]):
            skipped += 1
            continue
        requests += 1
        if int(fields[3]) >= 500:
            errors += 1
        latencies[normalize(fields[2])].append(float(fields[4]))

    counts = sorted(((p, len(v)) for p, v in latencies.items()), key=lambda pc: (-pc[1], pc[0]))
    p95 = {}
    for path, vals in sorted(latencies.items()):
        vals.sort()
        # integer ceil(0.95 * n): float 0.95 * n can land a hair above an integer
        p95[path] = round(vals[(95 * len(vals) + 99) // 100 - 1], 2)
    return {
        "requests": requests,
        "skipped": skipped,
        "error_rate": round(errors / requests, 4) if requests else 0.0,
        "top_paths": [[p, c] for p, c in counts[:3]],
        "p95_ms": p95,
    }


def main(argv):
    if len(argv) != 2:
        print("usage: python3 analyze.py LOGFILE", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8", errors="replace") as f:
        print(json.dumps(analyze(f)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

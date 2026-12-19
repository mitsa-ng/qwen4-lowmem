import json
import math
import os
import re
import subprocess
import sys
import unittest
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def expect(path):
    n = skipped = err = 0
    cnt, lat = Counter(), defaultdict(list)
    for line in open(path, encoding="utf-8"):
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
    return {"requests": n, "skipped": skipped, "error_rate": round(err / n, 4),
            "top_paths": [list(x) for x in top],
            "p95_ms": {p: round(sorted(v)[math.ceil(0.95 * len(v)) - 1], 2) for p, v in lat.items()}}


class T(unittest.TestCase):
    def run_on(self, name):
        path = os.path.join(HERE, name)
        out = subprocess.run([sys.executable, "analyze.py", path], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        got, want = json.loads(out.stdout), expect(path)
        self.assertEqual(set(got), set(want))
        self.assertEqual(got["requests"], want["requests"])
        self.assertEqual(got["skipped"], want["skipped"])
        self.assertAlmostEqual(got["error_rate"], want["error_rate"], places=4)
        self.assertEqual([list(x) for x in got["top_paths"]], want["top_paths"])
        self.assertEqual(set(got["p95_ms"]), set(want["p95_ms"]))
        for p, v in want["p95_ms"].items():
            self.assertAlmostEqual(got["p95_ms"][p], v, places=2, msg=p)

    def test_other(self):
        self.run_on("other.log")

    def test_tie(self):
        self.run_on("tie.log")


if __name__ == "__main__":
    unittest.main()

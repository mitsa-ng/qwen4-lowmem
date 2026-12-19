"""How much expert cache does a workload need? Replays one recorded routing trace at any cache size.

The trace comes from llama.cpp (LLAMA_MOE_CACHE_TRACE). Routing does not depend on the cache, so one run gives the
whole curve. Three policies per size, counted on the decode steps only (batches of at most 8 tokens):
  engine  llama.cpp's own cache policy, replayed by the copy of its logic in scripts/moe-cache-tune.py
  LRU     plain least-recently-used, from kimi-k3-in-c/tools/sim_cache.py
  Belady  the offline optimum from the same file: no real cache can beat it

usage: replay.py TRACE [size_mib ...]
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tune = load("tune", f"{ROOT}/llama.cpp/scripts/moe-cache-tune.py")
k3 = load("k3", f"{ROOT}/ref-kimi-k3-in-c/tools/sim_cache.py")

trace = tune.read_trace(sys.argv[1])
sizes = [int(x) for x in sys.argv[2:]] or [512, 1024, 2048, 3072, 4096, 6144, 8192, 10240]
n_layer, n_used, groups, records = trace
decode = [(il, n, ids) for il, n, ids in records if len(ids) // n <= tune.MAX_BATCH]
first = min(il for il, _, _ in records)
tokens = sum(len(ids) // n for il, n, ids in decode if il == first)
keys = [(il << 20) | e for il, n, ids in decode for e in dict.fromkeys(ids)]   # an expert is fetched once per step
expert_mib = sum(g.expert_bytes * len(g.layers) for g in groups) / sum(len(g.layers) for g in groups) / 2 ** 20
pool = sum(len(g.layers) * g.n_expert for g in groups)
distinct = len(set(keys))
assert tokens > 0 and keys, "trace has no decode steps"

print(f"{len(records)} records, {tokens} decode tokens, {len(keys)} expert fetches ({len(keys) / tokens:.0f} per token)")
print(f"pool {pool} experts, {expert_mib:.2f} MiB each on average, {pool * expert_mib / 1024:.2f} GiB in all")
print(f"distinct experts this trace touched: {distinct} ({100 * distinct / pool:.1f}% of the pool, {distinct * expert_mib / 1024:.2f} GiB)")
print(f"with no cache: {len(keys) / tokens * expert_mib:.0f} MiB read per token\n")
print("cache MiB   slots  engine MiB/tok   engine hit      LRU   Belady")
for mib in sizes:
    up, cpu = tune.replay((n_layer, n_used, groups, decode), mib, 0.0, 0)
    read = (up + cpu) * 1024
    slots = int(mib / expert_mib)
    print(f"{mib:9d} {slots:7d} {read:15.1f} {100 * (1 - read / (len(keys) / tokens * expert_mib)):11.1f}% "
          f"{100 * k3.lru(keys, slots) / len(keys):7.1f}% {100 * k3.belady(keys, slots) / len(keys):7.1f}%")
print(f"\ncompulsory misses cap any policy at {100 * (len(keys) - distinct) / len(keys):.1f}% on this trace.")

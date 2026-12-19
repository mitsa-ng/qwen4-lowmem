"""One realistic decode workload through the whole stack: a coding request with thinking, like an agent turn.
usage: workload.py LABEL [max_tokens]   prints llama.cpp's generation rate over the request and over its last third"""
import json, re, sys, time, urllib.request
label, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1800
body = {"model": "swift-qwen4", "max_tokens": n, "temperature": 0, "messages": [{"role": "user", "content":
        "Write a Python module `ttlcache.py`: a thread-safe cache with per-key TTL and LRU eviction at a size limit, "
        "an injectable clock for tests, and hit/miss/eviction counters. Then write pytest tests for it covering expiry, "
        "eviction order, counter values and concurrent access. Explain each design decision briefly after the code."}]}
t = time.time()
req = urllib.request.Request("http://127.0.0.1:8092/v1/chat/completions", json.dumps(body).encode(),
                             {"Content-Type": "application/json", "Authorization": "Bearer local"})
r = json.load(urllib.request.urlopen(req, timeout=7200))
rates = [float(x) for x in re.findall(r"tg_3s = +([\d.]+)", open("logs/llama.log", errors="replace").read())]
tail = rates[len(rates) * 2 // 3:]
print(json.dumps({"label": label, "completion_tokens": r["usage"]["completion_tokens"], "seconds": round(time.time() - t, 1),
                  "tok_s_overall": round(r["usage"]["completion_tokens"] / (time.time() - t), 2),
                  "tok_s_last_third_median": sorted(tail)[len(tail) // 2] if tail else None,
                  "tok_s_3s_windows": rates}))

"""One engine measurement against the running llama-server: read a fixed ~3k-token prompt cold, generate 160 tokens greedy.
Prints prompt and generation rates from llama.cpp's own timings, with the memory the machine shows afterwards.
usage: bench.py LABEL [runs]"""
import json
import subprocess
import sys
import urllib.request

label, runs = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3
PARA = ("The harbour master kept a ledger of every vessel that entered the bay, noting its tonnage, its cargo and the "
        "name of its captain. In winter the entries grew sparse, and whole pages recorded nothing but the weather. ")


def mem():
    pid = open("logs/llama.pid").read().strip()
    rss = int(subprocess.run(["ps", "-o", "rss=", "-p", pid], capture_output=True, text=True).stdout or 0) / 1048576
    vm = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
    wired = next(int(x.split()[-1].rstrip(".")) for x in vm.splitlines() if "wired" in x) * 16384 / 2 ** 30
    return round(rss, 2), round(wired, 2)


for i in range(runs):
    # a different first sentence each run, so nothing of the prompt is reused from the cache
    body = {"prompt": f"Ledger volume {label}-{i}.\n" + PARA * 70 + "\nSummarise the ledger in detail:\n",
            "n_predict": 160, "temperature": 0, "cache_prompt": False}
    req = urllib.request.Request("http://127.0.0.1:8091/completion", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=3600))
    t = r["timings"]
    rss, wired = mem()
    print(json.dumps({"label": label, "run": i, "prompt_n": t["prompt_n"], "prompt_tok_s": round(t["prompt_per_second"], 1),
                      "gen_n": t["predicted_n"], "gen_tok_s": round(t["predicted_per_second"], 1),
                      "llama_rss_gib": rss, "system_wired_gib": wired}), flush=True)

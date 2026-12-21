"""Code-generation speed against the running llama-server: one fixed coding prompt, greedy, N tokens.
Prints decode rate and, with speculative decoding, how many drafted tokens were accepted. usage: codebench.py LABEL [runs] [n]"""
import json, sys, urllib.request

label = sys.argv[1]
runs = int(sys.argv[2]) if len(sys.argv) > 2 else 2
n = int(sys.argv[3]) if len(sys.argv) > 3 else 400
PROMPT = ("<|im_start|>user\nWrite a complete Python module `inventory.py`: a dataclass Item(sku, name, qty, price), "
          "a class Inventory with add, remove, restock, total_value, low_stock(threshold) and to_json/from_json, full type hints "
          "and docstrings, then pytest tests covering every method. Code only.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")
for i in range(runs):
    body = {"prompt": PROMPT + " " * i, "n_predict": n, "temperature": 0, "cache_prompt": False}
    req = urllib.request.Request("http://127.0.0.1:8091/completion", json.dumps(body).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=7200))
    t = r["timings"]
    out = {"label": label, "run": i, "gen_n": t["predicted_n"], "gen_tok_s": round(t["predicted_per_second"], 2),
           "prompt_tok_s": round(t["prompt_per_second"], 1)}
    for k in ("draft_n", "draft_n_accepted"):
        if k in t:
            out[k] = t[k]
    print(json.dumps(out), flush=True)

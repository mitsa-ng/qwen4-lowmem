"""Ask each question once over an OpenAI-compatible endpoint and grade by exact match on the final ANSWER line.
usage: run_single.py URL MODEL OUT.jsonl [reasoning_effort]"""
import json
import re
import sys
import time
import urllib.request

url, model, out = sys.argv[1:4]
effort = sys.argv[4] if len(sys.argv) > 4 else None
RULE = "\n\nWork it out, then end your reply with one line of the form `ANSWER: <answer>` and nothing after it."


def norm(s):
    return re.sub(r"[\s`*]", "", s).strip(".")


done = 0
with open(out, "w") as f:
    for line in open("single/questions.jsonl"):
        q = json.loads(line)
        body = {"model": model, "max_tokens": 12000, "messages": [{"role": "user", "content": q["question"] + RULE}]}
        if effort:
            body["reasoning_effort"] = effort
        t = time.time()
        try:
            req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", json.dumps(body).encode(),
                                         {"Content-Type": "application/json", "Authorization": "Bearer local"})
            r = json.load(urllib.request.urlopen(req, timeout=3600))
            text = r["choices"][0]["message"].get("content") or ""
            usage = r.get("usage", {})
        except Exception as e:                          # a failed call is a wrong answer, and the run goes on
            text, usage = f"ERROR {e}", {}
        m = re.findall(r"ANSWER:\s*(.+)", text)
        got = m[-1] if m else ""
        ok = norm(got) == norm(q["answer"])
        done += ok
        rec = {"id": q["id"], "ok": ok, "got": got, "want": q["answer"], "seconds": round(time.time() - t, 1),
               "completion_tokens": usage.get("completion_tokens"),
               "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")}
        f.write(json.dumps(rec) + "\n")
        f.flush()
        print(rec, flush=True)
print(f"{done} correct")

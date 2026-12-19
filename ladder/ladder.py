"""Memory ladder for Qwen4 on this Mac, after kimi-k3-in-c's benchmarks/memory-ladder.sh.

Each rung starts llama-server cold (model files evicted from the page cache), runs the same prompt REPS times
with greedy decoding, and records what does not depend on the stopwatch: the generated ids, the expert cache's
hits and bytes read, and how much of the model files the page cache holds. Output: ladder/out/ladder.tsv

usage: ladder.py [rung label ...]      env: REPS (default 3), GEN (default 256)
"""
import ctypes, hashlib, json, os, re, signal, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = f"{ROOT}/models/Swift-Qwen4-35B-A3B-GSQ-RCO-IQ3_S.gguf"
NGRAM = f"{ROOT}/models/Swift-Qwen4-35B-A3B-engram-IQ4_NL.gguf_file"
OUT = f"{ROOT}/ladder/out"
URL = "http://127.0.0.1:8091"
COMMON = "-c 65536 -np 1 -ctk q8_0 -ctv q8_0 --cache-ram 1024 -lv 4"
DIO = {"LLAMA_MOE_CACHE_DIRECT_IO": "1"}   # expert reads skip the page cache, so the cache size is the whole expert memory
RUNGS = {
    "cpu-only": ("-ngl 0", {}),                                  # the page cache is the only expert cache, unbounded
    **{f"trunk+{m}": (f"-ngl 99 -cmoe --moe-cache-mib {m}", DIO) for m in (256, 512, 1024, 2048, 4096, 6144, 8192)},
    "trunk+2048-mmap": ("-ngl 99 -cmoe --moe-cache-mib 2048", {"LLAMA_MOE_CACHE_DIRECT_IO": "0"}),
}
PARA = ("The harbour master kept a ledger of every vessel that entered the bay, noting its tonnage, its cargo and the "
        "name of its captain. In winter the entries grew sparse, and whole pages recorded nothing but the weather. ")
PROMPT = "Ledger volume one.\n" + PARA * 70 + "\nSummarise the ledger in detail:\n"
PG = 16384

libc = ctypes.CDLL(None, use_errno=True)
libc.mmap.restype = ctypes.c_void_p
libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_longlong]
libc.mincore.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
libc.msync.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
libc.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]


def page_cache(path, evict=False):
    """GiB of the file the page cache holds. evict=True drops what is not wired (msync MS_INVALIDATE) first."""
    n = os.path.getsize(path)
    fd = os.open(path, os.O_RDONLY)
    addr = libc.mmap(None, n, 1, 1, fd, 0)   # PROT_READ, MAP_SHARED
    os.close(fd)
    assert addr not in (None, ctypes.c_void_p(-1).value), "mmap failed"
    if evict:
        libc.msync(addr, n, 2)
    vec = (ctypes.c_ubyte * ((n + PG - 1) // PG))()
    assert libc.mincore(addr, n, vec) == 0, "mincore failed"
    libc.munmap(addr, n)
    return sum(b & 1 for b in vec) * PG / 2 ** 30


def footprint(pid):
    try:
        out = subprocess.run(["footprint", str(pid)], capture_output=True, text=True, timeout=40).stdout
    except subprocess.TimeoutExpired:
        return float("nan"), float("nan")
    now = re.search(r"phys_footprint: (\d+) MB", out)
    peak = re.search(r"phys_footprint_peak: (\d+) MB", out)
    return (int(now.group(1)) if now else float("nan")), (int(peak.group(1)) if peak else float("nan"))


def wired():
    vm = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
    return next(int(x.split()[-1].rstrip(".")) for x in vm.splitlines() if "wired" in x) * PG / 2 ** 30


def run(label, reps, gen, tsv):
    flags, env = RUNGS[label]
    cold = [page_cache(p, evict=True) for p in (MODEL, NGRAM)]
    wired0 = wired()
    log = open(f"{OUT}/{label}.log", "w")
    srv = subprocess.Popen([f"{ROOT}/llama.cpp/build/bin/llama-server", "-m", MODEL, "--ple", NGRAM, "--host", "127.0.0.1",
                            "--port", "8091", *COMMON.split(), *flags.split()], stdout=log, stderr=log, env={**os.environ, **env})
    try:
        for _ in range(300):
            if srv.poll() is not None:
                raise RuntimeError(f"{label}: llama-server exited, see {log.name}")
            try:
                urllib.request.urlopen(URL + "/health", timeout=2)
                break
            except OSError:
                time.sleep(2)
        # the loader's read-ahead filled the page cache; drop it so what is resident afterwards is what the run needs
        page_cache(MODEL, evict=True)
        rows = []
        for rep in range(reps):
            body = {"prompt": PROMPT, "n_predict": gen, "temperature": 0, "cache_prompt": False, "return_tokens": True,
                    "n_probs": 2}
            req = urllib.request.Request(URL + "/completion", json.dumps(body).encode(), {"Content-Type": "application/json"})
            r = json.load(urllib.request.urlopen(req, timeout=3600))
            t = r["timings"]
            fp, peak = footprint(srv.pid)
            # ids with the two most likely tokens at each step: enough to tell a near-tie from a wrong weight
            json.dump({"tokens": r["tokens"], "probs": r.get("completion_probabilities")}, open(f"{OUT}/{label}.ids.json", "w"))
            rows.append([label, rep, t["prompt_n"], round(t["prompt_per_second"], 1), t["predicted_n"],
                         round(t["predicted_per_second"], 2), fp, peak, round(wired() - wired0, 2),
                         round(page_cache(MODEL), 2), round(page_cache(NGRAM), 2),
                         hashlib.sha256(json.dumps(r["tokens"]).encode()).hexdigest()[:12]])
            print("\t".join(map(str, rows[-1])), flush=True)
    finally:
        srv.send_signal(signal.SIGINT)
        try:
            srv.wait(60)
        except subprocess.TimeoutExpired:
            srv.kill()
        log.close()
    text = open(log.name, errors="replace").read()
    small = re.search(r"ubatch <= 8: hits = (\d+), misses = (\d+).*?uploaded = ([\d.]+) MiB", text)
    dio = re.search(r"direct I/O: ([\d.]+) MiB read", text)
    stats = [small.group(1), small.group(2), small.group(3)] if small else ["-", "-", "-"]
    with open(tsv, "a") as f:
        for row in rows:
            f.write("\t".join(map(str, row + stats + [dio.group(1) if dio else "-", round(sum(cold), 2)])) + "\n")
    return {row[-1] for row in rows}


if __name__ == "__main__":
    reps, gen = int(os.environ.get("REPS", 3)), int(os.environ.get("GEN", 256))
    labels = sys.argv[1:] or list(RUNGS)
    assert reps > 0 and all(x in RUNGS for x in labels), f"rungs: {list(RUNGS)}"
    os.makedirs(OUT, exist_ok=True)
    tsv = f"{OUT}/ladder.tsv"
    if not os.path.exists(tsv):
        open(tsv, "w").write("rung\trep\tprompt_n\tprompt_tok_s\tgen_n\tgen_tok_s\tfootprint_mb\tfootprint_peak_mb\twired_delta_gib\t"
                             "model_in_page_cache_gib\tngram_in_page_cache_gib\tids_sha\tdecode_hits\tdecode_misses\t"
                             "decode_uploaded_mib\tdirect_io_mib\tpage_cache_at_start_gib\n")
    ids = {}
    for label in labels:
        ids[label] = run(label, reps, gen, tsv)
        time.sleep(8)
    print({k: sorted(v) for k, v in ids.items()})
    print("ids identical on every rung and rep" if len(set().union(*ids.values())) == 1 else "*** ids differ, see ids_sha ***")

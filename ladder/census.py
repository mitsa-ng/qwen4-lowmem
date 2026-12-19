"""Byte census of a GGUF: which tensors are read every token (trunk) and which are
routed experts (only top-k of n touched). Writes ranges.json for govern.py."""
import json, re, sys
sys.path.insert(0, "llama.cpp/gguf-py")
from gguf import GGUFReader

def census(path):
    r = GGUFReader(path)
    n_exp = next((int(f.parts[-1][0]) for k, f in r.fields.items() if k.endswith("expert_count")), 0)
    rows = []
    for t in r.tensors:
        shape = [int(x) for x in t.shape]
        routed = n_exp > 1 and len(shape) == 3 and shape[-1] == n_exp
        rows.append(dict(name=t.name, off=int(t.data_offset), size=int(t.n_bytes),
                         shape=shape, type=t.tensor_type.name, routed=routed))
    return n_exp, rows

if __name__ == "__main__":
    out = {}
    for path in sys.argv[1:]:
        n_exp, rows = census(path)
        out[path] = dict(n_exp=n_exp, tensors=rows)
        G = 2**30
        tot = sum(t["size"] for t in rows)
        ex = sum(t["size"] for t in rows if t["routed"])
        print(f"{path}\n  tensors {len(rows)}  total {tot/G:.2f} GiB  n_expert {n_exp}")
        print(f"  routed experts {ex/G:.2f} GiB   everything else {(tot-ex)/G:.2f} GiB")
        kinds = {}
        for t in rows:
            k = re.sub(r"\d+", "N", t["name"])
            a = kinds.setdefault(k, [0, 0, t["type"], t["shape"], t["routed"]])
            a[0] += 1; a[1] += t["size"]
        for k, (n, s, ty, sh, ro) in sorted(kinds.items(), key=lambda kv: -kv[1][1])[:40]:
            print(f"    {s/G:8.3f} GiB x{n:<3} {ty:8} {str(sh):24} {'ROUTED' if ro else '      '} {k}")
    json.dump(out, open("ladder/ranges.json", "w"))

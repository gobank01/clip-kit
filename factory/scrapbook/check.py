"""Validate spec: every `at` word exists in its line (before paying for voice)."""
import json, sys
S = json.load(open(sys.argv[1])); bad = 0
from pathlib import Path
SAY = {k: v for k, v in json.loads((Path(__file__).parents[1] / "skill/scripts/say.json").read_text()).items() if k != "_"}
say = lambda t: [t := t.replace(k, v) for k, v in SAY.items()][-1] if SAY else t
L = [say(l) for l in S["lines"]]
for si, sc in enumerate(S["scenes"]):
    for it in sc.get("items", []):
        for k in ("at", "at2", "dim"):
            a = it.get(k)
            if isinstance(a, list) and a[1] not in L[a[0]]: print(f"  ✗ scene {si} {k} {a}"); bad += 1
            elif k == "at" and isinstance(a, list) and (it.get("logo") or it.get("pol")) and a[0] == len(L) - 1 or (k == "at" and isinstance(a, list) and it.get("logo") and L[a[0]].rindex(a[1]) > len(L[a[0]]) * 0.75 and (si + 1 < len(S["scenes"]) and S["scenes"][si + 1].get("from") == a[0] + 1)):
                print(f"  ⚠ scene {si} logo at line end {a} — shows <0.5s, move earlier")
    for it in sc.get("items", []):
        for n in [v for kk, v in it.items() if kk == "pol"] + ([sc["bg"][4:]] if sc.get("bg", "").startswith("img:") else []):
            if n not in S["images"] and n not in ("desk_wood", "desk_mat"): print(f"  ✗ image {n}"); bad += 1
print(f"{sys.argv[1]}: {len(L)} lines · {sum(map(len, L))} chars · {'OK' if not bad else str(bad) + ' bad'}")

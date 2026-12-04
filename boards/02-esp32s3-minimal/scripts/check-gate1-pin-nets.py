#!/usr/bin/env python3
"""关卡一：把原理图网表里读回的「每只脚 → 网络」和设计意图表 nets.json 逐脚对账。
用法（在本目录的上一级运行）：python3 scripts/check-gate1-pin-nets.py outputs/netlist/netlist-jlceda.json scripts/nets.json [位号]
给了位号就只对那一颗（比如 U2），并把逐脚结果打印出来。"""
import json, sys
nl = json.load(open(sys.argv[1])); want = json.load(open(sys.argv[2]))["nets"]; only = sys.argv[3] if len(sys.argv) > 3 else None
got = {}
for c in nl["components"].values():
    ref = c["props"]["Designator"]
    for p in c["pinInfoMap"].values():
        got[f"{ref}.{p['number']}"] = (p.get("net") or "", p.get("name") or "")
keys = sorted(set(got) | set(want)); mism = []; n = 0
for k in keys:
    if only and not k.startswith(only + "."): continue
    n += 1
    w = want.get(k); g = got.get(k)
    wnet = None if w is None else ("" if w[0] == "NC" else w[0].upper())
    gnet = None if g is None else g[0].upper()
    ok = (wnet == gnet)
    if only: print(f"{k:8} 库引脚名={g[1] if g else '-':6} 设计意图={w[0] if w else '-':8} 读回={g[0] if g else '-':8} {'一致' if ok else '不一致 <<<'}")
    if not ok: mism.append((k, w, g))
print(f"对账引脚数: {n} | 设计意图表: {len([k for k in want if not only or k.startswith(only+'.')])} | 网表读回: {len([k for k in got if not only or k.startswith(only+'.')])} | 差异数: {len(mism)}")
for m in mism: print("  差异:", m)
sys.exit(1 if mism else 0)

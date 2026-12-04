#!/usr/bin/env python3
"""关卡二（这块板特有）：元件库里模组符号的「引脚号 → 引脚名」，对乐鑫官方手册 Table 3-1 Pin Definitions，逐脚比。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/gate2-u2-official-pins.py <官方手册摘录.txt> <嘉立创 JSON 网表> <位号> [--allow 引脚号:官方名=库里名 ...]

这块板自己的部分只有「怎么从这份手册的文本里把引脚表解析出来」；逐脚比对用的是 tools/pincmp.py 里的通用函数
（规则同 SamePinout：转大写、去空白后比）。
--allow 登记的是人看过原文、确认只是叫法不同的脚；登记过的不一致不拦，没登记的不一致会让这道关卡不过（退出码 1）。

官方表是从 PDF 转出的文本里按行解析的（每行：名字 [脚注字母] 编号 类型 功能）。
注意：第 18、20、22 脚的功能说明在 PDF 里折成了三行，名字和编号那一行后面是空的，正则要允许「类型后面没有内容」。
解析出的脚数不是 41 就直接判不过：宁可停下，也不拿半张表去比。"""
import os
import re
import sys

sys.path.insert(0, os.environ.get("OLB_TOOLS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import pincmp  # noqa: E402

EXPECT_PINS = 41

args = [a for a in sys.argv[1:] if not a.startswith("--")]
allow = {}
if "--allow" in sys.argv:
    for item in sys.argv[sys.argv.index("--allow") + 1:]:
        num, pair = item.split(":", 1)
        allow[num] = tuple(pair.split("=", 1))
excerpt, netlist, ref = args[0], args[1], args[2]

txt = open(excerpt, encoding="utf-8").read()
sec = txt[txt.index("Table 3-1. Pin Definitions"):txt.index("===== 4 Boot Configurations")]
official, func = {}, {}
for line in sec.splitlines():
    m = re.match(r"^\s+([A-Z0-9]+)(?:\s[abc])?\s+(\d{1,2})\s+(I/O/T|P|I)(?:\s+(.*))?$", line)
    if m:
        official[m.group(2)] = m.group(1)
        func[m.group(2)] = (m.group(4) or "（功能说明在 PDF 里折到了上下行）").strip()

lib = {n: q["name"] for n, q in pincmp.load_netlist(netlist)[ref]["pins"].items()}
r = pincmp.compare_pins(official, lib)
same = sum(x["same"] for x in r["rows"])
unregistered = []
for x in r["rows"]:
    n = x["pin"]
    note = ""
    if not x["same"]:
        if allow.get(n) == (x["name_a"], x["name_b"]):
            note = "（已登记：只是叫法不同）"
        else:
            unregistered.append(n)
    print(f"{n:>2}  官方={x['name_a'] or '-':5} 库符号={x['name_b'] or '-':5} {'一致' if x['same'] else '不一致 <<<'}  官方功能: {func.get(n, '')[:60]}{note}")
print(f"官方表解析出 {len(official)} 脚 | 库符号 {len(lib)} 脚 | 一致 {same} | 不一致 {len(r['different_pins'])}"
      f"（其中已登记 {len(r['different_pins']) - len(unregistered)}，没登记 {len(unregistered)}）")
if len(official) != EXPECT_PINS:
    print(f"不过：官方表应该解析出 {EXPECT_PINS} 脚，实际 {len(official)}，先看解析是不是漏了折行")
    sys.exit(1)
sys.exit(1 if unregistered else 0)

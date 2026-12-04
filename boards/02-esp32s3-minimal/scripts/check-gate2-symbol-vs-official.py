#!/usr/bin/env python3
"""关卡二：元件库里模组符号的「引脚号 → 引脚名」，对乐鑫官方手册 Table 3-1 Pin Definitions，逐脚比。
用法：python3 scripts/check-gate2-symbol-vs-official.py evidence/official/espressif-wroom1-datasheet-v1.8-excerpts.txt evidence/12-u2-pin-nets-from-schematic.json
官方表是从 PDF 转出的文本里按行解析的（每行：名字 [脚注字母] 编号 类型 功能）。
注意：第 18、20、22 脚的功能说明在 PDF 里折成了三行，名字和编号那一行后面是空的，正则要允许「类型后面没有内容」。"""
import json, re, sys
txt = open(sys.argv[1]).read()
sec = txt[txt.index("Table 3-1. Pin Definitions"):txt.index("===== 4 Boot Configurations")]
official = {}
for line in sec.splitlines():
    m = re.match(r"^\s+([A-Z0-9]+)(?:\s[abc])?\s+(\d{1,2})\s+(I/O/T|P|I)(?:\s+(.*))?$", line)
    if m: official[m.group(2)] = (m.group(1), m.group(3), (m.group(4) or "（功能说明在 PDF 里折到了上下行）").strip())
lib = {p["pin"]: p["name"] for p in json.load(open(sys.argv[2]))["value"]["pins"]}
same = diff = 0; rows = []
for n in sorted(set(official) | set(lib), key=int):
    o = official.get(n); l = lib.get(n)
    ok = o is not None and l is not None and o[0] == l
    same += ok; diff += (not ok)
    rows.append(f"{n:>2}  官方={o[0] if o else '-':5} 库符号={l if l else '-':5} {'一致' if ok else '不一致 <<<'}  官方功能: {o[2][:60] if o else ''}")
print("\n".join(rows))
print(f"官方表解析出 {len(official)} 脚 | 库符号 {len(lib)} 脚 | 一致 {same} | 不一致 {diff}")

#!/usr/bin/env python3
"""关卡二（这块板特有）：两颗传感器的库符号「引脚号 → 引脚名」，对各自厂家官方手册的引脚表，逐脚比。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/gate2-sensor-official-pins.py <官方手册摘录.txt> <嘉立创 JSON 网表> <位号> --format aht20|lsm6ds3tr-c [--allow 引脚号:官方名=库里名 ...]

这块板自己的部分只有「怎么从这两份手册的摘录里把引脚表解析出来」；逐脚比对用 tools/pincmp.py 的通用函数
（规则同 SamePinout：转大写、去空白后比）。
--allow 登记的是人看过原文、确认只是叫法不同的脚；没登记的不一致会让这道关卡不过（退出码 1）。

两份手册的表格各有各的毛病：
- aht20：奥松手册的 Table 5 在 PDF 里是一张图片，pdftotext 转不出字。摘录文件里那张表是把那一页转成图后照着抄的（摘录里标了「看图抄录」）。
  所以这一颗的「官方」一侧不是程序从 PDF 里解析出来的，是人（agent）看图抄的，可信度比下面那颗低一档。
- lsm6ds3tr-c：ST 手册的 Table 2 是文字，按行解析「引脚号 名字」。名字后面可能带脚注号 (1) (2)，要去掉；
  第 8 脚的脚注号折到了上一行；功能说明折成多行，折出来的行不是「数字 + 空白 + 名字」开头，不会被误认。
解析出的脚数不对就直接判不过：宁可停下，也不拿半张表去比。"""
import os
import re
import sys

sys.path.insert(0, os.environ.get("OLB_TOOLS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import pincmp  # noqa: E402

FORMATS = {
    "aht20": {"start": "Table 5. Sensor pin distribution", "end": "===== Table 5 END", "pins": 6,
              "row": r"^(\d)\s+([A-Z]+)\s+(\S.*)$"},
    "lsm6ds3tr-c": {"start": "===== Table 2. Pin description", "end": "===== Table 2 END", "pins": 14,
                    "row": r"^\s+(\d{1,2})\s+([A-Za-z][A-Za-z0-9/_]*)(?:\(\d\))?(?:\s+(\S.*))?$"},
}

argv = sys.argv[1:]
allow, fmt = {}, None
if "--allow" in argv:
    i = argv.index("--allow")
    for item in argv[i + 1:]:
        if item.startswith("--"):
            break
        num, pair = item.split(":", 1)
        allow[num] = tuple(pair.split("=", 1))
if "--format" in argv:
    fmt = argv[argv.index("--format") + 1]
if fmt not in FORMATS:
    print(f"不过：--format 只能是 {sorted(FORMATS)}")
    sys.exit(1)
pos = []
skip = False
for a in argv:
    if a in ("--format",):
        skip = True
        continue
    if skip:
        skip = False
        continue
    if a == "--allow":
        break
    pos.append(a)
excerpt, netlist, ref = pos[0], pos[1], pos[2]
F = FORMATS[fmt]

txt = open(excerpt, encoding="utf-8").read()
sec = txt[txt.index(F["start"]):txt.index(F["end"])]
official, func = {}, {}
for line in sec.splitlines():
    m = re.match(F["row"], line)
    if m:
        official[m.group(1)] = m.group(2)
        func[m.group(1)] = (m.group(3) or "（功能说明在 PDF 里折到了上下行）").strip()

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
    print(f"{n:>2}  官方={x['name_a'] or '-':8} 库符号={x['name_b'] or '-':8} {'一致' if x['same'] else '不一致 <<<'}  官方功能: {func.get(n, '')[:60]}{note}")
print(f"{ref}（{fmt}）：官方表解析出 {len(official)} 脚 | 库符号 {len(lib)} 脚 | 一致 {same} | 不一致 {len(r['different_pins'])}"
      f"（其中已登记 {len(r['different_pins']) - len(unregistered)}，没登记 {len(unregistered)}）")
if len(official) != F["pins"]:
    print(f"不过：官方表应该解析出 {F['pins']} 脚，实际 {len(official)}，先看解析是不是漏了折行")
    sys.exit(1)
sys.exit(1 if unregistered else 0)

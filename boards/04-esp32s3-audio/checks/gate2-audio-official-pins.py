#!/usr/bin/env python3
"""关卡二（这块板特有）：麦克风、功放的库符号「引脚号 → 引脚名」，对各自厂家官方手册的引脚表，逐脚比。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/gate2-audio-official-pins.py <官方手册摘录.txt> <嘉立创 JSON 网表> <位号> --format ics43434|max98357a [--allow 引脚号:官方名=库里名 ...]

这块板自己的部分只有「怎么从这两份手册的摘录里把引脚表解析出来」；逐脚比对用 tools/pincmp.py 的通用函数
（规则同 SamePinout：转大写、去空白后比）。--allow 登记的是人看过原文、确认只是叫法不同的脚；没登记的不一致会让这道关卡不过。

两份手册的表格各有各的毛病（解析的是 pdftotext 转出来的原样文字，不是人抄的）：
- ics43434：TDK 手册 Table 8，按行解析「引脚号 名字 类型」。第 2 脚的功能说明在 PDF 文字层里叠了两段话、转出来是乱序的，
  但「2  LR  Input」这一截是干净的，不影响解析。
- max98357a：ADI 手册 Pin Description 是一张三栏表（WLP 球号、TQFN 脚号、名字），这块板用 TQFN 一栏。毛病有三处：
  ① GAIN_SLOT 折成了上下两行（GAIN_ / SLOT），夹着 B2 那一行；② N.C. 那一行的脚号「5, 6, / 12, 13」折到了上下两行；
  ③ 裸露焊盘 EP 在官方表里没有脚号（写的是「—」）。元件库把它编成第 17 脚。脚本按「编了号的脚数 + 1」给它记号，并把这一步打印出来：
     这是我的约定，不是官方原文。
  表是按列切的（第 0–9 列 WLP、10–26 列 TQFN、27–46 列名字），切法是看转出的文字定的；解析完核对「1 到 16 每个号正好出现一次」，不对就判不过。
解析出的脚数不对就直接判不过：宁可停下，也不拿半张表去比。"""
import os
import re
import sys

sys.path.insert(0, os.environ.get("OLB_TOOLS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import pincmp  # noqa: E402

FORMATS = {
    "ics43434": {"start": "===== Table 8. Pin Function Descriptions", "end": "===== Table 8. Pin Function Descriptions（第 10 页） END", "pins": 6},
    "max98357a": {"start": "===== Pin Configurations / Pin Description", "end": "===== Pin Configurations / Pin Description（TQFN 一栏是这块板用的封装） END", "pins": 17},
}


def parse_ics43434(sec):
    official, func, notes = {}, {}, []
    for line in sec.split("\n"):
        m = re.match(r"^\s+(\d)\s+([A-Z]+)\s+(Input|Output|Ground|Power)\b\s*(.*)$", line)
        if m:
            official[m.group(1)] = m.group(2)
            func[m.group(1)] = (m.group(3) + " " + m.group(4)).strip()
    return official, func, notes


def parse_max98357a(sec):
    lines = sec.split("\n")
    start = next(i for i, ln in enumerate(lines) if ln.strip() == "Pin Description")
    lines = lines[start + 1:]
    cols = [(ln[0:10].strip(), ln[10:27].strip(), ln[27:47].strip(), ln[47:].strip()) for ln in lines]
    official, func, notes = {}, {}, []
    numbered = 0
    for i, (wlp, tq, name, fn) in enumerate(cols):
        if not (re.fullmatch(r"[A-C][1-3]", wlp) or wlp == "—"):
            continue
        prev = cols[i - 1] if i > 0 else ("", "", "", "")
        nxt = cols[i + 1] if i + 1 < len(cols) else ("", "", "", "")
        if not name:   # 名字折到了上下两行（GAIN_ / SLOT）
            name = (prev[2] if not prev[0] else "") + (nxt[2] if not nxt[0] else "")
        nums = tq
        if not nums:   # 脚号折到了上下两行（5, 6, / 12, 13）
            nums = (prev[1] if not prev[0] else "") + " " + (nxt[1] if not nxt[0] else "")
        found = re.findall(r"\d+", nums)
        if found:
            for n in found:
                if n in official:
                    notes.append(f"第 {n} 脚出现了两次（{official[n]} 和 {name}），解析有问题")
                official[n] = name
                func[n] = fn or "（功能说明在 PDF 里折到了上下行）"
                numbered += 1
        elif tq == "—" and name == "EP":
            official["EP"] = name
            func["EP"] = fn or "Exposed Pad（功能说明在上下行）"
    if "EP" in official:
        n = str(numbered + 1)
        official[n] = official.pop("EP")
        func[n] = func.pop("EP")
        notes.append(f"裸露焊盘 EP 在官方表里没有脚号（写的是「—」），按「编了号的 {numbered} 只脚之后」记作第 {n} 脚，和元件库的编法一致。这一步是约定，不是官方原文")
    missing = [str(k) for k in range(1, 17) if str(k) not in official]
    if missing:
        notes.append(f"1 到 16 号里缺了 {missing}，解析有问题")
    return official, func, notes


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
pos, skip = [], False
for a in argv:
    if a == "--format":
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
official, func, notes = (parse_ics43434 if fmt == "ics43434" else parse_max98357a)(sec)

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
    print(f"{n:>2}  官方={x['name_a'] or '-':10} 库符号={x['name_b'] or '-':10} {'一致' if x['same'] else '不一致 <<<'}  官方功能: {func.get(n, '')[:60]}{note}")
for t in notes:
    print("说明：" + t)
bad_parse = [t for t in notes if "解析有问题" in t]
print(f"{ref}（{fmt}）：官方表解析出 {len(official)} 脚 | 库符号 {len(lib)} 脚 | 一致 {same} | 不一致 {len(r['different_pins'])}"
      f"（其中已登记 {len(r['different_pins']) - len(unregistered)}，没登记 {len(unregistered)}）")
if len(official) != F["pins"] or bad_parse:
    print(f"不过：官方表应该解析出 {F['pins']} 脚，实际 {len(official)}；{'；'.join(bad_parse)}")
    sys.exit(1)
sys.exit(1 if unregistered else 0)

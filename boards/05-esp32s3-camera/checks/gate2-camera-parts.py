#!/usr/bin/env python3
"""关卡二（这块板特有）：三颗新器件（排线座 J2、稳压芯片 U3 ME6211C28、U4 LP5907MFX-1.5）的库符号「引脚号 → 引脚名」，对各自厂家官方资料的引脚表，逐脚比。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/gate2-camera-parts.py <官方摘录.txt> <嘉立创 JSON 网表> <位号> --format afc01|me6211|lp5907 [--footprint <libfp 存下的 json>] [--allow 引脚号:官方名=库里名 ...]

逐脚比对用 tools/pincmp.py 的通用函数（规则同 SamePinout：转大写、去空白后比）。
--allow 登记的是人看过原文、确认只是叫法不同的脚；没登记的不一致会让这道关卡不过。

两份资料各自的情况：
- afc01（钜硕 AFC01-S24FCA-00 排线座）：官方图纸上的「脚名」就是回路号 Circuit 1～24（尺寸表 24 CKTS 一行），
  另有两只固定脚（Fitting Nail）没有编号。元件库把两只固定脚编成第 25、26 脚。脚本按「回路号之后」给它们记 25、26，
  并把这一步打印出来：这是约定，不是官方原文。
  名字比对对排线座意义不大（都是数字），这一项真正要核的是封装：加 --footprint 时，读 olb.py libfp 存下的封装焊盘，
  对图纸上的推荐焊盘图核：信号焊盘 24 个、宽 0.30 长 1.30、间距 0.50；固定脚焊盘 2 个、2.00 x 1.60；
  信号焊盘一排在后、固定脚在前（开口一侧）；从上面看、开口朝下时第 1 脚在左端（图纸「Circuit 1」在左）；
  第 1 脚中心到同侧固定脚焊盘外侧 2.70；信号焊盘外端到固定脚焊盘外端 4.13。容差 ±0.10 mm（我定的，图纸上焊盘尺寸的公差是 ±0.03～0.05）。
- me6211（南京微盟 ME6211 手册 Ver07）：「引脚分配」里 ME6211CXX 一表，SOT-23-5 一栏。U3（ME6211C28）用这一表（12-05～12-06 的 U4 ME6211C15 也用它）。
- lp5907（TI LP5907 手册 SNVS798Q）：Table 4-2「Pin Functions: X2SON, SOT-23」的 SOT-23 一栏（第三列）。12-06 起 U4 是 LP5907MFX-1.5/NOPB（DBV = 5 脚 SOT-23）。
  同一份摘录里还有 Figure 4-3（DBV 顶视图，图里的字在文字层里），脚本两处都解析，两处不一致就判不过。
  12-04 的 U4 是 TI TLV75801P（tlv758p 格式，解析 TI 手册 Figure 4-2），12-05 换成 ME6211C15 后删了，旧版在 git 历史里。
  判据改动来自仓库主人 12-06 的拍板（U4 换 LP5907），不是为了让检查过。
解析出的脚数不对就直接判不过：宁可停下，也不拿半张表去比。"""
import json
import os
import re
import sys

sys.path.insert(0, os.environ.get("OLB_TOOLS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import pincmp  # noqa: E402

MM = 0.0254


def parse_afc01(txt):
    notes = []
    m = re.search(r"尺寸表 (\d+) CKTS", txt)
    n = int(m.group(1)) if m else 0
    if "Circuit 1" not in txt or n != 24:
        return {}, [f"摘录里没找到 24 CKTS 的尺寸表或「Circuit 1」，解析有问题（找到 {n}）"]
    official = {str(i): str(i) for i in range(1, n + 1)}
    if "Fitting Nail" in txt:
        official[str(n + 1)] = str(n + 1)
        official[str(n + 2)] = str(n + 2)
        notes.append(f"两只固定脚（Fitting Nail）在官方图纸上没有编号，按「回路号之后」记作第 {n + 1}、{n + 2} 脚，和元件库的编法一致。这一步是约定，不是官方原文")
    return official, notes


def parse_me6211(txt):
    sec = txt[txt.index("ME6211CXX"):]
    official = {}
    for line in sec.split("\n")[1:]:
        m = re.match(r"^\s+(\d)\s+[\d,]+\s+([A-Z]+)\s+\S", line)
        if m:
            official[m.group(1)] = m.group(2)
        elif official and line.startswith("极限参数"):
            break
    return official, []


LP5907_NAMES = r"(EN|GND|IN|N/C|OUT)"


def parse_lp5907(txt):
    """Table 4-2 的 SOT-23 一栏为准；Figure 4-3（DBV 顶视图，摘录里右半边、第 90 列以后）再解析一遍对照。"""
    notes = []
    tbl = txt[txt.index("Table 4-2. Pin Functions: X2SON, SOT-23"):txt.index("=====", txt.index("Table 4-2."))]
    official = {}
    for line in tbl.split("\n"):
        m = re.match(r"^\s*" + LP5907_NAMES + r"\s+(\d|—)\s+(\d|—)\s+\S", line)
        if m and m.group(3) != "—":
            if m.group(3) in official:
                return {}, [f"Table 4-2 的 SOT-23 一栏第 {m.group(3)} 脚出现两次，解析有问题"]
            official[m.group(3)] = m.group(1)
    fig_sec = txt[txt.index("===== 4 Pin Configuration"):txt.index("Figure 4-3.") + 200]
    fig = {}
    for line in fig_sec.split("\n"):
        right = line[90:]
        if "Figure" in right or "Table" in right:
            continue
        for name, num in re.findall(r"(?<![\w/])" + LP5907_NAMES + r"\s+(\d)\b", right):
            fig[num] = name
        for num, name in re.findall(r"\b(\d)\s+" + LP5907_NAMES + r"(?![\w/])", right):
            fig[num] = name
    notes.append("脚号取自 Table 4-2 的 SOT-23 一栏（第三列；第二列是 X2SON）；Figure 4-3（DBV 顶视图）解析出 "
                 + "、".join(f"{k} {fig[k]}" for k in sorted(fig)))
    if fig != official:
        notes.append(f"Table 4-2 和 Figure 4-3 不一致，解析有问题：表 {official}，图 {fig}")
    return official, notes


FORMATS = {"afc01": (parse_afc01, 26), "me6211": (parse_me6211, 5), "lp5907": (parse_lp5907, 5)}


def check_afc01_footprint(path):
    """对图纸的推荐焊盘图核封装。返回 (问题列表, 读数)。"""
    probs, facts = [], []
    fp = json.load(open(path, encoding="utf-8"))
    fp = fp[0] if isinstance(fp, list) else fp
    pads = {str(q["pad"]): q for q in fp["pads"]}
    sig = [pads[str(i)] for i in range(1, 25) if str(i) in pads]
    nails = [pads[k] for k in ("25", "26") if k in pads]
    tol = 0.10
    if len(sig) != 24 or len(nails) != 2:
        return [f"封装里信号焊盘 {len(sig)} 个、固定脚焊盘 {len(nails)} 个，应该 24、2 个"], facts

    def size(q):   # 焊盘的「宽 x 长」，按转角换算到封装坐标
        w, h = q["w"] * MM, q["h"] * MM
        return (h, w) if int(q.get("rot") or 0) % 180 == 90 else (w, h)
    xs = [q["x"] for q in sig]
    ys = {round(q["y"], 2) for q in sig}
    pitch = [(sig[i + 1]["x"] - sig[i]["x"]) * MM for i in range(23)]
    facts.append(f"信号焊盘 24 个，y 都在 {sorted(ys)} mil；间距 {min(pitch):.3f}～{max(pitch):.3f} mm（图纸 0.50）")
    if len(ys) != 1 or any(abs(p - 0.50) > 0.05 for p in pitch):
        probs.append("信号焊盘不在一排、或间距不是 0.50 mm（±0.05）")
    # 焊盘尺寸：短边是宽、长边是长
    dims = [sorted(size(q)) for q in sig]
    wmin, wmax = min(d[0] for d in dims), max(d[0] for d in dims)
    lmin, lmax = min(d[1] for d in dims), max(d[1] for d in dims)
    facts.append(f"信号焊盘 宽 {wmin:.3f}～{wmax:.3f} mm、长 {lmin:.3f}～{lmax:.3f} mm（图纸 0.30 x 1.30）")
    if abs(wmin - 0.30) > tol or abs(wmax - 0.30) > tol or abs(lmin - 1.30) > tol or abs(lmax - 1.30) > tol:
        probs.append("信号焊盘尺寸和图纸 0.30 x 1.30 mm 差得超过 0.10 mm")
    nd = [sorted(size(q)) for q in nails]
    facts.append(f"固定脚焊盘 {[f'{a:.2f} x {b:.2f}' for a, b in nd]} mm（图纸 1.60 x 2.00）")
    if any(abs(a - 1.60) > tol or abs(b - 2.00) > tol for a, b in nd):
        probs.append("固定脚焊盘尺寸和图纸 1.60 x 2.00 mm 差得超过 0.10 mm")
    sig_y = sig[0]["y"]
    nail_y = sum(q["y"] for q in nails) / 2
    front = -1 if nail_y < sig_y else 1          # 开口（固定脚那一侧）在 y 的哪个方向
    facts.append(f"固定脚在信号焊盘的 {'-y' if front < 0 else '+y'} 一侧（= 开口一侧）")
    # 从上面看、开口朝下（-y）时，第 1 脚应该在左（-x）。开口朝 +y 时左右反过来。
    first_left = (sig[0]["x"] < sig[-1]["x"]) if front < 0 else (sig[0]["x"] > sig[-1]["x"])
    facts.append(f"开口朝下看时第 1 脚在{'左' if first_left else '右'}端（图纸：Circuit 1 在左）")
    if not first_left:
        probs.append("开口朝下看时第 1 脚不在左端，和图纸「Circuit 1」在左不一致")
    # 第 1 脚中心到同侧固定脚焊盘外侧（图纸 2.70）
    near = min(nails, key=lambda q: abs(q["x"] - sig[0]["x"]))
    nw = size(near)[0]
    d1 = (abs(near["x"] - sig[0]["x"]) + nw / MM / 2) * MM
    facts.append(f"第 1 脚中心到同侧固定脚焊盘外侧 {d1:.2f} mm（图纸 2.70）")
    if abs(d1 - 2.70) > tol:
        probs.append(f"第 1 脚到固定脚焊盘外侧 {d1:.2f} mm，图纸 2.70")
    # 信号焊盘外端到固定脚焊盘外端（图纸 4.13）
    sl = size(sig[0])[1]
    nl = size(near)[1]
    d2 = (abs(sig_y - nail_y) * MM + sl / 2 + nl / 2)
    facts.append(f"信号焊盘外端到固定脚焊盘外端 {d2:.2f} mm（图纸 4.13）")
    if abs(d2 - 4.13) > tol:
        probs.append(f"信号焊盘外端到固定脚焊盘外端 {d2:.2f} mm，图纸 4.13")
    return probs, facts


argv = sys.argv[1:]
allow, fmt, fp_path, pos = {}, None, None, []
i = 0
while i < len(argv):
    a = argv[i]
    if a == "--format":
        fmt = argv[i + 1]; i += 2; continue
    if a == "--footprint":
        fp_path = argv[i + 1]; i += 2; continue
    if a == "--allow":
        i += 1
        while i < len(argv) and not argv[i].startswith("--"):
            num, pair = argv[i].split(":", 1)
            allow[num] = tuple(pair.split("=", 1)); i += 1
        continue
    pos.append(a); i += 1
if fmt not in FORMATS:
    print(f"不过：--format 只能是 {sorted(FORMATS)}")
    sys.exit(1)
excerpt, netlist, ref = pos[0], pos[1], pos[2]
parse, want_pins = FORMATS[fmt]
txt = open(excerpt, encoding="utf-8").read()
official, notes = parse(txt)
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
    print(f"{n:>2}  官方={x['name_a'] or '-':8} 库符号={x['name_b'] or '-':8} {'一致' if x['same'] else '不一致 <<<'}{note}")
for t in notes:
    print("说明：" + t)
fp_probs = []
if fp_path:
    fp_probs, fp_facts = check_afc01_footprint(fp_path)
    for f in fp_facts:
        print("封装：" + f)
    for p in fp_probs:
        print("封装问题：" + p)
bad_parse = len(official) != want_pins or any("解析有问题" in t for t in notes)
print(f"{ref}（{fmt}）：官方表解析出 {len(official)} 脚 | 库符号 {len(lib)} 脚 | 一致 {same} | 不一致 {len(r['different_pins'])}"
      f"（其中已登记 {len(r['different_pins']) - len(unregistered)}，没登记 {len(unregistered)}）"
      + (f" | 封装对图纸问题 {len(fp_probs)} 个" if fp_path else ""))
if bad_parse:
    print(f"不过：官方表应该解析出 {want_pins} 脚，实际 {len(official)}")
    sys.exit(1)
sys.exit(1 if unregistered or fp_probs else 0)

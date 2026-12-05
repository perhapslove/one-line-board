#!/usr/bin/env python3
"""关卡二（这块板特有）：新器件的库符号「引脚号 → 引脚名」对厂家官方资料的引脚表逐脚比；能核的再核封装。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/gate2-motor-parts.py <官方摘录.txt> <嘉立创 JSON 网表> <位号> --format drv8833|ao4485|wurth2|xfcn3
         [--footprint <libfp 存下的 json> --lcsc <立创编号>] [--allow 引脚号:官方名=库里名 ...] [--allow-fp 项目名=理由 ...]

逐脚比对用 tools/pincmp.py 的通用函数（规则同 SamePinout：转大写、去空白后比）。
--allow 登记人看过原文、确认只是叫法不同的脚；--allow-fp 登记人看过原文、确认封装和官方推荐焊盘图有出入但记进了「没核实」的项。
没登记的不一致会让这道关卡不过。解析出的脚数不对就直接判不过：宁可停下，也不拿半张表去比。

四份资料各自的情况：
- drv8833（TI SLVSAR1E 第 3–4 页 Pin Functions 表）：每行「名字 WQFN脚号 HTSSOP脚号」，取 HTSSOP 一栏。
  GND 那一行 WQFN 的号折到了上一行，只剩一个号，就是 HTSSOP 的 13。表里写「HTSSOP package has PowerPAD」，
  散热焊盘没有脚号；脚本按元件库的编法记作第 17 脚、名字取引脚图中间印的 GND (PPAD) 里的 GND，并把这一步打印出来（约定，不是原文）。
  封装（--footprint）对第 27 页 PWP0016C 推荐焊盘图核：脚距 0.65、两列焊盘中心距 5.8、焊盘 0.45 x 1.5、
  中间散热焊盘露铜 2.46 x 2.31；容差 0.10 mm（照第 5 级，我定的）。
- ao4485（AOS 手册第 1 页 SOIC-8 图）：图上没印脚号，摘录里「读作：1 S、2 S……」那一行是我看图按 SOIC-8 通用编号读的，脚本解析这一行。
- wurth2（伍尔特 691137710002）：推荐孔位图上两个孔标「1」和「End」，2 位的端子 End 就是第 2 脚，名字记作 1、2。
  封装核：孔径 1.3（图纸 Ø1,3）、孔距 5.00（Pin to Pin 5）。
- xfcn3（兴飞 PZ254V-11-03P 图纸）：3 位、间距 2.54；脚名就是 1、2、3（图纸按位数编号）。封装核孔距 2.54。"""
import json
import os
import re
import sys

sys.path.insert(0, os.environ.get("OLB_TOOLS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import pincmp  # noqa: E402

MM = 0.0254
TOL = 0.10


def parse_drv8833(txt):
    sec = txt[txt.index("===== 5 Pin Configuration"):txt.index("===== 6.1")]
    sec = sec[sec.index("Pin Functions"):]
    official, notes = {}, []
    for line in sec.split("\n"):
        m = re.match(r"^([A-Za-z][A-Za-z0-9]{1,7})\s+(\d{1,2})\s+(\d{1,2})\s", line)
        if m:
            official.setdefault(m.group(3), m.group(1))
            continue
        m = re.match(r"^(GND)\s+(\d{1,2})\s+—", line)
        if m:
            official.setdefault(m.group(2), m.group(1))
            notes.append(f"GND 那一行只剩一个号 {m.group(2)}（WQFN 的 11 折到了上一行），记作 HTSSOP 第 {m.group(2)} 脚")
    nums = sorted(official, key=int)
    if nums != [str(i) for i in range(1, 17)]:
        notes.append(f"解析有问题：HTSSOP 脚号应该正好是 1～16 各一次，实际 {nums}")
    if "HTSSOP package" in sec and "PowerPAD" in sec and "GND" in txt[txt.index("PWP Package"):txt.index("PW Package")]:
        official["17"] = "GND"
        notes.append("散热焊盘（PowerPAD）在官方表里没有脚号，按元件库的编法记作第 17 脚，名字取 HTSSOP 引脚图中间印的「GND (PPAD)」里的 GND。这一步是约定，不是官方原文")
    return official, notes


def parse_ao4485(txt):
    m = re.search(r"读作：((?:\d [A-Z]、?)+)", txt)
    if not m:
        return {}, ["解析有问题：摘录里没有「读作：1 S、2 S……」那一行"]
    official = dict(re.findall(r"(\d) ([A-Z])", m.group(1)))
    return official, ["AOS 图上没有印脚号，这张表是看图按 SOIC-8 通用编号读的（摘录末尾写明了），可信度低于程序从表格里解析的"]


def parse_wurth2(txt):
    if "Pins | 2" not in txt or "标 1" not in txt or "End" not in txt:
        return {}, ["解析有问题：摘录里没找到「Pins | 2」和孔位图上的「1 / End」"]
    return {"1": "1", "2": "2"}, ["推荐孔位图上两个孔标「1」和「End」，2 位端子的 End 记作第 2 脚"]


def parse_xfcn3(txt):
    m = re.search(r"\s03\s+5\.08\s+7\.62", txt)   # 尺寸表和左边的规格说明排在同一行上，所以不能要求行首
    if not m or "2.54" not in txt:
        return {}, ["解析有问题：图纸尺寸表里没找到 03 位那一行（A 5.08、B 7.62）"]
    return {"1": "1", "2": "2", "3": "3"}, ["图纸按位数编号，3 位的脚名记作 1、2、3（尺寸表 03 位：A 5.08、B 7.62）"]


FORMATS = {"drv8833": (parse_drv8833, 17), "ao4485": (parse_ao4485, 8), "wurth2": (parse_wurth2, 2), "xfcn3": (parse_xfcn3, 3)}


def load_fp(path, lcsc):
    data = json.load(open(path, encoding="utf-8"))
    for v in data if isinstance(data, list) else [data]:
        if v.get("lcsc") == lcsc:
            return v
    raise SystemExit(f"不过：{path} 里没有 {lcsc} 的封装")


def size(q):
    w, h = q["w"] * MM, q["h"] * MM
    return (h, w) if int(q.get("rot") or 0) % 180 == 90 else (w, h)


def fp_drv8833(fp):
    """对 TI PWP0016C 推荐焊盘图核。返回 [(项目名, 过没过, 读数)]。"""
    pads = {str(q["pad"]): q for q in fp["pads"]}
    rows = []
    sig = [pads[str(i)] for i in range(1, 17)]
    p18 = [abs(sig[i + 1]["x"] - sig[i]["x"]) * MM for i in range(7)]
    rows.append(("pitch", all(abs(p - 0.65) <= 0.05 for p in p18), f"第 1～8 脚间距 {min(p18):.3f}～{max(p18):.3f} mm（TI 0.65）"))
    span = abs(pads["1"]["y"] - pads["16"]["y"]) * MM
    rows.append(("span", abs(span - 5.8) <= TOL, f"两列焊盘中心距 {span:.3f} mm（TI 5.8）"))
    dims = [sorted(size(q)) for q in sig]
    w, l = max(d[0] for d in dims), max(d[1] for d in dims)
    rows.append(("pad_w", abs(w - 0.45) <= TOL, f"信号焊盘宽 {w:.3f} mm（TI 0.45）"))
    rows.append(("pad_len", abs(l - 1.5) <= TOL, f"信号焊盘长 {l:.3f} mm（TI 1.5）"))
    ep = pads["17"]
    ew, eh = sorted(size(ep))
    rows.append(("ep", abs(ew - 2.31) <= TOL and abs(eh - 2.46) <= TOL,
                 f"散热焊盘 {ew:.3f} x {eh:.3f} mm、中心 ({ep['x']}, {ep['y']}) mil（TI 露铜 2.31 x 2.46，下面的铜 3.4 x 5）"))
    fv = fp.get("vias") or []
    rows.append(("fp_vias", True, f"封装自带过孔 {len(fv)} 个 {[(q['x'], q['y'], q['hole'], q['diameter']) for q in fv]}（mil，中心、孔、外径）；"
                 "TI 示例是 12 个 Ø0.2 mm。这一项只报不判，散热过孔够不够由 PCB 阶段 motor-layout 数"))
    p1 = pads["1"]
    rows.append(("pin1", p1["x"] < 0 and p1["y"] < 0 and pads["8"]["x"] > 0 and pads["9"]["y"] > 0,
                 f"第 1 脚在 ({p1['x']}, {p1['y']})、第 8 脚 ({pads['8']['x']}, {pads['8']['y']})、第 9 脚 ({pads['9']['x']}, {pads['9']['y']})：第 1～8 脚一排、9～16 脚另一排，逆时针编号"))
    return rows


def fp_wurth2(fp):
    pads = {str(q["pad"]): q for q in fp["pads"]}
    pitch = abs(pads["2"]["x"] - pads["1"]["x"]) * MM
    holes = [q.get("holeDiameter") for q in fp["pads"]]
    hd = [h * MM if isinstance(h, (int, float)) else (h[1] * MM if isinstance(h, list) else None) for h in holes]
    return [("pitch", abs(pitch - 5.0) <= 0.05, f"孔距 {pitch:.3f} mm（伍尔特 5）"),
            ("hole", all(h is not None and abs(h - 1.3) <= TOL for h in hd), f"孔径 {[round(h, 3) if h else h for h in hd]} mm（伍尔特 Ø1,3）"),
            ("plated", all(q.get("plated") for q in fp["pads"]), "两个孔都镀铜" if all(q.get("plated") for q in fp["pads"]) else "有孔不镀铜")]


def fp_xfcn3(fp):
    pads = sorted(fp["pads"], key=lambda q: int(q["pad"]))
    p = [abs(pads[i + 1]["x"] - pads[i]["x"]) * MM for i in range(2)]
    return [("pitch", all(abs(v - 2.54) <= 0.05 for v in p), f"孔距 {[round(v, 3) for v in p]} mm（兴飞 2.54±0.05）")]


FP = {"drv8833": fp_drv8833, "wurth2": fp_wurth2, "xfcn3": fp_xfcn3}

argv = sys.argv[1:]
allow, allow_fp, fmt, fp_path, lcsc, pos = {}, {}, None, None, None, []
i = 0
while i < len(argv):
    a = argv[i]
    if a in ("--format", "--footprint", "--lcsc"):
        v = argv[i + 1]
        fmt, fp_path, lcsc = (v, fp_path, lcsc) if a == "--format" else (fmt, v, lcsc) if a == "--footprint" else (fmt, fp_path, v)
        i += 2
        continue
    if a in ("--allow", "--allow-fp"):
        i += 1
        while i < len(argv) and not argv[i].startswith("--"):
            if a == "--allow":
                num, pair = argv[i].split(":", 1)
                allow[num] = tuple(pair.split("=", 1))
            else:
                k, why = argv[i].split("=", 1)
                allow_fp[k] = why
            i += 1
        continue
    pos.append(a)
    i += 1
if fmt not in FORMATS:
    print(f"不过：--format 只能是 {sorted(FORMATS)}")
    sys.exit(1)
excerpt, netlist, ref = pos[0], pos[1], pos[2]
parse, want_pins = FORMATS[fmt]
official, notes = parse(open(excerpt, encoding="utf-8").read())
lib = {n: q["name"] for n, q in pincmp.load_netlist(netlist)[ref]["pins"].items()}
r = pincmp.compare_pins(official, lib)
same = sum(x["same"] for x in r["rows"])
unregistered = []
for x in r["rows"]:
    n, note = x["pin"], ""
    if not x["same"]:
        if allow.get(n) == (x["name_a"], x["name_b"]):
            note = "（已登记：只是叫法不同）"
        else:
            unregistered.append(n)
    print(f"{n:>2}  官方={x['name_a'] or '-':8} 库符号={x['name_b'] or '-':8} {'一致' if x['same'] else '不一致 <<<'}{note}")
for t in notes:
    print("说明：" + t)
fp_bad = []
if fp_path:
    if fmt not in FP or not lcsc:
        print("不过：这种器件没有封装核对，或没给 --lcsc")
        sys.exit(1)
    for key, ok, fact in FP[fmt](load_fp(fp_path, lcsc)):
        tag = "一致" if ok else ("不一致（已登记：" + allow_fp[key] + "）" if key in allow_fp else "不一致 <<<")
        print(f"封装 {key}：{fact} —— {tag}")
        if not ok and key not in allow_fp:
            fp_bad.append(key)
    for key in allow_fp:
        if key not in [k for k, _, _ in FP[fmt](load_fp(fp_path, lcsc))]:
            print(f"封装：登记了不存在的项 {key}")
            fp_bad.append(key)
bad_parse = len(official) != want_pins or any("解析有问题" in t for t in notes)
print(f"{ref}（{fmt}）：官方表解析出 {len(official)} 脚 | 库符号 {len(lib)} 脚 | 一致 {same} | 不一致 {len(r['different_pins'])}"
      f"（其中已登记 {len(r['different_pins']) - len(unregistered)}，没登记 {len(unregistered)}）"
      + (f" | 封装没登记的出入 {len(fp_bad)} 项" if fp_path else ""))
if bad_parse:
    print(f"不过：官方表应该解析出 {want_pins} 脚，实际 {len(official)}")
    sys.exit(1)
if unregistered or fp_bad:
    print(f"不过：没登记的不一致：引脚 {unregistered}，封装 {fp_bad}")
    sys.exit(1)
print(f"过：{ref} 库符号对官方引脚表 {same}/{len(r['rows'])} 一致" + ("，封装出入都已登记" if fp_path else ""))

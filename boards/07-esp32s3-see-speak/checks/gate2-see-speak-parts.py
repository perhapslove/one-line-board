#!/usr/bin/env python3
"""关卡二（这块板特有）：新器件的库符号「引脚号 → 引脚名」对厂家官方资料的引脚表逐脚比；能核的再核封装。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/gate2-see-speak-parts.py <官方摘录.txt> <嘉立创 JSON 网表> <位号> --format <格式>
         [--footprint <libfp 存下的 json> --lcsc <立创编号>] [--fpsrc <封装源码 json>]
         [--allow 引脚号:官方名=库里名 ...] [--allow-fp 项目名=理由 ...]

写法照第 6 级 checks/gate2-motor-parts.py：逐脚比对用 tools/pincmp.py 的通用函数（规则同 SamePinout：转大写、去空白后比）；
--allow 登记人看过原文、确认只是叫法不同的脚；--allow-fp 登记人看过原文、确认封装和官方推荐焊盘图有出入但记进了「没核实」的项。
没登记的不一致会让这道关卡不过。解析出的脚数不对就直接判不过。封装尺寸的容差 0.10 mm（照第 5、6 级，我定的）；
库里的尺寸是 mil、两位小数，换成 mm 后先取到 0.001 mm 再比，正好落在 0.10 mm 边上的算一致（第 6 级也是这样判的）。

各份资料的情况：
- bq24074（TI SLUS810N Table 7-1）：每行「名字 '72/'73 栏 '74 栏 '75/'79 栏 I/O」，取 '74 一栏；「–」表示这一型号没有这只脚。
  散热焊盘（Thermal Pad）在表里没有脚号，按元件库的编法记作第 17 脚，名字取引脚图中间印的「Thermal Pad」（约定，不是原文）。
  封装对第 53 页 RGT0016C 推荐焊盘图核：脚距 0.5、两列焊盘中心距 2.8、焊盘 0.24 x 0.6、散热焊盘 1.68 见方、逆时针编号。
- tps63020（TI SLVS916I Pin Functions）：每行「名字 脚号 I/O」；PGND 一行没有脚号；表末「The exposed thermal pad is connected to PGND」，
  按元件库的编法把散热焊盘记作第 15 脚、名字 PGND（约定）。封装对第 33 页 DSJ 推荐焊盘图核：脚距 0.5、两排中心距 2.8、焊盘 0.24 x 0.6、
  中间铜 4.4 x 1.58（Example Via Layout）、逆时针编号。
- dw01a（迪浦 DW01A 手册 Pin Configuration 表）：每行「脚号 名字 说明」。
- fs8205a（富芯森美 FS8205A）：图上没印脚号，摘录里「读作：1 S1、2 D1/D2……」那一行是看图按 SOT-23-6 通用编号读的，脚本解析这一行。
- sph0655（Syntiant SPH0655LM4H-1 Rev E-1）：引脚表是图片，摘录里「读作：1 DATA……」那一行是看图抄的，脚本解析这一行。
  封装对第 8 页 Example Land Pattern 核：信号焊盘 0.725 x 0.522、两列中心距 1.675、两行间距 0.822、第 2 脚上边到接地环圆心 1.513、
  接地环内外径 Ø1.025 / Ø1.625（用 --fpsrc 给的封装源码多边形顶点算）、进音孔在环心且孔径在手册推荐的 0.6～1.0 mm 里。
- msk12c02（首韩 MSK12C02 装配图）：电路图标 ③ ② ① 和 ④，脚名记作 1～4。封装对安装参考图（库封装是图转了 180 度）核。
- jstph（JST PH 目录）：B2B-PH-K-S 2 位，脚名记作 1、2；封装核脚距 2.0、孔 Ø0.7 +0.1/0、镀铜。JST 没规定哪脚是正极（这块板定第 1 脚 = 正极）。
- xfcn2（兴飞 PZ254V-11 排针图纸，第 6 级的摘录）：尺寸表 02 位那一行（A 2.54、B 5.08）；封装核孔距 2.54。
- fhd4020（长江微电 FHD 系列手册）：电感两端不分，脚名记作 1、2；封装对第 2 页推荐焊盘核：两焊盘间隙 1.9、焊盘深 1.10、焊盘宽 3.7。"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.environ.get("OLB_TOOLS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import pincmp  # noqa: E402

MM = 0.0254
TOL = 0.10


def mm(v):
    return round(v * MM, 3)


def near(v, want, tol=TOL):
    return abs(round(v, 3) - want) <= tol + 1e-9


def section(txt, start, end):
    i = txt.index(start)
    return txt[i:txt.index(end, i)]


# ---------------- 官方引脚表的解析 ----------------
def parse_bq24074(txt):
    sec = section(txt, "===== Table 7-1 Pin Functions", "===== Table 7-1 Pin Functions（'74 一栏是 BQ24074） END")
    col = r"((?:\d{1,2}, )?\d{1,2}|–|—)"
    official, notes = {}, []
    for line in sec.split("\n"):
        m = re.match(r"^\s*([A-Z][A-Z0-9]{1,6})\s+" + col + r"\s+" + col + r"\s+" + col + r"\s+(I/O|I|O|–)(?:\s|$)", line)
        if not m or m.group(3) in ("–", "—"):
            continue
        for n in m.group(3).split(","):
            n = n.strip()
            if n in official:
                notes.append(f"解析有问题：第 {n} 脚出现了两次")
            official[n] = m.group(1)
    nums = sorted(official, key=int)
    if nums != [str(i) for i in range(1, 17)]:
        notes.append(f"解析有问题：'74 一栏的脚号应该正好是 1～16 各一次，实际 {nums}")
    if "Thermal" in sec and "thermal pad must be connected to the same potential as the VSS pin" in sec:
        official["17"] = "Thermal Pad"
        notes.append("散热焊盘（Thermal Pad）在官方表里没有脚号，按元件库的编法记作第 17 脚，名字取引脚图中间印的「Thermal Pad」。这一步是约定，不是官方原文；"
                     "表里写 The thermal pad must be connected to the same potential as the VSS pin")
    return official, notes


def parse_tps63020(txt):
    sec = section(txt, "===== 5 Pin Configuration and Functions", "===== 5 Pin Configuration and Functions：DSJ 引脚图和 Pin Functions END")
    sec = sec[sec.index("Pin Functions"):]
    official, notes = {}, []
    for line in sec.split("\n"):
        m = re.match(r"^([A-Z][A-Z0-9/]{1,7})\s+((?:\d{1,2}, )?\d{1,2})\s+(I|O|–)\s", line)
        if not m:
            continue
        for n in m.group(2).split(","):
            n = n.strip()
            if n in official:
                notes.append(f"解析有问题：第 {n} 脚出现了两次")
            official[n] = m.group(1)
    nums = sorted(official, key=int)
    if nums != [str(i) for i in range(1, 15)]:
        notes.append(f"解析有问题：脚号应该正好是 1～14 各一次，实际 {nums}")
    if "The exposed thermal pad is connected to PGND." in sec:
        official["15"] = "PGND"
        notes.append("散热焊盘在官方表里没有脚号（表末写 The exposed thermal pad is connected to PGND），按元件库的编法记作第 15 脚、名字 PGND。这一步是约定")
    return official, notes


def parse_dw01a(txt):
    sec = section(txt, "Pin Configuration", "===== Product Name List、Pin Configuration END")
    official = {}
    for line in sec.split("\n"):
        m = re.match(r"^\s+(\d)\s+([A-Z]{2,3})\s{2,}\S", line)
        if m:
            official[m.group(1)] = m.group(2)
    notes = [] if sorted(official) == [str(i) for i in range(1, 7)] else [f"解析有问题：脚号应该是 1～6，实际 {sorted(official)}"]
    return official, notes


def parse_readas(txt, label):
    m = re.search(r"读作：((?:\d [A-Za-z0-9/]+、?)+)", txt)
    if not m:
        return {}, ["解析有问题：摘录里没有「读作：1 ……」那一行"]
    return dict(re.findall(r"(\d) ([A-Za-z0-9/]+)", m.group(1))), [label]


def parse_fs8205a(txt):
    return parse_readas(txt, "富芯森美的图上没有印脚号，这张表是看图按 SOT-23-6 通用编号读的（摘录里写明了），可信度低于程序从表格里解析的")


def parse_sph0655(txt):
    return parse_readas(txt, "Syntiant 手册的引脚表是图片，这张表是看图抄的（摘录里写明了），可信度低于程序从文字层解析的")


def parse_msk12c02(txt):
    if not all(k in txt for k in ("③ ② ①", "④", "读作：1 触点、2 公共端")):
        return {}, ["解析有问题：摘录里没找到电路图的 ③ ② ① ④ 和「读作」那一行"]
    return {"1": "1", "2": "2", "3": "3", "4": "4"}, ["装配图电路图按 ①～④ 编号，脚名记作 1～4；②、③ 之间画着拨片（拨到另一头 ② 和 ① 相连是推断）"]


def parse_jstph(txt):
    if "Top entry type" not in txt or "脚距 2 ±0.05" not in txt or "B 2B -P H -K -S" not in txt:
        return {}, ["解析有问题：摘录里没找到孔位图（脚距 2 ±0.05）和 B2B-PH-K-S 那一行"]
    return {"1": "1", "2": "2"}, ["JST 目录按位数编号，2 位的脚名记作 1、2；JST 不规定哪一脚是正极，这块板定第 1 脚 = 电池正极（丝印和 README 写明）"]


def parse_xfcn2(txt):
    if not re.search(r"\s02\s+2\.54\s+5\.08", txt):
        return {}, ["解析有问题：图纸尺寸表里没找到 02 位那一行（A 2.54、B 5.08）"]
    return {"1": "1", "2": "2"}, ["图纸按位数编号，2 位的脚名记作 1、2（尺寸表 02 位：A 2.54、B 5.08）"]


def parse_fhd4020(txt):
    if "FHD4020S-1R5MT" not in txt or "a Typ. 1.9" not in txt:
        return {}, ["解析有问题：摘录里没找到 FHD4020S-1R5MT 和推荐焊盘 a Typ. 1.9"]
    return {"1": "1", "2": "2"}, ["电感两端不分方向，手册没给脚号，记作 1、2"]


FORMATS = {"bq24074": (parse_bq24074, 17), "tps63020": (parse_tps63020, 15), "dw01a": (parse_dw01a, 6), "fs8205a": (parse_fs8205a, 6),
           "sph0655": (parse_sph0655, 5), "msk12c02": (parse_msk12c02, 4), "jstph": (parse_jstph, 2), "xfcn2": (parse_xfcn2, 2),
           "fhd4020": (parse_fhd4020, 2)}


# ---------------- 封装核对 ----------------
def load_fp(path, lcsc):
    data = json.load(open(path, encoding="utf-8"))
    for v in data if isinstance(data, list) else [data]:
        if v.get("lcsc") == lcsc:
            return v
    raise SystemExit(f"不过：{path} 里没有 {lcsc} 的封装")


def size(q):
    w, h = q["w"] * MM, q["h"] * MM
    return (h, w) if int(q.get("rot") or 0) % 180 == 90 else (w, h)


def ccw(pads, nums):
    """按脚号顺序连起来的多边形，有向面积为正 = 俯视逆时针（y 轴朝上）。"""
    pts = [(pads[n]["x"], pads[n]["y"]) for n in nums]
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) > 0


def fp_qfn(fp, n_sig, ep_num, pitch, span, pad_w, pad_len, ep_wh, span_axis):
    pads = {}
    for q in fp["pads"]:
        pads.setdefault(str(q["pad"]), q)
    rows = []
    sig = [pads[str(i)] for i in range(1, n_sig + 1)]
    per_side = n_sig // (4 if n_sig == 16 else 2)
    first = sig[:per_side]
    axis = "y" if abs(first[1]["y"] - first[0]["y"]) > abs(first[1]["x"] - first[0]["x"]) else "x"
    ps = [abs(first[i + 1][axis] - first[i][axis]) * MM for i in range(per_side - 1)]
    rows.append(("pitch", all(near(p, pitch) for p in ps), f"第 1～{per_side} 脚间距 {min(ps):.3f}～{max(ps):.3f} mm（官方 {pitch}）"))
    a, b = span_axis
    sp = abs(pads[a]["x" if axis == "y" else "y"] - pads[b]["x" if axis == "y" else "y"]) * MM
    rows.append(("span", near(sp, span), f"第 {a}、{b} 脚两列焊盘中心距 {sp:.3f} mm（官方 {span}）"))
    dims = [sorted(size(q)) for q in sig]
    w, l = max(d[0] for d in dims), max(d[1] for d in dims)
    rows.append(("pad_w", near(w, pad_w), f"信号焊盘宽 {w:.3f} mm（官方 {pad_w}）"))
    rows.append(("pad_len", near(l, pad_len), f"信号焊盘长 {l:.3f} mm（官方 {pad_len}）"))
    inner = min(abs(q["x" if axis == "y" else "y"]) * MM - sorted(size(q))[1] / 2 for q in first)
    rows.append(("pad_inner", True, f"信号焊盘内端离中心 {inner:.3f} mm（官方 {span / 2 - pad_len / 2:.3f}；只报不判，用来看焊盘多出来的长度是往里还是往外）"))
    ep = pads[ep_num]
    ew, eh = sorted(size(ep), reverse=True)
    want = sorted(ep_wh, reverse=True)
    rows.append(("ep", near(ew, want[0]) and near(eh, want[1]), f"散热焊盘 {ew:.3f} x {eh:.3f} mm、中心 ({ep['x']}, {ep['y']}) mil（官方 {want[0]} x {want[1]}）"))
    rows.append(("pin_order", ccw(pads, [str(i) for i in range(1, n_sig + 1)]),
                 f"第 1 脚 ({pads['1']['x']}, {pads['1']['y']})、第 {n_sig} 脚 ({pads[str(n_sig)]['x']}, {pads[str(n_sig)]['y']})：按脚号连起来俯视是逆时针（官方引脚图俯视逆时针编号）"))
    fv = fp.get("vias") or []
    rows.append(("fp_vias", True, f"封装自带过孔 {len(fv)} 个（只报不判；散热过孔由 board.json 的 pcb.vias 补，PCB 阶段 see-speak-layout 数）"))
    return rows


def fp_bq24074(fp, src):
    return fp_qfn(fp, 16, "17", 0.5, 2.8, 0.24, 0.6, (1.68, 1.68), ("1", "12"))


def fp_tps63020(fp, src):
    return fp_qfn(fp, 14, "15", 0.5, 2.8, 0.24, 0.6, (4.4, 1.58), ("1", "14"))


def ring_radii(src):
    """从封装源码里第 3 脚（接地环）的多边形顶点算离挖孔中心的最小、最大距离，和每两段之间的缝。"""
    hole, pieces = None, []
    for line in src["lines"]:
        body = json.loads(line.split("||", 1)[1].rstrip("|"))
        if body.get("layerId") == 12 and isinstance(body.get("path"), list) and body["path"][:1] == ["CIRCLE"]:
            hole = body["path"][1:4]
        if body.get("num") == "3" and body.get("defaultPad", {}).get("padType") == "POLYGON":
            path, pts, i = body["defaultPad"]["path"], [], 0
            while i < len(path):
                if isinstance(path[i], (int, float)):
                    pts.append((path[i], path[i + 1]))
                    i += 2
                else:
                    i += 1
            pieces.append(pts)
    return hole, pieces


def fp_sph0655(fp, src):
    pads = {}
    ring = []
    for q in fp["pads"]:
        if str(q["pad"]) == "3":
            ring.append(q)
        else:
            pads[str(q["pad"])] = q
    rows = []
    dims = [sorted(size(pads[n])) for n in "1245"]
    rows.append(("sig_pad", all(near(d[1], 0.725) and near(d[0], 0.522) for d in dims), f"信号焊盘 {dims[0][1]:.3f} x {dims[0][0]:.3f} mm（Syntiant 0.725 x 0.522）"))
    col = abs(pads["5"]["x"] - pads["1"]["x"]) * MM
    rows.append(("col_pitch", near(col, 1.675), f"左右两列中心距 {col:.3f} mm（1.675）"))
    row = abs(pads["1"]["y"] - pads["2"]["y"]) * MM
    rows.append(("row_pitch", near(row, 0.822), f"上下两行间距 {row:.3f} mm（0.822）"))
    cut = [c for c in fp.get("cutouts") or [] if c.get("shape") == "CIRCLE"]
    if len(cut) != 1:
        rows.append(("hole", False, f"封装自带的圆形挖孔应该正好 1 个，读到 {len(cut)} 个"))
        return rows
    c = cut[0]
    d = c["diameter"] * MM
    rows.append(("hole", 0.6 - 1e-9 <= round(d, 3) <= 1.0 + 1e-9, f"进音孔（封装自带的不镀铜挖孔）Ø{d:.3f} mm（Syntiant 推荐 0.6 ≤ D ≤ 1.0 mm）"))
    top2 = (pads["2"]["y"] + pads["2"]["h"] / 2 - c["y"]) * MM
    rows.append(("pin2_to_ring", near(top2, 1.513), f"第 2 脚上边到挖孔中心 {top2:.3f} mm（Syntiant 第 2 脚上边到接地环圆心 1.513）"))
    rc = [math.hypot(q["x"] - c["x"], q["y"] - c["y"]) * MM for q in ring]
    rows.append(("ring_center", len(ring) == 4 and max(rc) - min(rc) < 0.01, f"接地环 {len(ring)} 段，各段锚点离挖孔中心 {[round(v, 3) for v in rc]} mm（应该一样远：环心就是孔心）"))
    if not src:
        rows.append(("ring_d", False, "没给 --fpsrc，算不了接地环内外径"))
        return rows
    hole, pieces = ring_radii(src)
    if not hole or len(pieces) != 4:
        rows.append(("ring_d", False, f"封装源码里没读到挖孔或 4 段环（孔 {hole}，环 {len(pieces)} 段）"))
        return rows
    hx, hy = hole[0], hole[1]
    rr = [math.hypot(x - hx, y - hy) for p in pieces for x, y in p]
    din, dout = 2 * min(rr) * MM, 2 * max(rr) * MM
    rows.append(("ring_d", near(din, 1.025) and near(dout, 1.625), f"接地环内径 Ø{din:.3f}、外径 Ø{dout:.3f} mm（Syntiant Ø1.025 / Ø1.625；从封装源码 4 段多边形的顶点算）"))
    rows.append(("hole_at_ring", math.hypot(hx - c["x"], hy - c["y"]) * MM < 0.01, f"源码里的挖孔中心 ({hx}, {hy}) 和 libfp 读到的 ({c['x']}, {c['y']}) 一致"))
    # 段与段之间的缝：每段的角度范围，看相邻两段之间空了多少度、在环中线上合多少 mm
    spans = []
    for p in pieces:
        angs = sorted(math.atan2(y - hy, x - hx) for x, y in p)
        gaps = [(angs[(i + 1) % len(angs)] - angs[i]) % (2 * math.pi) for i in range(len(angs))]
        k = max(range(len(gaps)), key=lambda i: gaps[i])
        spans.append((2 * math.pi - gaps[k]))
    covered = sum(spans)
    gap_mm = (2 * math.pi - covered) / 4 * ((din + dout) / 4)
    rows.append(("ring_solid", covered >= 2 * math.pi - 1e-3,
                 f"4 段一共盖住 {math.degrees(covered):.1f}°，每条缝在环中线上约 {gap_mm:.3f} mm（Syntiant 焊盘图上的环是实心一整圈，分 4 段的是钢网）"))
    p1, p2 = pads["1"], pads["2"]
    rows.append(("pin1", p1["x"] < 0 and p1["y"] > p2["y"] and pads["5"]["x"] > 0 and pads["5"]["y"] > pads["4"]["y"] and c["y"] < p2["y"],
                 "第 1、2 脚在左列（1 在上）、第 5、4 脚在右列（5 在上）、接地环在下面（Syntiant 第 8 页焊盘图，俯视）"))
    return rows


def fp_msk12c02(fp, src):
    sig = {str(q["pad"]): q for q in fp["pads"] if str(q["pad"]) in "123"}
    mnt = [q for q in fp["pads"] if str(q["pad"]) == "4"]
    cut = [c for c in fp.get("cutouts") or [] if c.get("shape") == "CIRCLE"]
    rows = []
    # 库封装 = 装配图转 180 度：图上 ③ ② ① 从左到右在 -2.25 / -0.75 / +2.25，转过来第 1、2、3 脚应在 -2.25 / +0.75 / +2.25
    xs = [mm(sig[n]["x"]) for n in "123"]
    rows.append(("sig_pos", near(xs[0], -2.25) and near(xs[1], 0.75) and near(xs[2], 2.25), f"第 1、2、3 脚横向位置 {xs} mm（装配图转 180 度后 -2.25 / +0.75 / +2.25）"))
    d = [sorted(size(sig[n])) for n in "123"]
    rows.append(("sig_w", all(near(v[0], 0.6) for v in d), f"信号焊盘宽 {d[0][0]:.3f} mm（0.6）"))
    rows.append(("sig_len", all(near(v[1], 1.3) for v in d), f"信号焊盘长 {d[0][1]:.3f} mm（1.3）"))
    if len(cut) != 2:
        rows.append(("holes", False, f"定位孔应该是 2 个圆形挖孔，读到 {len(cut)} 个"))
        return rows
    hd = [c["diameter"] * MM for c in cut]
    rows.append(("hole_d", all(near(v, 0.85) for v in hd), f"定位孔 Ø{[round(v, 3) for v in hd]} mm（装配图 2-Ø0.85）"))
    hp = abs(cut[0]["x"] - cut[1]["x"]) * MM
    rows.append(("hole_pitch", near(hp, 3.0), f"定位孔距 {hp:.3f} mm（3）"))
    hy = cut[0]["y"]
    outer = (max(abs(sig[n]["y"] - hy) + sorted(size(sig[n]))[1] / MM / 2 for n in "123")) * MM
    rows.append(("sig_to_hole", near(outer, 2.6), f"信号焊盘外端到定位孔中心线 {outer:.3f} mm（2.6）"))
    md = [sorted(size(q)) for q in mnt]
    rows.append(("mnt_pad", len(mnt) == 4 and all(near(v[0], 0.7) and near(v[1], 1.05) for v in md), f"四只固定脚焊盘 {md[0][1]:.3f} x {md[0][0]:.3f} mm（1.05 x 0.7）"))
    xo = (max(q["x"] + q["w"] / 2 for q in mnt) - min(q["x"] - q["w"] / 2 for q in mnt)) * MM
    xi = (min(q["x"] - q["w"] / 2 for q in mnt if q["x"] > 0) - max(q["x"] + q["w"] / 2 for q in mnt if q["x"] < 0)) * MM
    rows.append(("mnt_outer", near(xo, 8.4), f"固定脚左右外沿间距 {xo:.3f} mm（8.4）"))
    rows.append(("mnt_inner", near(xi, 6.3), f"固定脚左右内沿间距 {xi:.3f} mm（6.3）"))
    ys = sorted({q["y"] for q in mnt})
    rows.append(("mnt_pitch", len(ys) == 2 and near((ys[1] - ys[0]) * MM, 2.2), f"上下两只固定脚中心距 {(ys[-1] - ys[0]) * MM:.3f} mm（2.2）"))
    body = fp.get("bodyBBox") or {}
    rows.append(("lever_side", body.get("minY", 0) < hy and min(q["y"] for q in sig.values()) > hy,
                 f"信号脚在定位孔的 +y 一侧、外形范围往 -y 伸到 {body.get('minY')} mil：拨柄在 -y 一侧（装配图俯视：拨柄和信号脚分在两边）"))
    return rows


def fp_two_th(pitch_mm, hole_lo, hole_hi, label):
    def f(fp, src):
        pads = sorted(fp["pads"], key=lambda q: int(q["pad"]))
        p = math.hypot(pads[1]["x"] - pads[0]["x"], pads[1]["y"] - pads[0]["y"]) * MM
        hd = [q.get("holeDiameter") for q in pads]
        hd = [h * MM if isinstance(h, (int, float)) else None for h in hd]
        rows = [("pitch", near(p, pitch_mm, 0.05), f"孔距 {p:.3f} mm（{label} {pitch_mm}±0.05）")]
        if hole_lo is not None:
            rows.append(("hole", all(h is not None and hole_lo - 1e-9 <= round(h, 3) <= hole_hi + 1e-9 for h in hd), f"孔径 {[round(h, 3) if h else h for h in hd]} mm（{label} {hole_lo}～{hole_hi}）"))
        rows.append(("plated", all(q.get("plated") for q in pads), "两个孔都镀铜" if all(q.get("plated") for q in pads) else "有孔不镀铜"))
        return rows
    return f


def fp_fhd4020(fp, src):
    pads = sorted(fp["pads"], key=lambda q: int(q["pad"]))
    d = [size(q) for q in pads]   # (x 向, y 向)
    gap = (abs(pads[1]["x"] - pads[0]["x"]) * MM) - d[0][0] / 2 - d[1][0] / 2
    return [("gap", near(gap, 1.9), f"两焊盘间隙 {gap:.3f} mm（长江微电推荐 a = 1.9）"),
            ("depth", near(d[0][0], 1.10), f"焊盘深 {d[0][0]:.3f} mm（推荐 b = 1.10）"),
            ("width", near(d[0][1], 3.7), f"焊盘宽 {d[0][1]:.3f} mm（推荐 c = 3.7）"),
            ("outer", True, f"两焊盘外沿间距 {gap + d[0][0] + d[1][0]:.3f} mm（推荐 1.9 + 2 x 1.10 = 4.10；只报不判）")]


FP = {"bq24074": fp_bq24074, "tps63020": fp_tps63020, "sph0655": fp_sph0655, "msk12c02": fp_msk12c02,
      "jstph": fp_two_th(2.0, 0.7, 0.8, "JST"), "xfcn2": fp_two_th(2.54, None, None, "兴飞"), "fhd4020": fp_fhd4020}

argv = sys.argv[1:]
allow, allow_fp, opt, pos = {}, {}, {}, []
i = 0
while i < len(argv):
    a = argv[i]
    if a in ("--format", "--footprint", "--lcsc", "--fpsrc"):
        opt[a] = argv[i + 1]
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
fmt = opt.get("--format")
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
    print(f"{n:>2}  官方={x['name_a'] or '-':12} 库符号={x['name_b'] or '-':10} {'一致' if x['same'] else '不一致 <<<'}{note}")
for t in notes:
    print("说明：" + t)
for n, pair in allow.items():
    if not any(x["pin"] == n and not x["same"] and (x["name_a"], x["name_b"]) == pair for x in r["rows"]):
        print(f"登记了用不上的叫法 {n}:{pair[0]}={pair[1]}（这只脚其实一致，或者名字对不上）")
        unregistered.append(n)
fp_bad = []
if opt.get("--footprint"):
    if fmt not in FP or not opt.get("--lcsc"):
        print("不过：这种器件没有封装核对，或没给 --lcsc")
        sys.exit(1)
    src = json.load(open(opt["--fpsrc"], encoding="utf-8")) if opt.get("--fpsrc") else None
    if src and src.get("lcsc") != opt["--lcsc"]:
        print(f"不过：--fpsrc 的立创编号 {src.get('lcsc')} 和 --lcsc {opt['--lcsc']} 对不上")
        sys.exit(1)
    rows = FP[fmt](load_fp(opt["--footprint"], opt["--lcsc"]), src)
    for key, ok, fact in rows:
        tag = "一致" if ok else ("不一致（已登记：" + allow_fp[key] + "）" if key in allow_fp else "不一致 <<<")
        print(f"封装 {key}：{fact} —— {tag}")
        if not ok and key not in allow_fp:
            fp_bad.append(key)
    for key in allow_fp:
        if key not in [k for k, _, _ in rows]:
            print(f"封装：登记了不存在的项 {key}")
            fp_bad.append(key)
        elif [ok for k, ok, _ in rows if k == key][0]:
            print(f"封装：登记了出入的项 {key} 其实一致，登记要去掉")
            fp_bad.append(key)
bad_parse = len(official) != want_pins or any("解析有问题" in t for t in notes)
print(f"{ref}（{fmt}）：官方表解析出 {len(official)} 脚 | 库符号 {len(lib)} 脚 | 一致 {same} | 不一致 {len(r['different_pins'])}"
      f"（其中已登记 {len(r['different_pins']) - len([u for u in unregistered if u in r['different_pins']])}，没登记 {len(unregistered)}）"
      + (f" | 封装没登记的出入 {len(fp_bad)} 项、已登记 {len(allow_fp)} 项" if opt.get("--footprint") else ""))
if bad_parse:
    print(f"不过：官方表应该解析出 {want_pins} 脚，实际 {len(official)}")
    sys.exit(1)
if unregistered or fp_bad:
    print(f"不过：没登记的不一致：引脚 {unregistered}，封装 {fp_bad}")
    sys.exit(1)
print(f"过：{ref} 库符号对官方引脚表 {same}/{len(r['rows'])} 一致" + ("，封装出入都已登记" if opt.get("--footprint") else ""))

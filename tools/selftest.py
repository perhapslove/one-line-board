#!/usr/bin/env python3
"""不开编辑器就能跑的自测：检查每块板的三张表和板级配置是不是自洽，顺带自测逐脚比对的核心函数。

用法：
  python3 tools/selftest.py                 # 查 boards/ 下的每一块板
  python3 tools/selftest.py boards/02-esp32s3-minimal

有「错」退出码非零；「提醒」不影响退出码。它只查格式和互相引用对不对，不查电路对不对。"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pincmp  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED_TABLES = ("board.json", "parts.json", "nets.json", "pcb-layout.json")


def check_core():
    """逐脚比对核心的小自测。"""
    errs = []

    def expect(cond, msg):
        if not cond:
            errs.append(msg)

    expect(pincmp.norm(" vin ") == "VIN", "norm：应转大写并去空白")
    expect(pincmp.norm("~{RESET}") == "~{RESET}", "norm：别的字符都要保留")
    r = pincmp.compare_pins({"1": "VIN", "2": "GND"}, {"1": "vin", "2": "G N D"})
    expect(r["same_pinout"] and r["different_pins"] == [], "compare_pins：只差大小写和空白应判相同")
    r = pincmp.compare_pins({"1": "VIN", "2": "GND", "4": "NC"}, {"1": "IN", "2": "GND", "4": "BP"})
    expect(not r["same_pinout"] and r["different_pins"] == ["1", "4"], "compare_pins：VIN 对 IN、NC 对 BP 应判不同")
    r = pincmp.compare_pins({"1": "A"}, {"1": "A", "2": "B"})
    expect(r["different_pins"] == ["2"], "compare_pins：一边多出来的脚应算不一致")
    parts = {"R1": {"pins": {"1": {"name": "1", "net": "GND"}, "2": {"name": "2", "net": ""}}}}
    rows, mism = pincmp.gate1(parts, {"R1.1": ["gnd", ""], "R1.2": ["NC", ""]})
    expect(len(rows) == 2 and not mism, "gate1：网络名按大写比，NC 对空网络")
    rows, mism = pincmp.gate1(parts, {"R1.1": ["VCC", ""]})
    expect(len(mism) == 2, "gate1：接错的脚和表里漏掉的脚都要算差异")
    return errs


def check_board(bdir):
    errs, warns = [], []
    E, W = errs.append, warns.append
    data = {}
    for f in REQUIRED_TABLES:
        p = os.path.join(bdir, f)
        if not os.path.isfile(p):
            E(f"缺文件 {f}")
            continue
        try:
            data[f] = json.load(open(p, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            E(f"{f} 不是合法的 JSON：{e}")
    if errs:
        return errs, warns, {}
    cfg, parts, nets, layout = data["board.json"], data["parts.json"].get("parts"), data["nets.json"].get("nets"), data["pcb-layout.json"].get("place")

    # ---- board.json
    prj = cfg.get("project") or {}
    if not re.fullmatch(r"[a-zA-Z0-9-]+", prj.get("name", "")):
        E("board.json：project.name 只能用字母、数字、中划线")
    if not prj.get("friendlyName"):
        E("board.json：缺 project.friendlyName（界面上显示的工程名）")
    if not cfg.get("prompt"):
        W("board.json：没写 prompt（这块板的那一句话）")
    ol = (cfg.get("pcb") or {}).get("outline_mil")
    if not (isinstance(ol, list) and len(ol) == 4 and all(isinstance(v, (int, float)) for v in ol) and ol[2] > ol[0] and ol[3] > ol[1]):
        E("board.json：pcb.outline_mil 要写成 [x0, y0, x1, y1]，且 x1 > x0、y1 > y0（单位 mil）")
        ol = None
    keepouts = (cfg.get("pcb") or {}).get("keepouts") or []
    if not isinstance(keepouts, list):
        E("board.json：pcb.keepouts 要写成列表")
        keepouts = []
    for k in keepouts:
        name = k.get("name", "?") if isinstance(k, dict) else "?"
        if not isinstance(k, dict) or not k.get("name"):
            E("board.json：pcb.keepouts 的每一项要是对象，并且有 name")
            continue
        if k.get("layer") not in ("top", "bottom"):
            E(f"board.json：禁止区域 {name} 的 layer 只能是 top 或 bottom")
        rules = k.get("rules")
        if not (isinstance(rules, list) and rules and all(r in ("no-component", "no-wire", "no-fill", "no-pour") for r in rules)):
            E(f"board.json：禁止区域 {name} 的 rules 要从 no-component / no-wire / no-fill / no-pour 里选，至少一个")
        rect = k.get("rect_mil")
        if rect is not None and not (isinstance(rect, list) and len(rect) == 4 and all(isinstance(v, (int, float)) for v in rect) and rect[2] > rect[0] and rect[3] > rect[1]):
            E(f"board.json：禁止区域 {name} 的 rect_mil 要写成 [x0, y0, x1, y1]")
        if rect is None and not k.get("ref") and not k.get("pad"):
            E(f"board.json：禁止区域 {name} 要写 ref（围着哪颗器件）、pad（以哪只焊盘为中心，配 half_mil）或 rect_mil（直接给矩形）三者之一")
        hm = k.get("half_mil")
        hm_ok = (isinstance(hm, (int, float)) and hm > 0) or (isinstance(hm, list) and len(hm) == 2 and all(isinstance(v, (int, float)) and v > 0 for v in hm))
        if k.get("pad") is not None and not (re.fullmatch(r"[A-Za-z]+[0-9]+\.[A-Za-z0-9]+", str(k["pad"])) and hm_ok):
            E(f"board.json：禁止区域 {name} 的 pad 要写成 位号.焊盘号（如 U3.3），并配 half_mil：一个大于 0 的数（正方形），或 [x 半宽, y 半宽]（长方形）")
    holes = (cfg.get("pcb") or {}).get("holes") or []
    if not isinstance(holes, list):
        E("board.json：pcb.holes 要写成列表")
        holes = []
    for h in holes:
        hn = h.get("name", "?") if isinstance(h, dict) else "?"
        if not isinstance(h, dict) or not h.get("name"):
            E("board.json：pcb.holes 的每一项要是对象，并且有 name")
            continue
        if not re.fullmatch(r"[A-Za-z]+[0-9]+\.[A-Za-z0-9]+", str(h.get("pad", ""))):
            E(f"board.json：孔 {hn} 的 pad 要写成 位号.焊盘号（如 U3.3）：孔心放在这只焊盘的中心")
        if not (isinstance(h.get("diameter_mil"), (int, float)) and h["diameter_mil"] > 0):
            E(f"board.json：孔 {hn} 要写 diameter_mil（孔径，单位 mil，大于 0）")
        if not isinstance(h.get("plated", False), bool):
            E(f"board.json：孔 {hn} 的 plated 只能是 true 或 false")
    texts = (cfg.get("pcb") or {}).get("texts") or []
    if not isinstance(texts, list):
        E("board.json：pcb.texts 要写成列表")
        texts = []
    for t in texts:
        tn = t.get("name") if isinstance(t, dict) else None
        if not tn:
            E("board.json：pcb.texts 的每一项要是对象，并且有 name")
            continue
        if not (isinstance(t.get("text"), str) and t["text"].strip()):
            E(f"board.json：丝印文字 {tn} 要写 text（印什么字）")
        if t.get("layer", "top") not in ("top", "bottom"):
            E(f"board.json：丝印文字 {tn} 的 layer 只能是 top 或 bottom")
        at = t.get("at_mil")
        if at is not None and not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) for v in at)):
            E(f"board.json：丝印文字 {tn} 的 at_mil 要写成 [x, y]（单位 mil）")
        if at is None and not re.fullmatch(r"[A-Za-z]+[0-9]+\.[A-Za-z0-9]+", str(t.get("pad", ""))):
            E(f"board.json：丝印文字 {tn} 要写 at_mil（板子坐标），或 pad（写成 位号.焊盘号）配 offset_mil")
        off = t.get("offset_mil")
        if off is not None and not (isinstance(off, list) and len(off) == 2 and all(isinstance(v, (int, float)) for v in off)):
            E(f"board.json：丝印文字 {tn} 的 offset_mil 要写成 [dx, dy]（单位 mil）")
        for k in ("size_mil", "line_mil"):
            if t.get(k) is not None and not (isinstance(t[k], (int, float)) and t[k] > 0):
                E(f"board.json：丝印文字 {tn} 的 {k} 要是大于 0 的数")
    vias = (cfg.get("pcb") or {}).get("vias") or []
    if not isinstance(vias, list):
        E("board.json：pcb.vias 要写成列表")
        vias = []
    for v in vias:
        vn = v.get("name") if isinstance(v, dict) else None
        if not vn:
            E("board.json：pcb.vias 的每一项要是对象，并且有 name")
            continue
        if not re.fullmatch(r"[A-Za-z]+[0-9]+\.[A-Za-z0-9]+", str(v.get("pad", ""))):
            E(f"board.json：过孔组 {vn} 的 pad 要写成 位号.焊盘号（如 U3.17）：过孔按这只焊盘的中心排")
        if not (isinstance(v.get("net"), str) and v["net"]):
            E(f"board.json：过孔组 {vn} 要写 net（过孔接哪个网络，一般是 GND）")
        h, d = v.get("hole_mil"), v.get("diameter_mil")
        if not (isinstance(h, (int, float)) and isinstance(d, (int, float)) and 0 < h < d):
            E(f"board.json：过孔组 {vn} 要写 hole_mil（孔径）和 diameter_mil（外径），而且外径大于孔径")
        if v.get("at_mil") is not None:
            if not (isinstance(v["at_mil"], list) and v["at_mil"] and all(isinstance(a, list) and len(a) == 2 and all(isinstance(t, (int, float)) for t in a) for a in v["at_mil"])):
                E(f"board.json：过孔组 {vn} 的 at_mil 要写成 [[dx, dy], …]（相对焊盘中心的偏移，单位 mil）")
        else:
            for k in ("dx_mil", "dy_mil"):
                if not (isinstance(v.get(k), list) and v[k] and all(isinstance(t, (int, float)) for t in v[k])):
                    E(f"board.json：过孔组 {vn} 要写 at_mil（逐个给偏移），或 dx_mil 和 dy_mil（网格），单位 mil")
    rt = cfg.get("routing") or {}
    for k, t in (("gndNet", str), ("gndByPour", bool), ("powerNets", list)):
        if not isinstance(rt.get(k), t):
            E(f"board.json：routing.{k} 没写或类型不对")
    if rt.get("engine", "completion") not in ("completion", "ultra-fast"):
        E("board.json：routing.engine 只能是 completion（常规引擎，默认）或 ultra-fast（极速引擎）")
    if "engineConfig" in rt and not isinstance(rt["engineConfig"], dict):
        E("board.json：routing.engineConfig 要写成对象（只在 routing.engine 是 ultra-fast 时用）")
    for c in cfg.get("checks") or []:
        name = c.get("name", "?")
        if c.get("stage") not in ("schematic", "pcb"):
            E(f"board.json：检查 {name} 的 stage 只能是 schematic 或 pcb")
        if c.get("type") not in ("python", "eda"):
            E(f"board.json：检查 {name} 的 type 只能是 python 或 eda")
        if not c.get("script") or not os.path.isfile(os.path.join(bdir, c.get("script", ""))):
            E(f"board.json：检查 {name} 的脚本不存在：{c.get('script')}")
        if c.get("type") == "python" and not isinstance(c.get("args", []), list):
            E(f"board.json：检查 {name} 是 python 类型，args 要写成列表")
        if c.get("type") == "eda" and not isinstance(c.get("args", {}), dict):
            E(f"board.json：检查 {name} 是 eda 类型，args 要写成对象")

    # ---- parts.json
    if not isinstance(parts, list) or not parts:
        E("parts.json：要有一个非空的 parts 列表")
        return errs, warns, {}
    refs = [p.get("ref") for p in parts]
    for r, n in collections.Counter(refs).items():
        if n > 1:
            E(f"parts.json：位号 {r} 出现了 {n} 次")
    for p in parts:
        r = p.get("ref")
        if not r or not re.fullmatch(r"[A-Za-z]+[0-9]+", str(r)):
            E(f"parts.json：位号写法不对：{r!r}（要像 R1、U2、LED1）")
        if not p.get("name"):
            E(f"parts.json：{r} 没写元件库里的器件名")
        if not all(isinstance(p.get(k), (int, float)) for k in ("x", "y")):
            E(f"parts.json：{r} 的坐标 x、y 要是数字")
        if p.get("rot") not in (0, 90, 180, 270):
            E(f"parts.json：{r} 的角度只能是 0 / 90 / 180 / 270")
        lcsc = p.get("lcsc")
        if lcsc is None:
            W(f"parts.json：{r} 没写立创编号 lcsc（写了才能在关卡一里核对放上去的是不是这颗料）")
        elif not re.fullmatch(r"C\d+", str(lcsc)):
            E(f"parts.json：{r} 的立创编号写法不对：{lcsc!r}")
        elif str(lcsc).startswith("C99") and len(str(lcsc)) >= 10:
            E(f"parts.json：{r} 的 {lcsc} 是 C99 开头的社区伪编号，不是真料号")
        if isinstance(p.get("x"), (int, float)) and isinstance(p.get("y"), (int, float)) and p["x"] > 470 and p["y"] < 200:
            W(f"parts.json：{r} 在图纸右下角（x>470 且 y<200），可能压到 A4 图纸的标题栏")
    xy = collections.Counter((p.get("x"), p.get("y")) for p in parts)
    for k, n in xy.items():
        if n > 1:
            E(f"parts.json：有 {n} 颗器件放在同一个坐标 {k}")
    refset = set(refs)
    for k in keepouts:
        if isinstance(k, dict) and k.get("ref") and k["ref"] not in refset:
            E(f"board.json：禁止区域 {k.get('name')} 围着的器件 {k['ref']} 不在 parts.json 里")
        if isinstance(k, dict) and k.get("pad") and str(k["pad"]).split(".")[0] not in refset:
            E(f"board.json：禁止区域 {k.get('name')} 用到的器件 {str(k['pad']).split('.')[0]} 不在 parts.json 里")
    for v in vias:
        if isinstance(v, dict) and v.get("pad") and str(v["pad"]).split(".")[0] not in refset:
            E(f"board.json：过孔组 {v.get('name')} 用到的器件 {str(v['pad']).split('.')[0]} 不在 parts.json 里")
    for t in texts:
        if isinstance(t, dict) and t.get("pad") and str(t["pad"]).split(".")[0] not in refset:
            E(f"board.json：丝印文字 {t.get('name')} 用到的器件 {str(t['pad']).split('.')[0]} 不在 parts.json 里")
    for h in holes:
        if isinstance(h, dict) and h.get("pad") and str(h["pad"]).split(".")[0] not in refset:
            E(f"board.json：孔 {h.get('name')} 用到的器件 {str(h['pad']).split('.')[0]} 不在 parts.json 里")

    # ---- nets.json
    if not isinstance(nets, dict) or not nets:
        E("nets.json：要有一个非空的 nets 对象")
        return errs, warns, {}
    by_net = collections.defaultdict(list)
    pins_of = collections.Counter()
    for key, val in nets.items():
        if "." not in key:
            E(f"nets.json：{key!r} 要写成 位号.引脚号")
            continue
        ref, pin = key.split(".", 1)
        if ref not in refset:
            E(f"nets.json：{key} 用到的位号 {ref} 不在 parts.json 里")
        if not pin or pin != pin.strip():
            E(f"nets.json：{key} 的引脚号是空的或带空白")
        if not (isinstance(val, list) and len(val) == 2 and all(isinstance(v, str) for v in val)):
            E(f"nets.json：{key} 的值要写成 [网络名, 期望的引脚名]")
            continue
        net = val[0]
        if not net or net != net.strip():
            E(f"nets.json：{key} 的网络名是空的或带空白（有意不接请写 NC）")
        elif net != net.upper():
            E(f"nets.json：{key} 的网络名 {net} 请全用大写（编辑器会把网络名转成大写）")
        pins_of[ref] += 1
        if net != "NC":
            by_net[net].append(key)
    for r in refset:
        if not pins_of[r]:
            E(f"nets.json：器件 {r} 一只脚都没出现（每只脚都要写，有意不接写 NC）")
    for net, keys in by_net.items():
        if len(keys) < 2:
            E(f"nets.json：网络 {net} 只接了一只脚（{keys[0]}），多半是名字敲错了；真的只有一只脚就写 NC")
    for k in ("gndNet",):
        if isinstance(rt.get(k), str) and rt[k] not in by_net:
            E(f"board.json：routing.{k} = {rt[k]}，但连接表里没有这个网络")
    for n in rt.get("powerNets") or []:
        if n not in by_net:
            E(f"board.json：routing.powerNets 里的 {n} 不在连接表里")

    # ---- pcb-layout.json
    if not isinstance(layout, dict) or not layout:
        E("pcb-layout.json：要有一个非空的 place 对象")
        return errs, warns, {}
    for r in sorted(refset - set(layout)):
        E(f"pcb-layout.json：器件 {r} 没有摆放位置")
    for r in sorted(set(layout) - refset):
        E(f"pcb-layout.json：{r} 不在 parts.json 里")
    for r, v in layout.items():
        if not (isinstance(v, list) and len(v) == 3 and all(isinstance(t, (int, float)) for t in v)):
            E(f"pcb-layout.json：{r} 要写成 [x, y, 角度]")
            continue
        if ol and not (ol[0] <= v[0] <= ol[2] and ol[1] <= v[1] <= ol[3]):
            W(f"pcb-layout.json：{r} 的原点 ({v[0]}, {v[1]}) 在板框外面")
    for k, n in collections.Counter((v[0], v[1]) for v in layout.values() if isinstance(v, list) and len(v) == 3).items():
        if n > 1:
            E(f"pcb-layout.json：有 {n} 颗器件摆在同一个位置 {k}")
    stats = {"parts": len(parts), "pins": len(nets), "nets": len(by_net), "nc": sum(1 for v in nets.values() if v[0] == "NC"),
             "checks": len(cfg.get("checks") or [])}
    if ol:
        stats["board_mm"] = f"{(ol[2] - ol[0]) * 0.0254:.2f} x {(ol[3] - ol[1]) * 0.0254:.2f}"
    return errs, warns, stats


def check_substitute_cases(bdir):
    """板子目录里有 substitutes/cases.json 时，把每个替代料比对案例离线重算一遍：
    工程一侧读已导出的网表，候选料一侧读事先从元件库存下的引脚表，结论和不一致的脚都要和案例里写的一样。"""
    path = os.path.join(bdir, "substitutes", "cases.json")
    if not os.path.isfile(path):
        return None, []
    errs = []
    cases = json.load(open(path, encoding="utf-8"))["cases"]
    nl = os.path.join(bdir, "outputs", "netlist", "netlist-jlceda.json")
    if not os.path.isfile(nl):
        return len(cases), ["substitutes/cases.json：缺 outputs/netlist/netlist-jlceda.json，没法离线比对"]
    parts = pincmp.load_netlist(nl)
    for c in cases:
        cand = json.load(open(os.path.join(bdir, "substitutes", c["candidate_file"]), encoding="utf-8"))
        if c["ref"] not in parts:
            errs.append(f"替代料案例 {c['ref']} 对 {c['candidate_file']}：网表里没有这个位号")
            continue
        r = pincmp.compare_pins({n: q["name"] for n, q in parts[c["ref"]]["pins"].items()}, {q["pin"]: q["name"] for q in cand["pins"]})
        got = "same" if r["same_pinout"] else "different"
        if got != c["expect"] or r["different_pins"] != c["different_pins"]:
            errs.append(f"替代料案例 {c['ref']} 对 {cand['device']}：预期 {c['expect']} {c['different_pins']}，算出来是 {got} {r['different_pins']}")
    return len(cases), errs


def main(argv):
    targets = argv or sorted(os.path.join(ROOT, "boards", d) for d in os.listdir(os.path.join(ROOT, "boards"))
                             if os.path.isdir(os.path.join(ROOT, "boards", d)))
    bad = 0
    core = check_core()
    print(f"[逐脚比对核心] {'过' if not core else '不过'}")
    for e in core:
        print("  错：" + e)
    bad += len(core)
    for t in targets:
        errs, warns, stats = check_board(t)
        name = os.path.basename(os.path.normpath(t))
        print(f"[{name}] {'过' if not errs else '不过'}  错 {len(errs)}  提醒 {len(warns)}"
              + (f"  器件 {stats['parts']} 颗、引脚 {stats['pins']} 只、网络 {stats['nets']} 个、有意不接 {stats['nc']} 只、"
                 f"板子 {stats.get('board_mm', '?')} mm、板级检查 {stats['checks']} 项" if stats else ""))
        n_cases, case_errs = check_substitute_cases(t)
        if n_cases is not None:
            print(f"  替代料比对案例 {n_cases} 个：{'过' if not case_errs else '不过'}")
            errs = errs + case_errs
        for e in errs:
            print("  错：" + e)
        for w in warns:
            print("  提醒：" + w)
        bad += len(errs)
    print("自测结果：" + ("全部通过" if not bad else f"有 {bad} 处错"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

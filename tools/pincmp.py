#!/usr/bin/env python3
"""逐脚比对的核心：纯函数，不碰编辑器，只吃文件。

三种比对都在这里，共用同一条归一化规则（和公开考题 SamePinout 一致）：
引脚名转大写、去掉空白，别的字符（+ - ~ { } / _ 等）都算数，不用任何别名表。

  gate1          关卡一：工程网表里读回的「每只脚 → 网络」对设计意图（nets.json）
  compare_pins   两张「引脚号 → 引脚名」的表逐脚比（替代料比对、库符号对官方引脚表都用它）
  samepinout     拿 SamePinout 的题目回归 compare_pins
"""
import json
import re


def norm(name):
    """SamePinout 的归一化：转大写，去掉空白。别的一律不动。"""
    return re.sub(r"\s+", "", str(name).upper())


def pin_key(num):
    """排序用：纯数字的引脚号按数值排，其余（A1B12 这类）按字符串排在后面。"""
    s = str(num)
    return (0, int(s), "") if s.isdigit() else (1, 0, s)


def load_netlist(path):
    """读嘉立创 JSON 网表（SCH_Netlist.getNetlist('JLCEDA') 导出的文件）。
    返回 {位号: {"device","manufacturer","mpn","lcsc","footprint","pins": {引脚号: {"name","net"}}}}"""
    nl = json.load(open(path, encoding="utf-8"))
    out = {}
    for c in nl["components"].values():
        p = c["props"]
        ref = p.get("Designator")
        if not ref:
            continue
        out[ref] = {
            "device": p.get("DeviceName", ""),
            "manufacturer": p.get("Manufacturer", ""),
            "mpn": p.get("Manufacturer Part", ""),
            "lcsc": p.get("Supplier Part", ""),
            "footprint": p.get("FootprintName", ""),
            "pins": {str(q["number"]): {"name": q.get("name") or "", "net": q.get("net") or ""}
                     for q in c["pinInfoMap"].values()},
        }
    return out


def gate1(parts, nets, only=None):
    """关卡一。parts 是 load_netlist 的结果，nets 是 nets.json 里的 "nets"。
    设计意图里写 NC 的脚，读回应该是空网络。网络名按大写比（编辑器会把网络名转成大写）。
    返回 (逐脚结果列表, 差异列表)。"""
    got = {f"{ref}.{n}": (q["net"], q["name"]) for ref, c in parts.items() for n, q in c["pins"].items()}
    rows, mism = [], []
    for k in sorted(set(got) | set(nets), key=lambda k: (k.split(".", 1)[0], pin_key(k.split(".", 1)[1]))):
        if only and not k.startswith(only + "."):
            continue
        w, g = nets.get(k), got.get(k)
        wnet = None if w is None else ("" if w[0] == "NC" else w[0].upper())
        gnet = None if g is None else g[0].upper()
        ok = wnet == gnet
        rows.append({"pin": k, "lib_name": g[1] if g else None, "want": w[0] if w else None,
                     "got": g[0] if g else None, "ok": ok})
        if not ok:
            mism.append(rows[-1])
    return rows, mism


def gate1_text(rows, mism, nets, parts, only=None, detail=False):
    """关卡一的文字结果。最后一行是汇总，格式和 12-04 第一次手工跑时的一样，方便直接 diff。"""
    lines = []
    if detail:
        for r in rows:
            lines.append(f"{r['pin']:8} 库引脚名={r['lib_name'] if r['lib_name'] is not None else '-':6} "
                         f"设计意图={r['want'] if r['want'] is not None else '-':8} "
                         f"读回={r['got'] if r['got'] is not None else '-':8} {'一致' if r['ok'] else '不一致 <<<'}")
    n_want = len([k for k in nets if not only or k.startswith(only + ".")])
    n_got = sum(len(c["pins"]) for ref, c in parts.items() if not only or ref == only)
    lines.append(f"对账引脚数: {len(rows)} | 设计意图表: {n_want} | 网表读回: {n_got} | 差异数: {len(mism)}")
    for m in mism:
        lines.append(f"  差异: {m['pin']} 设计意图={m['want']} 读回={m['got']}")
    return "\n".join(lines) + "\n"


def compare_pins(pins_a, pins_b):
    """两张 {引脚号: 引脚名} 的表逐脚比。
    返回 {"same_pinout": 真/假, "different_pins": [不一致的引脚号], "rows": [...]}。
    一边有、另一边没有的引脚号也算不一致。"""
    a = {str(k).strip(): v for k, v in pins_a.items()}
    b = {str(k).strip(): v for k, v in pins_b.items()}
    rows, diff = [], []
    for n in sorted(set(a) | set(b), key=pin_key):
        na, nb = a.get(n), b.get(n)
        same = na is not None and nb is not None and norm(na) == norm(nb)
        rows.append({"pin": n, "name_a": na, "name_b": nb, "same": same})
        if not same:
            diff.append(n)
    return {"same_pinout": not diff, "different_pins": diff, "rows": rows}


def samepinout(questions_path):
    """用 SamePinout 的题目回归 compare_pins：每道题的 pins_a / pins_b 喂进去，
    结论（same_pinout）和不一致的脚（different_pins）都要和题目的标准答案一样。"""
    total = ok = 0
    bad = []
    for line in open(questions_path, encoding="utf-8"):
        if not line.strip():
            continue
        q = json.loads(line)
        r = compare_pins(q["pins_a"], q["pins_b"])
        total += 1
        good = (r["same_pinout"] == q["answer"]["same_pinout"]
                and sorted(r["different_pins"], key=pin_key) == sorted(map(str, q["answer"]["different_pins"]), key=pin_key))
        ok += good
        if not good:
            bad.append(q["id"])
    return {"total": total, "agree": ok, "disagree": bad}

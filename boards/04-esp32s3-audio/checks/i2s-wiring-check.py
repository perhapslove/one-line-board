#!/usr/bin/env python3
"""I2S 接法检查（这块板特有，原理图阶段）：从导出的网表读回每只脚接到哪，按官方手册的要求逐条判。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/i2s-wiring-check.py outputs/netlist/netlist-jlceda.json

判的东西和出处（判据写死在下面的 RULES 和代码里，跑之前定的，跑完不改）：
- 麦克风 U3（ICS-43434，TDK DS-000069 Table 8）：WS、SCK、SD 各接到模组的一只 GPIO；LR 接地（= 左声道，Table 8「When set low ... left channel」）；
  VDD 接 3V3（供电 1.65–3.63 V），VDD 网络上有一颗 100 nF 对地的电容（Table 8「decoupled to GND with a 0.1 μF capacitor」）；
  SD 上有一颗对地的下拉电阻，10 kΩ 到 100 kΩ（Theory of Operation「A 100 kΩ resistor is sufficient ... a smaller resistor, such as 10 kΩ, can be used」）。
- 功放 U4（MAX98357A，ADI 19-6779 Rev 16）：DIN、BCLK、LRCLK 各接到模组的一只 GPIO；两只 VDD 接 VBUS（5 V，供电 2.5–5.5 V），
  VBUS 上有 10 µF 和 100 nF 对地的电容各至少一颗（Power-Supply Input「Bypass VDD with a 0.1µF and 10µF capacitor」）；
  GAIN_SLOT 接 VDD 那个网络（Table 8「Connect to VDD」= 6 dB）；SD_MODE 经一颗电阻接到模组的一只 GPIO，
  电阻 1 kΩ 到 3.3 kΩ（手册「a small resistance (~2kΩ) in series with SD_MODE」），并算 GPIO 输出 3.3 V 时 SD_MODE 上的电压要高于 B2 门限最大值 1.5 V（= 左声道），
  这里内部下拉取最小值 92 kΩ（Electrical Characteristics「SD_MODE Pulldown Resistor 92 / 100 / 108 kΩ」）；
  OUTP、OUTN 只接到喇叭插座 J2 的两只脚；三只 GND 和裸露焊盘接地；四只 N.C. 不接。
- 用到的 GPIO 不能是启动相关的脚（IO0、IO3、IO45、IO46）、USB 脚（IO19、IO20）、串口 0（TXD0、RXD0）：第 2 级 README 3.3、3.4 核过的结论。
  用到 IO35、IO36、IO37 时，模组必须是 N8R2 这类 Quad PSRAM 的型号（乐鑫手册 Table 3-1 脚注 b：Octal PSRAM 的型号这三只脚被占用）。
- 麦克风和功放各用各的脚，不共用。
阻值、容值从器件名里的标准编码读（0805W8F1003T5E 的 1003 = 100 kΩ；CL21B104KBCNNNC 的 104 = 100 nF），读不出来的算不合格。"""
import json
import re
import sys

NETLIST = sys.argv[1]
nl = json.load(open(NETLIST, encoding="utf-8"))
parts = {}
for c in nl["components"].values():
    p = c["props"]
    ref = p.get("Designator")
    if ref:
        parts[ref] = {"device": p.get("DeviceName", ""), "pins": {str(q["number"]): {"name": q.get("name") or "", "net": (q.get("net") or "").upper()}
                                                              for q in c["pinInfoMap"].values()}}
by_net = {}
for ref, c in parts.items():
    for n, q in c["pins"].items():
        if q["net"]:
            by_net.setdefault(q["net"], []).append((ref, n, q["name"]))

problems, facts = [], []
P = problems.append


def pin_by_name(ref, name):
    hits = [(n, q) for n, q in parts[ref]["pins"].items() if q["name"] == name]
    return hits


def net_of(ref, name):
    hits = pin_by_name(ref, name)
    if len(hits) != 1:
        P(f"{ref} 上叫 {name} 的脚有 {len(hits)} 只（应该正好 1 只）")
        return ""
    return hits[0][1]["net"]


def value_of(ref):
    """从器件名读阻值（Ω）或容值（F）。厚声 0805W8F 系列：4 位编码，前 3 位有效数字、第 4 位是 10 的几次方；三星 CL21：3 位编码，单位 pF。"""
    dev = parts[ref]["device"]
    m = re.match(r"0805W8F(\d{3})(\d)T5E", dev)
    if m:
        return int(m.group(1)) * 10 ** int(m.group(2)), "Ω"
    m = re.match(r"0805W8F(\d{2})(\d)JT5E", dev)
    if m:
        return int(m.group(1)) * 10 ** int(m.group(2)), "Ω"
    m = re.match(r"CL21[AB](\d{2})(\d)", dev)
    if m:
        return int(m.group(1)) * 10 ** int(m.group(2)) * 1e-12, "F"
    return None, ""


def two_pin_between(net_a, net_b, kind):
    """两只脚分别接在 net_a、net_b 上的电阻或电容（位号 R / C 开头）。"""
    out = []
    for ref, c in parts.items():
        if not ref.startswith(kind) or len(c["pins"]) != 2:
            continue
        nets = sorted(q["net"] for q in c["pins"].values())
        if nets == sorted([net_a, net_b]):
            out.append(ref)
    return out


def module_gpio(net):
    """这个网络接到模组 U2 的哪只脚（返回模组上的引脚名，如 IO17）。"""
    hits = [name for ref, n, name in by_net.get(net, []) if ref == "U2"]
    return hits


BAD_GPIO = {"IO0": "启动脚", "IO3": "启动脚", "IO45": "启动脚", "IO46": "启动脚", "IO19": "USB D-", "IO20": "USB D+", "TXD0": "串口 0", "RXD0": "串口 0"}
used = {}

# ---- 麦克风 U3
for name in ("WS", "SCK", "SD"):
    net = net_of("U3", name)
    g = module_gpio(net) if net else []
    if len(g) != 1:
        P(f"麦克风 U3 的 {name}（网络 {net or '空'}）应该正好接到模组的一只脚，实际接到 {g}")
        continue
    used.setdefault(g[0], []).append(f"U3.{name}")
    facts.append(f"麦克风 {name} → 模组 {g[0]}（网络 {net}）")
lr = net_of("U3", "LR")
if lr != "GND":
    P(f"麦克风 U3 的 LR 应该接地（左声道），实际接在 {lr or '空'}")
else:
    facts.append("麦克风 LR 接地 → 左声道")
vdd = net_of("U3", "VDD")
if vdd != "3V3":
    P(f"麦克风 U3 的 VDD 应该接 3V3，实际接在 {vdd or '空'}")
caps = [c for c in two_pin_between(vdd, "GND", "C") if value_of(c)[0] and abs(value_of(c)[0] - 100e-9) < 1e-12]
if not caps:
    P("麦克风 VDD 网络上找不到 100 nF 对地的电容")
else:
    facts.append(f"麦克风去耦：{caps} 是 100 nF（3V3 上 100 nF 的电容不只服务麦克风，离得近不近在 PCB 阶段的 audio-layout 检查里量）")
sd = net_of("U3", "SD")
pd = [r for r in two_pin_between(sd, "GND", "R") if value_of(r)[0] and 10e3 <= value_of(r)[0] <= 100e3]
if len(pd) != 1:
    P(f"麦克风 SD（{sd}）上应该正好有一颗 10 kΩ 到 100 kΩ 的对地下拉电阻，实际 {pd}")
else:
    facts.append(f"麦克风 SD 下拉：{pd[0]} = {value_of(pd[0])[0] / 1e3:g} kΩ")

# ---- 功放 U4
for name in ("DIN", "BCLK", "LRCLK"):
    net = net_of("U4", name)
    g = module_gpio(net) if net else []
    if len(g) != 1:
        P(f"功放 U4 的 {name}（网络 {net or '空'}）应该正好接到模组的一只脚，实际接到 {g}")
        continue
    used.setdefault(g[0], []).append(f"U4.{name}")
    facts.append(f"功放 {name} → 模组 {g[0]}（网络 {net}）")
vdd_nets = {q["net"] for q in parts["U4"]["pins"].values() if q["name"] == "VDD"}
if vdd_nets != {"VBUS"}:
    P(f"功放两只 VDD 应该都接 VBUS（5 V），实际接在 {sorted(vdd_nets)}")
else:
    facts.append("功放 VDD（两只）接 VBUS")
vb_caps = [(c, value_of(c)[0]) for c in two_pin_between("VBUS", "GND", "C")]
has10u = any(v and abs(v - 10e-6) < 1e-9 for _, v in vb_caps)
has100n = any(v and abs(v - 100e-9) < 1e-12 for _, v in vb_caps)
if not (has10u and has100n):
    P(f"VBUS 上应该有 10 µF 和 100 nF 对地的电容各至少一颗，实际 {vb_caps}")
else:
    facts.append(f"VBUS 对地电容：{', '.join(f'{c}={v * 1e6:g} µF' for c, v in vb_caps)}")
gain = net_of("U4", "GAIN_SLOT")
if gain != "VBUS":
    P(f"功放 GAIN_SLOT 应该接 VDD 那个网络（VBUS，= 6 dB），实际接在 {gain or '空'}")
else:
    facts.append("功放 GAIN_SLOT 接 VDD（VBUS）→ 增益 6 dB")
sdm = net_of("U4", "SD_MODE#")
series = [r for r, c in parts.items() if r.startswith("R") and sdm in {q["net"] for q in c["pins"].values()}]
if len(series) != 1 or len(by_net.get(sdm, [])) != 2:
    P(f"功放 SD_MODE（{sdm}）上应该只有功放自己和一颗串联电阻，实际 {by_net.get(sdm)}")
else:
    r = series[0]
    other = [q["net"] for q in parts[r]["pins"].values() if q["net"] != sdm][0]
    g = module_gpio(other)
    val = value_of(r)[0]
    if len(g) != 1:
        P(f"功放 SD_MODE 的串联电阻 {r} 另一头（{other}）应该接到模组的一只脚，实际 {g}")
    elif not val or not (1e3 <= val <= 3.3e3):
        P(f"功放 SD_MODE 的串联电阻 {r} 是 {val} Ω，判据 1 kΩ 到 3.3 kΩ（手册：~2kΩ）")
    else:
        used.setdefault(g[0], []).append("U4.SD_MODE")
        v = 3.3 * 92e3 / (92e3 + val)
        if v <= 1.5:
            P(f"GPIO 输出 3.3 V 时 SD_MODE 上只有 {v:.2f} V，不高于 B2 门限最大值 1.5 V，选不到左声道")
        facts.append(f"功放 SD_MODE ← {r}（{val / 1e3:g} kΩ）← 模组 {g[0]}（网络 {other}）；GPIO 出 3.3 V 时 SD_MODE 约 {v:.2f} V（内部下拉取最小 92 kΩ）> 1.5 V → 左声道；GPIO 出低 → 关断")
for name, want in (("OUTP", "J2.1"), ("OUTN", "J2.2")):
    net = net_of("U4", name)
    members = sorted(f"{ref}.{n}" for ref, n, _ in by_net.get(net, []))
    if members != sorted([f"U4.{[n for n, q in parts['U4']['pins'].items() if q['name'] == name][0]}", want]):
        P(f"功放 {name}（{net}）应该只接到 {want}，实际接到 {members}")
    else:
        facts.append(f"功放 {name} → {want}（网络 {net}，只有这两只脚）")
gnd_pins = [n for n, q in parts["U4"]["pins"].items() if q["name"] in ("GND", "EP")]
bad = [n for n in gnd_pins if parts["U4"]["pins"][n]["net"] != "GND"]
if bad or len(gnd_pins) != 4:
    P(f"功放三只 GND 和裸露焊盘 EP 应该都接地，没接地的：{bad}（找到 {len(gnd_pins)} 只）")
else:
    facts.append("功放三只 GND 和裸露焊盘接地")
nc = [n for n, q in parts["U4"]["pins"].items() if q["name"] == "N.C."]
if len(nc) != 4 or any(parts["U4"]["pins"][n]["net"] for n in nc):
    P(f"功放四只 N.C. 应该都不接，实际 {[(n, parts['U4']['pins'][n]['net']) for n in nc]}")

# ---- GPIO 规则
for g, who in sorted(used.items()):
    if g in BAD_GPIO:
        P(f"{who} 用了模组的 {g}，它是{BAD_GPIO[g]}，第 2 级核过不能占")
    if len(who) > 1:
        P(f"模组的 {g} 同时接了 {who}，麦克风和功放应该各用各的脚")
octal = [g for g in used if g in ("IO35", "IO36", "IO37")]
if octal and "N8R2" not in parts["U2"]["device"]:
    P(f"用了 {octal}，但模组是 {parts['U2']['device']}，不是 Quad PSRAM 的 N8R2；Octal PSRAM 的型号这三只脚被占用")
elif octal:
    facts.append(f"用到 {octal}：模组是 {parts['U2']['device']}（Quad PSRAM），这三只脚可用（乐鑫手册 Table 3-1 脚注 b）")

for f in facts:
    print("  " + f)
for p in problems:
    print("  问题：" + p)
print(f"I2S 接法检查：麦克风用 {sorted(g for g, w in used.items() if any(x.startswith('U3') for x in w))}，"
      f"功放用 {sorted(g for g, w in used.items() if any(x.startswith('U4') for x in w))} | 问题 {len(problems)} 个")
sys.exit(1 if problems else 0)

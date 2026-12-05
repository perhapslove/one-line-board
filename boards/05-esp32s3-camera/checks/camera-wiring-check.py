#!/usr/bin/env python3
"""摄像头接法检查（这块板特有，原理图阶段）：从导出的网表读回每只脚接到哪，按官方资料逐条判。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/camera-wiring-check.py <嘉立创 JSON 网表> <乐鑫 S3-EYE 摘录>

判据（跑之前写死，出处写在每条后面；「我定的」是我自己定的数，不是官方的）：
一、GPIO
  1. 16 根摄像头网络（CAM_SIOD/SIOC/VSYNC/HREF/XCLK/PCLK/Y2～Y9/PWDN/RESET）各自正好接到模组 U2 的一只脚，一只脚不许两用。
  2. 不许用：启动脚 IO0、IO3、IO45、IO46；USB 脚 IO19、IO20；JTAG 脚 IO39～IO42；串口 0 的 TXD0、RXD0
     （ESP32-S3 手册 v2.2 第 2.3.5 节：这些是 Priority 3，「should be used with caution」）；
     IO26～IO37（同一手册 Table 2-14：接芯片里的闪存和 PSRAM，Octal 时 IO33～IO37 也被占；模组手册 Table 3-1 脚注 b）；
     IO48（这块板的用户灯，第 2 级定的）。
  3. 14 根并口和 SCCB 信号的 GPIO 和乐鑫 ESP32-S3-EYE 一样（从摘录里 who_camera.h 那一段程序解析：D0～D7 = Y2～Y9）。
     这是我定的规矩：照抄官方板子，好处是能直接用 esp-who 的 ESP_S3_EYE 配置。PWDN、RESET 乐鑫板上没接 GPIO（-1），这里不比。
  4. 并口这 12 根（VSYNC、HREF、XCLK、PCLK、Y2～Y9）只接两只脚：模组和排线座，不留去排针的支线（我定的：PCLK、XCLK 是二三十兆的时钟，线越短越好）。
二、三路电（DOVDD、AVDD 的供电范围出自 OV2640 手册 v2.2 Table 6 和 OmniVision 应用笔记 Rev 1.04；DVDD 12-05 起按乐鑫 ESP32-S3-EYE 原理图，见第 7 项）
  5. U3 是 ME6211C28：输入和 CE 接 VBUS（常开），输出 CAM_DOVDD = 2.8 V ±2%（ME6211 手册 Ver07：输出电压 X0.98～X1.02）。
     DOVDD 要落在 1.71～3.3 V（手册 VDD-IO）且 1.8～3.0 V（应用笔记）。
  6. AVDD 由 DOVDD 经一颗 1～10 Ω 的电阻得到（应用笔记第 5 页 R1 = 5 Ω）。最坏 AVDD = DOVDD 最小值 − 40 mA（手册 IDDA-A 最大）× 电阻 × 1.05，
     要 ≥ 2.5 V；DOVDD 最大值 ≤ 3.0 V（手册 VDD-A 2.5～3.0 V）。
  7. U4 是 ME6211C15（固定 1.5 V，和 U3 同系列）：输入和 CE 接 VBUS（常开），第 4 脚 NC 不接，输出 CAM_DVDD。
     判据：标称 1.5 V，出自乐鑫 ESP32-S3-EYE 原理图 v2.2（第 2 页 U7 ME6211C15M5G-N 出 VDD_1V5，第 4 页 VDD_1V5 经 R48 0 Ω 到 DVDD_1V5、接排线第 10 脚；
     从摘录 A1、A2、A3 解析）：U4 型号里的电压码要和乐鑫 U7 的一样。最坏范围按 ME6211 手册 Ver07 的输出精度 ±2%（第 1 页「高输出精度：±2％」，
     各型号参数表「X 0.98～X 1.02」）算：1.47～1.53 V。判据改动来自仓库主人 12-05 的拍板，不是为了让检查过。
     原判据（12-04）是 TLV75801P 可调输出落在 OmniVision 手册 VDD-D 1.24～1.36 V；现在 OmniVision 的范围只打印出来对照，不作判据
     （1.5 V 超出它的上限；能用的前提是模组排线第 10 脚先进模组上的稳压，见 board.json 的 unverified）。
  8. 电容：CAM_DOVDD、CAM_AVDD、CAM_DVDD 各至少一颗 ≥ 4.7 µF 对地（应用笔记第 5 页 C1、C2、C3 都是 4.7 µF）；
     CAM_DOVDD、CAM_DVDD 各至少一颗 100 nF 对地（乐鑫 S3-EYE C36、C38）；CAM_DOVDD、CAM_DVDD 各自对地电容总量 ≥ 1 µF（ME6211 典型电路 CL 1 µF，手册没给上限）；
     VBUS 上 ≥ 1 µF 的电容至少 3 颗（AP2112、两颗 ME6211 各要一颗输入电容：ME6211 典型电路 CIN 1 µF）。
三、上下拉
  9. CAM_SIOD、CAM_SIOC 各正好一颗电阻上拉到 3V3，2.2～10 kΩ（应用笔记 2.1：typical 4.7K；乐鑫 S3-EYE 用 2.2K）。
 10. CAM_RESET 一颗电阻上拉到 CAM_DOVDD、CAM_PWDN 一颗电阻下拉到 GND，都在 4.7～100 kΩ（OV2640 手册 Table 3：RESETB「connect to DOVDD using an external pull-up」，
     PWDN「connect to DGND using an external pull-down」；乐鑫 S3-EYE R57、R63 都是 10K；范围是我定的）。
四、电平
 11. 摄像头输出的高电平按 DOVDD 算（手册只给了 1.8 V IO 时的 VOH，2.8 V 时的没给——这是假设），要高于 ESP32-S3 的 VIH 最小值 0.75 × 3.3 = 2.475 V（ESP32-S3 手册 Table 5-4）。
 12. ESP32 往摄像头送的 3.3 V（XCLK、RESET、PWDN，SCCB 上拉也到 3.3 V）不超过摄像头的绝对最大 VDD-IO + 1 V（OV2640 手册 Table 5），按 DOVDD 最小值算。
五、电流和发热（VBUS 按 5.25 V 算，这是 USB 2.0 规定的上限，我取的，不出自本板的资料）
 13. U3 的负载 = IDDA-A 40 mA + IDDA-IO 15 mA（手册 Table 6 最大值）≤ ME6211C28 最大输出 450 mA；功耗 ≤ 250 mW（ME6211 手册 SOT-23 允许最大功率）。
 14. U4 的负载 = IDDA-D 60 mA（OV2640 手册 Table 6 压缩模式最大值）≤ 300 mA（ME6211 手册没有 C15 单独的参数表，相邻的 C12、C18 两张表最大输出电流都是 300 mA，
     取它——这是推断）；功耗 =（5.25 − DVDD 最小值）× 60 mA ≤ 250 mW（ME6211 手册 Ver07 极限参数，SOT-23 允许最大功率；和第 13 项 U3 同一条）。
     结温：ME6211 手册（Ver07 中文、V14 英文两份）都没给热阻，也没给结温上限，按手册算不了结温，所以这一项按手册给的允许最大功率判。
     原判据（12-04）是「50 °C 环境 + 功耗 × 176.9 °C/W（TI 手册 DBV RθJA）≤ 125 °C」，换芯片后 TI 的热阻不适用。判据改动来自仓库主人 12-05 的拍板
     （换芯片），不是为了让检查过。另外打印两个推断出来的结温作参考、不作判据：①借 TI 同封装（DBV，SOT-23-5）的 176.9 °C/W；
     ②假设「250 mW 是 25 °C 环境、结温上限 125 °C」反推出等效热阻 400 °C/W（这两个条件手册都没写）。
阻值、容值从器件名里的标准编码读；读不出来的算不合格。"""
import json
import re
import sys

NETLIST, EYE = sys.argv[1], sys.argv[2]
nl = json.load(open(NETLIST, encoding="utf-8"))
parts = {}
for c in nl["components"].values():
    p = c["props"]
    if p.get("Designator"):
        parts[p["Designator"]] = {"device": p.get("DeviceName", ""), "pins": {str(q["number"]): {"name": q.get("name") or "", "net": (q.get("net") or "").upper()}
                                                                        for q in c["pinInfoMap"].values()}}
by_net = {}
for ref, c in parts.items():
    for n, q in c["pins"].items():
        if q["net"]:
            by_net.setdefault(q["net"], []).append((ref, n, q["name"]))
problems, facts = [], []
P, F = problems.append, facts.append

# 少数几颗器件名里看不出数值，按立创商城的料号说明登记（_raw/stock/*.json 的 productIntroEn）
KNOWN = {"0805W8J047JT5E": (4.7, "Ω")}


def value_of(ref):
    dev = parts[ref]["device"]
    if dev in KNOWN:
        return KNOWN[dev]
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


def two_pin(kind, net_a, net_b):
    out = []
    for ref, c in parts.items():
        if ref.startswith(kind) and len(c["pins"]) == 2 and sorted(q["net"] for q in c["pins"].values()) == sorted([net_a, net_b]):
            out.append(ref)
    return out


def caps_on(net):
    return [(r, value_of(r)[0]) for r in two_pin("C", net, "GND")]


def pin_net(ref, name):
    hits = [q["net"] for q in parts[ref]["pins"].values() if q["name"] == name]
    return hits[0] if len(hits) == 1 else None


# ---- 一、GPIO
SIG = ["CAM_SIOD", "CAM_SIOC", "CAM_VSYNC", "CAM_HREF", "CAM_XCLK", "CAM_PCLK"] + [f"CAM_Y{k}" for k in range(2, 10)] + ["CAM_PWDN", "CAM_RESET"]
BAD = {"IO0": "启动脚", "IO3": "启动脚", "IO45": "启动脚", "IO46": "启动脚", "IO19": "USB D-", "IO20": "USB D+",
       "IO39": "JTAG", "IO40": "JTAG", "IO41": "JTAG", "IO42": "JTAG", "TXD0": "串口 0", "RXD0": "串口 0", "IO48": "用户灯"}
BAD.update({f"IO{k}": "闪存 / PSRAM" for k in range(26, 38)})
gpio = {}
for net in SIG:
    g = [name for ref, n, name in by_net.get(net, []) if ref == "U2"]
    if len(g) != 1:
        P(f"{net} 应该正好接到模组的一只脚，实际 {g}")
        continue
    gpio[net] = g[0]
    if g[0] in BAD:
        P(f"{net} 接到了模组的 {g[0]}，它是{BAD[g[0]]}，不能用")
dup = {g for g in gpio.values() if list(gpio.values()).count(g) > 1}
if dup:
    P(f"这些 GPIO 被两根摄像头网络共用：{sorted(dup)}")
F("用到的 GPIO：" + "，".join(f"{n.replace('CAM_', '')}={g}" for n, g in gpio.items()))
F(f"模组是 {parts['U2']['device']}；IO26～IO37 一只都没用，换成 Octal PSRAM 的型号（如 N8R8、N16R8）这张分配表也不用改")
txt = open(EYE, encoding="utf-8").read()
blk = txt[txt.index("B. who_camera.h"):txt.index("===== C.")]
eye = {k: int(v) for k, v in re.findall(r"#define CAMERA_PIN_(\w+) (-?\d+)", blk)}
want = {"CAM_SIOD": eye.get("SIOD"), "CAM_SIOC": eye.get("SIOC"), "CAM_VSYNC": eye.get("VSYNC"), "CAM_HREF": eye.get("HREF"),
        "CAM_XCLK": eye.get("XCLK"), "CAM_PCLK": eye.get("PCLK")}
want.update({f"CAM_Y{k + 2}": eye.get(f"D{k}") for k in range(8)})
if len([v for v in want.values() if v is not None]) != 14:
    P(f"乐鑫 who_camera.h 那一段没解析全：{eye}")
same = [n for n, v in want.items() if gpio.get(n) == f"IO{v}"]
diff = [f"{n}：这块板 {gpio.get(n)}，乐鑫 IO{v}" for n, v in want.items() if gpio.get(n) != f"IO{v}"]
F(f"和乐鑫 ESP32-S3-EYE（who_camera.h）比：14 根里一样 {len(same)} 根" + (f"，不一样：{diff}" if diff else ""))
if diff:
    P("并口和 SCCB 的 GPIO 和乐鑫 ESP32-S3-EYE 不一样：" + "；".join(diff))
for net in ["CAM_VSYNC", "CAM_HREF", "CAM_XCLK", "CAM_PCLK"] + [f"CAM_Y{k}" for k in range(2, 10)]:
    members = sorted(f"{r}.{n}" for r, n, _ in by_net.get(net, []))
    if len(members) != 2 or not any(m.startswith("U2.") for m in members) or not any(m.startswith("J2.") for m in members):
        P(f"{net} 应该只接模组和排线座两只脚，实际 {members}")
F("并口 12 根网络都只接模组和排线座两只脚（没有去排针的支线）" if not any("只接模组和排线座" in p for p in problems) else "并口网络有支线，见问题")
cfg = {"pin_pwdn": gpio.get("CAM_PWDN"), "pin_reset": gpio.get("CAM_RESET"), "pin_xclk": gpio.get("CAM_XCLK"),
       "pin_sccb_sda": gpio.get("CAM_SIOD"), "pin_sccb_scl": gpio.get("CAM_SIOC"), "pin_vsync": gpio.get("CAM_VSYNC"),
       "pin_href": gpio.get("CAM_HREF"), "pin_pclk": gpio.get("CAM_PCLK")}
cfg.update({f"pin_d{k}": gpio.get(f"CAM_Y{k + 2}") for k in range(8)})
F("给 esp32-camera 的引脚配置（D0～D7 = Y2～Y9）：" + json.dumps({k: int(v[2:]) if v else None for k, v in cfg.items()}))

# ---- 二、三路电
u3, u4 = parts.get("U3", {}), parts.get("U4", {})
if "ME6211C28" not in u3.get("device", ""):
    P(f"U3 应该是 ME6211C28，实际 {u3.get('device')}")
else:
    if pin_net("U3", "VIN") != "VBUS" or pin_net("U3", "CE") != "VBUS" or pin_net("U3", "VSS") != "GND" or pin_net("U3", "VOUT") != "CAM_DOVDD":
        P(f"U3 接法不对：VIN={pin_net('U3', 'VIN')} CE={pin_net('U3', 'CE')} VSS={pin_net('U3', 'VSS')} VOUT={pin_net('U3', 'VOUT')}")
dov = (2.8 * 0.98, 2.8 * 1.02)
F(f"DOVDD = 2.8 V ±2% → {dov[0]:.3f}～{dov[1]:.3f} V（手册 1.71～3.3 V，应用笔记 1.8～3.0 V）")
if not (dov[0] >= 1.8 and dov[1] <= 3.0):
    P("DOVDD 范围超出 1.8～3.0 V")
rav = two_pin("R", "CAM_DOVDD", "CAM_AVDD")
if len(rav) != 1 or not value_of(rav[0])[0] or not (1 <= value_of(rav[0])[0] <= 10):
    P(f"CAM_DOVDD 和 CAM_AVDD 之间应该正好一颗 1～10 Ω 的电阻，实际 {[(r, value_of(r)) for r in rav]}")
else:
    rv = value_of(rav[0])[0]
    av_min = dov[0] - 0.040 * rv * 1.05
    F(f"AVDD = DOVDD 经 {rav[0]}（{rv:g} Ω）→ 最坏 {av_min:.3f}～{dov[1]:.3f} V（手册 2.5～3.0 V；40 mA 时电阻上掉 {0.040 * rv * 1.05:.3f} V）")
    if av_min < 2.5 or dov[1] > 3.0:
        P(f"AVDD 最坏 {av_min:.3f}～{dov[1]:.3f} V，超出 2.5～3.0 V")
# 乐鑫 S3-EYE 的 DVDD：第 2 页 U7 的型号和输出网络（A3），第 4 页这条网络到排线第 10 脚（A2、A1）
m_u7 = re.search(r"U7 ME6211C(\d\d)M5G-N:.*5 OUT → (VDD_\w+)", txt)
eye_v = int(m_u7.group(1)) / 10 if m_u7 else None
eye_net = m_u7.group(2) if m_u7 else None
m_r48 = re.search(rf"{eye_net} → R48 0\(1%\) → (\w+)", txt) if eye_net else None
m_j10 = re.search(r"^10 DVDD\s+(\w+)", txt, re.M)
if not (m_u7 and m_r48 and m_j10 and m_r48.group(1) == m_j10.group(1)):
    P("乐鑫 S3-EYE 摘录里没解析出「U7 → DVDD → 排线第 10 脚」这一路：" + str([bool(m_u7), bool(m_r48), m_j10.group(1) if m_j10 else None]))
    eye_v = None
else:
    F(f"乐鑫 S3-EYE（原理图 v2.2）：U7 ME6211C{m_u7.group(1)}M5G-N → {eye_net} → R48 0 Ω → {m_r48.group(1)} → 排线第 10 脚 DVDD，标称 {eye_v:g} V")
m_u4 = re.search(r"ME6211C(\d\d)", u4.get("device", ""))
if not m_u4:
    P(f"U4 应该是 ME6211C15，实际 {u4.get('device')}")
else:
    if pin_net("U4", "VIN") != "VBUS" or pin_net("U4", "CE") != "VBUS" or pin_net("U4", "VSS") != "GND" or pin_net("U4", "VOUT") != "CAM_DVDD":
        P(f"U4 接法不对：VIN={pin_net('U4', 'VIN')} CE={pin_net('U4', 'CE')} VSS={pin_net('U4', 'VSS')} VOUT={pin_net('U4', 'VOUT')}")
    if pin_net("U4", "NC") not in ("", None):
        P(f"U4 第 4 脚 NC 应该不接，实际接到 {pin_net('U4', 'NC')}")
    nom = int(m_u4.group(1)) / 10
    lo, hi = nom * 0.98, nom * 1.02
    F(f"DVDD = U4 {u4['device']} 标称 {nom:g} V ±2%（ME6211 手册 Ver07）→ 最坏 {lo:.3f}～{hi:.3f} V；判据：标称和乐鑫 S3-EYE 的 {eye_v} V 一样")
    if eye_v is None or abs(nom - eye_v) > 1e-9:
        P(f"DVDD 标称 {nom:g} V，和乐鑫 S3-EYE 的 {eye_v} V 不一样")
    F(f"对照（不作判据）：OmniVision OV2640 手册 VDD-D 1.24～1.36 V，最坏 {hi:.3f} V 高出上限 {hi - 1.36:.3f} V；能用的前提是模组排线第 10 脚先进模组上的稳压（没核实）")
    dvdd = (lo, hi)
for net in ("CAM_DOVDD", "CAM_AVDD", "CAM_DVDD"):
    cs = caps_on(net)
    big = [r for r, v in cs if v and v >= 4.7e-6 * 0.99]
    F(f"{net} 对地电容：" + "，".join(f"{r}={v * 1e6:g} µF" for r, v in cs))
    if not big:
        P(f"{net} 上没有 ≥ 4.7 µF 的对地电容")
    if net != "CAM_AVDD" and not [r for r, v in cs if v and abs(v - 100e-9) < 1e-12]:
        P(f"{net} 上没有 100 nF 的对地电容")
for net in ("CAM_DOVDD", "CAM_DVDD"):
    tot = sum(v for _, v in caps_on(net) if v)
    if tot < 1e-6 * 0.99:
        P(f"{net} 上电容总量 {tot * 1e6:g} µF，ME6211 典型电路 CL 1 µF")
vb = [(r, v) for r, v in caps_on("VBUS") if v and v >= 1e-6 * 0.99]
F(f"VBUS 上 ≥ 1 µF 的电容 {len(vb)} 颗：{[r for r, _ in vb]}")
if len(vb) < 3:
    P("VBUS 上 ≥ 1 µF 的电容不到 3 颗")

# ---- 三、上下拉
for net in ("CAM_SIOD", "CAM_SIOC"):
    pu = two_pin("R", net, "3V3")
    if len(pu) != 1 or not (2.2e3 <= (value_of(pu[0])[0] or 0) <= 10e3):
        P(f"{net} 应该正好一颗 2.2～10 kΩ 上拉到 3V3，实际 {[(r, value_of(r)) for r in pu]}")
    else:
        F(f"{net} 上拉 {pu[0]} = {value_of(pu[0])[0] / 1e3:g} kΩ 到 3V3")
for net, to, word in (("CAM_RESET", "CAM_DOVDD", "上拉"), ("CAM_PWDN", "GND", "下拉")):
    r = two_pin("R", net, to)
    if len(r) != 1 or not (4.7e3 <= (value_of(r[0])[0] or 0) <= 100e3):
        P(f"{net} 应该正好一颗 4.7～100 kΩ {word}到 {to}，实际 {[(x, value_of(x)) for x in r]}")
    else:
        F(f"{net} {word} {r[0]} = {value_of(r[0])[0] / 1e3:g} kΩ 到 {to}（没上电、程序没管这只脚时：{'RESET 为高 = 不复位' if net == 'CAM_RESET' else 'PWDN 为低 = 正常工作'}）")

# ---- 四、电平
vih = 0.75 * 3.3
F(f"摄像头 → ESP32：DOVDD 最小 {dov[0]:.3f} V，ESP32 VIH 最小 {vih:.3f} V，余量 {dov[0] - vih:.3f} V（假设摄像头输出高电平接近 DOVDD）")
if dov[0] <= vih:
    P("DOVDD 低于 ESP32 的 VIH，摄像头的高电平 ESP32 认不出来")
absmax = dov[0] + 1.0
F(f"ESP32 → 摄像头：最高 3.3 V（按 3.4 V 算），摄像头绝对最大 VDD-IO + 1 V = {absmax:.3f} V")
if 3.4 > absmax:
    P("ESP32 的 3.3 V 超过摄像头输入的绝对最大值")

# ---- 五、电流和发热
vbus = 5.25
p3 = (vbus - dov[0]) * 0.055
F(f"U3 负载 55 mA（≤ 450 mA），功耗 ({vbus} − {dov[0]:.2f}) × 0.055 = {p3 * 1e3:.0f} mW（≤ 250 mW）")
if p3 > 0.25:
    P(f"U3 功耗 {p3 * 1e3:.0f} mW 超过 250 mW")
if "dvdd" in dir():
    p4 = (vbus - dvdd[0]) * 0.060
    F(f"U4 负载 60 mA（≤ 300 mA，推断值），功耗 ({vbus} − {dvdd[0]:.2f}) × 0.060 = {p4 * 1e3:.0f} mW（≤ 250 mW，余量 {250 - p4 * 1e3:.0f} mW）")
    if p4 > 0.25:
        P(f"U4 功耗 {p4 * 1e3:.0f} mW 超过 250 mW")
    tj_a, tj_b = 50 + p4 * 176.9, 50 + p4 * 400
    F(f"U4 结温（推断，不作判据；ME6211 手册没给热阻）：借 TI SOT-23-5 的 176.9 °C/W 约 {tj_a:.0f} °C；"
      f"按「250 mW 是 25 °C、结温上限 125 °C」反推 400 °C/W 约 {tj_b:.0f} °C" + ("（超过 125 °C）" if tj_b > 125 else ""))

for f in facts:
    print("  " + f)
for p in problems:
    print("  问题：" + p)
print(f"摄像头接法检查：GPIO {len(gpio)} 根、和乐鑫 S3-EYE 一样 {len(same)}/14；DOVDD {dov[0]:.2f}～{dov[1]:.2f} V、"
      + (f"DVDD {dvdd[0]:.3f}～{dvdd[1]:.3f} V" if "dvdd" in dir() else "DVDD 没算出来") + f" | 问题 {len(problems)} 个")
sys.exit(1 if problems else 0)

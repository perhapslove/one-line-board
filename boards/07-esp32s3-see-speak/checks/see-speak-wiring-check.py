#!/usr/bin/env python3
"""会看会说的小设备板：接法、电源树、电流预算和发热检查（这块板特有，原理图阶段）。从导出的网表读回每只脚接到哪，按官方资料逐条判。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/see-speak-wiring-check.py <嘉立创 JSON 网表> <乐鑫 ESP32-S3 上电状态摘录> <README.md> <board.json>

判据在第一次跑之前写死在下面（出处写在每条后面；「我定的」是我自己定的数，不是官方的）。官方数字的原文在 evidence/official/ 的摘录里，
第 2、4、5、6 级目录里的摘录按路径引用，不复制。阻值、容值从器件名里的标准编码读；读不出来的算不合格。
一、GPIO 表（README 第 1 节）
  1. 从 README 第 1 节那张表解析「网络 → GPIO」，逐行对网表：每个网络正好接模组 U2 上那一只脚；表里写「—」的脚在网表里不接任何网络。
     表里的网络、GPIO 个数要和下面写死的个数一样（防止表被改坏了、解析出半张表也算过）。
  2. 不许接：IO35、IO36、IO37（留给 Octal PSRAM 的 N8R8）；启动脚 IO3、IO45、IO46 不接，IO0 只接 BOOT 键和上拉；IO19、IO20 只经 22 Ω 到 USB；TXD0、RXD0 不接。
  3. 功放关断脚 AMP_SD 所在的 GPIO：乐鑫手册 Table 2-2 上电时没有高电平毛刺、Table 2-1 复位时和复位后不带内部上拉（从摘录解析，同第 6 级的读法）；
     AMP_SD 这根网络上除了模组和串联电阻 R26，没有别的器件（没有外加上拉）。理由：上电那一下功放不能被打开（爆音）。
  4. 麦克风：时钟、数据用乐鑫 ESP32-S3-EYE 的 IO41、IO2，各串一颗 33 Ω（S3-EYE 的 R21、R25；Syntiant Figure 5 的 Rterm），
     数据线在 ESP32 一侧有一颗 100 kΩ 下拉（S3-EYE 的 R28）。电阻靠哪一头由 PCB 阶段的检查判。
  5. 电池电压 BAT_ADC 接在 ADC1 的脚上（IO1～IO10；用 Wi-Fi 时 ADC2 不能用——乐鑫 ESP-IDF 文档的说法，没摘，写进 unverified）。
二、电源树（连接）
  6. J1 的 VBUS 只接 BQ24074 的 IN 和它的输入电容；BQ24074 的 OUT（10、11）= SYS；BAT（2、3）= BAT = J3 第 1 脚；J3 第 2 脚 = BAT_N。
  7. SYS 接 TPS63020 的 VIN（10、11）、功放 VDD（7、8）；TPS63020 的 VOUT（4、5）= 3V3；模组、麦克风、两颗摄像头稳压芯片的输入和 CE 都接 3V3。
  8. VBUS、SYS、BAT、BAT_N、3V3、GND 是 6 个不同的网络，没有两脚器件直接跨在 VBUS 和 SYS / BAT / 3V3 之间。
三、充电芯片 BQ24074（TI SLUS810N）
  9. EN2 接地、EN1 接 SYS：Table 7-2「EN2 0, EN1 1 → 500 mA. USB500 mode」。EN1 的高电平 SYS ≥ VIH 1.4 V、≤ 绝对最大 7 V。CE 接地（充电打开）。
 10. ISET 一颗电阻到地，阻值在 590～8900 Ω（8.3）；快充电流 = KISET / RISET，KISET 797～975 AΩ、电阻 ±1%，最大值 ≤ 0.5 A（我定的：按 1000 mAh 以上的电池不超过 0.5C）、最小值 ≥ 0.1 A（快充电流范围下限）。
 11. ILIM 一颗电阻到地，1100～8000 Ω（8.3；Table 7-1「Leaving ILIM unconnected disables all charging」）。
 12. TS 一颗 10 kΩ ±1% 到地（10.2.2.3）；TS 电压 = INTC 72～78 µA × 电阻，在 VHOT 最大 0.33 V 和 VCOLD 最小 2.0 V 之间。
 13. TMR、ITERM 不接（Table 7-1：不接 = 默认定时器、默认 10% 截止电流）；PGOOD 不接。VSS 和散热焊盘接地。
 14. CHG 灯：一颗电阻从 OUT（SYS）到灯的正极、灯的负极接 CHG（10.2.2.4「1.5-kΩ resistor in series with a LED between OUT and CHG」）；
     灯电流按压降 0 V 算的上限 ≤ 5 mA（手册 VOL 给的测试电流；绝对最大灌电流 15 mA）。
 15. 电容：IN 上 1～10 µF（Table 7-1「1 μF to 10 μF」）；BAT 上 4.7～47 µF；SYS 上全部电容合计 4.7～47 µF（Table 7-1 对 OUT 的要求，
     这块板 SYS 上还挂着 TPS63020 和功放的输入电容，一起算，我定的读法）。
 16. 发热：(VBUS 最大 5.25 V − VO(REG) 最小 4.3 V) × 输入限流最大 0.5 A + (VO(REG) 最大 4.5 V − VLOWV 最小 2.9 V) × 快充电流最大值；
     结温 = 40 °C（我定的环境温度）+ 功耗 × RθJA 44.5 °C/W ≤ TJ(REG) 125 °C。5.25 V 是 USB 2.0 规范的 VBUS 上限，不是 TI 的数（没摘）。
四、电池保护（迪浦 DW01A 第 3 页典型电路 + 富芯森美 FS8205A）
 17. BAT_N 接 J3 第 2 脚、DW01A 的 GND（6）、FS8205A 的 S1（1）；S2（3）接 GND；D1/D2（2、5）同一个网络、不接别的；
     OD（1）→ G1（6）、OC（3）→ G2（4）；VCC（5）经一颗 100 Ω（± 50%，我定的）从 BAT 来，VCC 到 BAT_N 一颗 100 nF；VM（2）经一颗 1 kΩ 接 GND；TD（4）不接。
 18. 过充门限 VOC 最小 4.25 V 高于 BQ24074 充电电压最大 4.23 V（两颗不打架）。
五、升降压 TPS63020（TI SLVS916I）
 19. VINA（1）单独一个网络，不接 SYS（Rev G 起 Figure 7 去掉了 VINA 到 VIN 的连线），上面只有一颗 ≤ 0.22 µF 的电容到地（8.2.2.5）；
     PS/SYNC（13）接 VINA（高电平 = 关掉省电模式，同 Figure 7）；GND（2）、PGND（15）接地；PG（14）不接（Pin Functions「can be left open」）。
 20. EN（12）接拨动开关 SW3 的公共端（第 2 脚）、一颗 47～470 kΩ（我定的）下拉到地；SW3 第 3 脚接 SYS、第 1 脚接 GND、第 4 脚（外壳）接 GND。
 21. 反馈：一颗电阻 VOUT→FB、一颗 FB→GND，下面那颗在 150～250 kΩ（8.2.3「in the range of 200 kΩ」，范围我定的）；
     VOUT = VFB（495～505 mV）×（1 + 上 / 下），电阻 ±1%，最坏范围要落在模组的 3.0～3.6 V 里。
 22. 电感：接在 L1、L2 之间，1.5 µH（Table 1 的组合）；饱和电流（长江微电 7.70 A）不小于 TPS63020 开关限流最大值 4.5 A，
     也不小于 TI 式 2 算出的峰值电流 × 1.2（8.2.2.2「saturation current 20% higher」）。
 23. 3V3 上 22 µF 的电容合计 ≥ 3 颗（8.2.2.3「three times 22 µF」）；SYS 上 10 µF 的电容至少 2 颗是给 TPS63020 的（Figure 7 C1 2×10 µF，靠不靠近由 PCB 阶段判）。
六、摄像头三路电（照乐鑫 ESP32-S3-EYE 从 3V3 取；判据同第 5 级 camera-wiring-check 的 5～8、13、14 条，只是输入从 VBUS 换成 3V3）
 24. U3 ME6211C28 出 CAM_DOVDD、U4 ME6211C15 出 CAM_DVDD，各至少一颗 ≥ 4.7 µF；CAM_AVDD 由 DOVDD 经一颗 1～10 Ω 得到、上面 ≥ 4.7 µF。
 25. 压差：3V3 最小值 − 2.8 V × 1.02 ≥ ME6211 手册 VDIF1 110 mV（IOUT = 100 mA，U3 的负载小于它）。
 26. 功耗：U3 (3V3 最大 − DOVDD 最小) × (40 + 15 mA + RESET 上拉)、U4 (3V3 最大 − 1.47 V) × 60 mA，各 ≤ 250 mW（ME6211 手册 Ver07 SOT-23）。
七、麦克风 SPH0655LM4H-1（Syntiant Rev E-1）
 27. VDD 接 3V3（1.65～3.6 V，3V3 最大值不超过 3.6 V）；GND、SELECT 接地（Table 7：SELECT 接地 = Mic (Low)；不悬空）。
 28. 3V3 上有一颗 100 nF 的 C0G 电容专门给麦克风（第 5 页 NOTES「Capacitors near the microphone should not contain Class 2 dielectrics」；
     介质从器件名读：风华 1206CG… 的 CG = C0G，见 fenghua 摘录）。它是不是离麦克风最近、5 mm 内有没有 Class 2 电容由 PCB 阶段判。
八、功放 MAX98357A（ADI 19-6779 Rev 16，第 4 级的摘录）
 29. VDD 接 SYS：SYS 最小值 ≥ 2.5 V、最大值 ≤ 5.5 V；SYS 上至少一颗 10 µF 和一颗 100 nF（Power-Supply Input「Bypass VDD with a 0.1µF and 10µF capacitor」）。
 30. GAIN_SLOT 接 VDD（SYS）= 6 dB（Table 8）。三只 GND 和散热焊盘接地，四只 N.C. 不接。
 31. SD_MODE 经一颗 1.5～3.3 kΩ（ADI「~2kΩ」，范围我定的）接 AMP_SD：电池放低时 SYS 会低于 3.3 V，SD_MODE 不能直接接 3.3 V 的脚（绝对最大 VDD + 0.3 V）；
     GPIO 输出高电平最小 0.8 × 3.3 V（乐鑫 Table 5-4，第 6 级用过）经电阻和内部下拉最小 92 kΩ 分压后 > B2 门限最大 1.5 V（= 左声道）。
 32. OUTP、OUTN 只接 J4 的第 1、2 脚，J4 不接别的。DIN、BCLK、LRCLK 直接接 GPIO（这三只脚绝对最大 6 V，和 VDD 无关）。
九、电池电压分压
 33. BAT → 电阻 → BAT_ADC → 电阻 → GND，BAT_ADC 对地一颗电容；电池 4.2 V、电阻 ±1% 时 BAT_ADC 最大值 < 3V3 最小值（我定的）；分压的漏电流 ≤ 10 µA（我定的）。
十、最坏电流预算（射频峰值 + 摄像头 + 功放峰值同时出现；电池 3.0、3.3、3.7、4.2 V 各算一遍取最坏）
     3V3 负载：模组 0.5 A（乐鑫硬件设计指南「不小于 500 mA」，第 2 级摘录）；摄像头 IDDA-A 40 mA + IDDA-IO 15 mA + IDDA-D 60 mA（OV2640 Table 6，第 5 级摘录）；
     麦克风 4 mA（手册只给 1.8 V 时 4.8 MHz 最大 2.0 mA，按电压比例放大，推断）；灯、上下拉电阻按 3V3 最大值、压降 0 V 算上限。
     TPS63020 效率取 0.85（TI Figure 11 看图约 0.89～0.90，取低，我定的）。功放：满幅 2.1 dBV（Table 8 上面那段）+ 增益最大 6.6 dB 的峰值电压，
     被 SYS 削顶，8 Ω 喇叭（我定的设计值），效率 0.85（ADI 1 W 8 Ω 时 92%，取低），静态 3.35 mA。BQ24074 和 DW01A 自己 0.1 mA。
     电池到 SYS 的路上：FS8205A 两颗 × 32 mΩ（VGS 2.5 V 最大值）+ BQ24074 VDO(BAT-OUT) 100 mV @ 1 A = 100 mΩ + JST 两脚 × 20 mΩ（我取的接触电阻）。
 34. DW01A 过流起跳最小值 VEDI 130 mV / (2 × 32 mΩ) ≥ 1.2 × 最坏电池电流（1.2 是我定的余量）。
 35. 电池电流 × 100 mΩ < BQ24074 补电短路判定 VO(SC2) 最小 200 mV；电池电流 ≤ BQ24074 放电 4.5 A（8.3）、≤ JST 额定 2 A、≤ FS8205A 6 A，FS8205A 功耗 ≤ 1.5 W。
 36. TPS63020：SYS 最小值 ≥ 2.5 V（Features「Output current for VIN > 2.5 V, VOUT = 3.3 V: 2 A」）、3V3 电流 ≤ 2 A；
     TI 式 2 的峰值电流（f 取最小 2.2 MHz、电感取 −20%）≤ 开关限流最小值 3.5 A；结温 40 °C + 损耗 × RθJA 41.8 °C/W ≤ 125 °C。
 37. 3V3 在电池 3.0 V 时仍在 3.0～3.6 V：TPS63020 的输出只由反馈电阻定，这里核输入（SYS 最坏值）不低于 TI 能出 2 A 的 2.5 V。
 38. 只插 USB、不接电池：要的电流和 USB500 的 500 mA 比一下，只打印（已知会掉电，README 写明），不判。
十一、和 PCB 阶段检查用的电流对一下
 39. board.json 里 see-speak-layout 检查用来算线宽的每根网络的电流，不小于这里算出来的（BAT、BAT_N 用电池最坏电流，SYS 用同一个值，
     TPS_L1、TPS_L2 用峰值电流，3V3 用 3V3 总电流，VBUS 用 0.5 A，SPK_P、SPK_N 用功放峰值输出电流）。"""
import json
import math
import re
import sys

NETLIST, ESP, README, BOARD = sys.argv[1:5]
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

# 器件名里看不出耐压、介质的电容，按立创商城的料号说明登记（12-06 查的，原始返回在本机 _raw/stock-1206/）；风华 1206CG104J500NT 的介质从型号读（fenghua 摘录）
CAPS = {"CL21A106KAYNNNE_C15850": (10e-6, 25, "X5R"), "CL21A106KAYNNNE": (10e-6, 25, "X5R"), "CL21A226MAQNNNE": (22e-6, 25, "X5R"),
        "CL21B104KBCNNNC": (100e-9, 50, "X7R"), "CL21B105KBFNNNE": (1e-6, 50, "X7R"), "CL21A475KAQNNNE": (4.7e-6, 25, "X5R")}
FH = re.compile(r"^(\d{4})(CG|X|B|BS|BT|DS|DT)(\d)(\d)(\d)([A-Z])(\d{3})[A-Z]T$")
FH_DIE = {"CG": "C0G", "X": "X5R", "B": "X7R"}


def res_of(ref):
    """厚声（UniOhm）贴片电阻的型号编码：0805W8 + 精度（F 1%、J 5%）+ 4 位阻值码 + T5E。阻值码前 3 位是有效数字，
    第 4 位是 10 的几次方：数字 n = 10^n，J = 10^-1（0805W8F1002T5E = 100 × 10² = 10 kΩ；0805W8F330JT5E = 330 × 0.1 = 33 Ω；
    0805W8J047JT5E = 047 × 0.1 = 4.7 Ω，第 5 级 camera-wiring-check 也是按 4.7 Ω 登记的）。"""
    dev = parts[ref]["device"]
    m = re.match(r"0805W8([FJ])(\d{3})([0-9J])T5E", dev)
    if not m:
        return None
    e = -1 if m.group(3) == "J" else int(m.group(3))
    return int(m.group(2)) * 10 ** e


def cap_of(ref):
    dev = parts[ref]["device"]
    if dev in CAPS:
        return CAPS[dev]
    m = FH.match(dev)
    if m:   # 风华型号表示法：容量 头两位有效数字 + 第三位是 0 的个数（pF）；额定电压同样的写法（500 = 50 × 10^0 V）
        return (int(m.group(3) + m.group(4)) * 10 ** int(m.group(5)) * 1e-12, int(m.group(7)[:2]) * 10 ** int(m.group(7)[2]), FH_DIE.get(m.group(2), m.group(2)))
    return (None, None, None)


def pin_net(ref, num):
    return parts[ref]["pins"][str(num)]["net"]


def two_pin(kind, a, b):
    return [r for r, c in parts.items() if r.startswith(kind) and len(c["pins"]) == 2 and sorted(q["net"] for q in c["pins"].values()) == sorted([a, b])]


def refs_on(net):
    return sorted({r for r, _, _ in by_net.get(net, [])})


def expect(ref, pinmap, label):
    if ref not in parts:
        P(f"网表里没有 {ref}（{label}）")
        return
    bad = [f"{n} 应接 {want or '（不接）'}、读回 {pin_net(ref, n) or '（不接）'}" for n, want in pinmap.items() if pin_net(ref, n) != want]
    if bad:
        P(f"{ref}（{label}）：" + "；".join(bad))
    else:
        F(f"{ref}（{label}）每只脚的网络和设计一致（{len(pinmap)} 只）")


def need(cond, ok, bad):
    (F if cond else P)(ok if cond else bad)


# ======== 一、GPIO 表 ========
md = open(README, encoding="utf-8").read()
sec = md[md.index("## 1. GPIO 表"):md.index("## 2.")]
table, nc_gpio = {}, []
for line in sec.split("\n"):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) < 4 or cells[0] in ("功能", "---") or set(cells[0]) <= set("-"):
        continue
    gp = [m.group(1) or m.group(0) for m in re.finditer(r"IO\d+(?:（(TXD0|RXD0)）)?", cells[2])]
    if cells[1] in ("—", "-"):
        nc_gpio += gp
        continue
    names = [t.strip() for t in cells[1].split("/")]
    pre = re.match(r"^([A-Z]+_)", names[0])
    names = [n if "_" in n or n.startswith("IO") or not pre else pre.group(1) + n for n in names]
    if len(names) != len(gp):
        P(f"README GPIO 表这一行网络和 GPIO 个数对不上：{cells[1]} | {cells[2]}")
        continue
    for n, g in zip(names, gp):
        table[n] = g
WANT_SIG, WANT_NC = 27, 9   # 写表时数好的：27 个网络（摄像头 16、电池 1、麦克风 2、功放 4、用户灯 1、IO0、IO19、IO20），9 只不接的脚（IO47、IO3、IO45、IO46、TXD0、RXD0、IO35、IO36、IO37）
F(f"README GPIO 表解析出 {len(table)} 个网络、{len(nc_gpio)} 只不接的脚：{table}；不接 {nc_gpio}")
if len(table) != WANT_SIG or len(nc_gpio) != WANT_NC:
    P(f"README GPIO 表应解析出 {WANT_SIG} 个网络、{WANT_NC} 只不接的脚，实际 {len(table)}、{len(nc_gpio)}：表被改了或解析有问题")
u2 = {q["name"]: q["net"] for q in parts["U2"]["pins"].values()}
for net, g in table.items():
    on = [name for ref, n, name in by_net.get(net, []) if ref == "U2"]
    if on != [g]:
        P(f"GPIO 表：{net} 应该只接模组的 {g}，网表里接的是 {on or '（没接模组）'}")
bad_nc = [f"{g}（接了 {u2.get(g)}）" for g in nc_gpio if u2.get(g, "?") != ""]
need(not bad_nc, f"GPIO 表里写「—」的 {len(nc_gpio)} 只脚在网表里都不接", "GPIO 表里写不接的脚接了网络：" + "、".join(bad_nc))
for g in ("IO35", "IO36", "IO37", "IO3", "IO45", "IO46", "TXD0", "RXD0"):
    if u2.get(g):
        P(f"{g} 不许接，网表里接了 {u2[g]}")
need(sorted(refs_on("IO0")) == ["R6", "SW2", "U2"], "IO0 只接 BOOT 键 SW2 和上拉 R6", f"IO0 上的器件 {refs_on('IO0')}，应该只有 U2、SW2、R6")
need(refs_on("IO19") == ["R3", "U2"] and refs_on("IO20") == ["R4", "U2"], "IO19、IO20 只经 R3、R4 到 USB", f"IO19 上 {refs_on('IO19')}、IO20 上 {refs_on('IO20')}")
# 上电毛刺、复位上下拉（读法同第 6 级 motor-wiring-check.py）
etxt = open(ESP, encoding="utf-8").read()
alias = {"U0TXD": "TXD0", "U0RXD": "RXD0", "MTCK": "IO39", "MTDO": "IO40", "MTDI": "IO41", "MTMS": "IO42", "SPICLK_P": "IO47", "SPICLK_N": "IO48"}
pulled = {}
t21 = etxt[etxt.index("===== Table 2-1 Pin Overview"):etxt.index("===== Table 2-1 脚注")]
for line in t21.split("\n"):
    m = re.match(r"^\s*\d+\s+(GPIO\d+|U0TXD|U0RXD|MTCK|MTDO|MTDI|MTMS|SPICLK_[PN])\s+IO\s+\S+\s*(.*)$", line)
    if m:
        name = alias.get(m.group(1), m.group(1).replace("GPIO", "IO"))
        if "WPU" in m.group(2) or "IE 7" in m.group(2):
            pulled[name] = "复位时带内部上拉" + ("（看 eFuse）" if "IE 7" in m.group(2) else "")
high, cur = {}, None
for line in etxt[etxt.index("Table 2-2. Power-Up Glitches"):].split("\n"):
    m = re.search(r"\b(GPIO\d+)\b", line)
    if m:
        cur = m.group(1).replace("GPIO", "IO")
    if "High-level glitch" in line and cur:
        high[cur] = "上电时有高电平毛刺"
    if line.strip().startswith("1 Low-level glitch"):
        break
F(f"从乐鑫摘录解析：复位时带上拉的脚 {sorted(pulled)}；上电有高电平毛刺的脚 {sorted(high)}")
if not high or not pulled:
    P("乐鑫摘录没解析出上拉表或毛刺表，读法有问题")
g_sd = table.get("AMP_SD")
if g_sd in high or g_sd in pulled:
    P(f"AMP_SD 用的 {g_sd}：{high.get(g_sd) or pulled.get(g_sd)}，上电时可能把功放打开")
else:
    F(f"AMP_SD 用的 {g_sd}：Table 2-2 没有高电平毛刺、Table 2-1 复位时不带上拉")
need(refs_on("AMP_SD") == ["R26", "U2"], "AMP_SD 网络上只有模组和 R26，没有外加上拉", f"AMP_SD 网络上的器件 {refs_on('AMP_SD')}，应该只有 U2、R26")
# 麦克风脚
need(table.get("MIC_CLK") == "IO41" and table.get("MIC_DATA") == "IO2", "麦克风时钟 IO41、数据 IO2，同乐鑫 ESP32-S3-EYE",
     f"麦克风时钟 {table.get('MIC_CLK')}、数据 {table.get('MIC_DATA')}，和乐鑫 S3-EYE（IO41、IO2）不一样")
rc = two_pin("R", "MIC_CLK", "MIC_CLK_M")
rd = two_pin("R", "MIC_DATA", "MIC_DATA_M")
rpd = two_pin("R", "MIC_DATA", "GND")
need(len(rc) == 1 and res_of(rc[0]) == 33 and len(rd) == 1 and res_of(rd[0]) == 33,
     f"麦克风时钟、数据各串一颗 33 Ω（{rc}、{rd}）", f"麦克风时钟、数据的串联电阻 {rc}、{rd} 不是各一颗 33 Ω")
need(len(rpd) == 1 and res_of(rpd[0]) == 100e3, f"MIC_DATA 在 ESP32 一侧一颗 100 kΩ 下拉（{rpd}，同 S3-EYE R28）", f"MIC_DATA 的下拉 {rpd} 不是一颗 100 kΩ")
need(refs_on("MIC_CLK_M") == sorted([rc[0] if rc else "?", "U9"]) and refs_on("MIC_DATA_M") == sorted([rd[0] if rd else "?", "U9"]),
     "麦克风一侧的 MIC_CLK_M、MIC_DATA_M 只连电阻和麦克风", f"MIC_CLK_M 上 {refs_on('MIC_CLK_M')}、MIC_DATA_M 上 {refs_on('MIC_DATA_M')}")
adc = table.get("BAT_ADC", "")
need(adc.startswith("IO") and 1 <= int(adc[2:] or 0) <= 10, f"BAT_ADC 在 {adc}（ADC1）", f"BAT_ADC 在 {adc}，不是 ADC1 的脚（IO1～IO10）")

# ======== 二、电源树 ========
need(refs_on("VBUS") == ["C1", "J1", "U5"] and [n for r, n, _ in by_net["VBUS"] if r == "U5"] == ["13"],
     "VBUS 只接 J1、C1 和 BQ24074 的 IN（13）", f"VBUS 上的器件 {refs_on('VBUS')}，应该只有 J1、C1、U5.13")
for net in ("VBUS", "SYS", "BAT", "BAT_N", "3V3", "GND"):
    if net not in by_net:
        P(f"网表里没有 {net} 这个网络")
for a, b in (("VBUS", "SYS"), ("VBUS", "BAT"), ("VBUS", "3V3"), ("SYS", "3V3"), ("BAT", "SYS"), ("BAT_N", "GND")):
    x = two_pin("", a, b)
    if x:
        P(f"{x} 直接跨在 {a} 和 {b} 之间")
expect("J3", {"1": "BAT", "2": "BAT_N"}, "电池插座：第 1 脚正极")
for ref, pins, label in (("U7", {"10": "SYS", "11": "SYS", "4": "3V3", "5": "3V3"}, "升降压的输入、输出"),
                         ("U8", {"7": "SYS", "8": "SYS"}, "功放 VDD"), ("U2", {"2": "3V3"}, "模组 3V3"), ("U9", {"5": "3V3"}, "麦克风 VDD")):
    expect(ref, pins, label)

# ======== 三、BQ24074 ========
expect("U5", {"1": "BQ_TS", "2": "BAT", "3": "BAT", "4": "GND", "5": "GND", "6": "SYS", "7": "", "8": "GND", "9": "BQ_CHG",
              "10": "SYS", "11": "SYS", "12": "BQ_ILIM", "13": "VBUS", "14": "", "15": "", "16": "BQ_ISET", "17": "GND"}, "BQ24074")
SYS_REG = (4.3, 4.5)      # VO(REG) BQ24074 4.3 / 4.4 / 4.5 V
need(SYS_REG[1] <= 7 and 1.4 <= SYS_REG[0], f"EN1 接 SYS：插 USB 时 {SYS_REG[0]}～{SYS_REG[1]} V，高于 VIH 1.4 V、低于绝对最大 7 V；EN2 接地 → USB500",
     "EN1 的电平不对")


def one_res(net, other="GND"):
    r = two_pin("R", net, other)
    return (r[0], res_of(r[0])) if len(r) == 1 and res_of(r[0]) else (None, None)


ri, Rset = one_res("BQ_ISET")
if not ri:
    P("ISET 应该正好一颗电阻到地")
    ICHG = (0.0, 0.5)
else:
    ICHG = (797 / (Rset * 1.01), 975 / (Rset * 0.99))
    need(590 <= Rset <= 8900 and ICHG[1] <= 0.5 and ICHG[0] >= 0.1,
         f"ISET {ri} {Rset:g} Ω：快充电流 {ICHG[0]:.3f}～{ICHG[1]:.3f} A（KISET 797～975 AΩ、电阻 ±1%）",
         f"ISET {ri} {Rset:g} Ω：快充电流 {ICHG[0]:.3f}～{ICHG[1]:.3f} A，超出 0.1～0.5 A 或电阻超出 590～8900 Ω")
rl, Rlim = one_res("BQ_ILIM")
need(rl and 1100 <= Rlim <= 8000, f"ILIM {rl} {Rlim} Ω（在 1100～8000 Ω；USB500 模式下用不上，但不能悬空）", f"ILIM 的电阻 {rl} {Rlim} 不在 1100～8000 Ω")
rt, Rts = one_res("BQ_TS")
if rt:
    vts = (72e-6 * Rts * 0.99, 78e-6 * Rts * 1.01)
    need(Rts == 10e3 and vts[0] > 0.33 and vts[1] < 2.0, f"TS {rt} 10 kΩ：TS 电压 {vts[0]:.3f}～{vts[1]:.3f} V，在 VHOT 0.33 V 和 VCOLD 2.0 V 之间（充电时不看电池温度）",
         f"TS {rt} {Rts} Ω：电压 {vts[0]:.3f}～{vts[1]:.3f} V 不在 0.33～2.0 V 或不是 10 kΩ")
else:
    P("TS 应该正好一颗电阻到地")
led = [r for r, c in parts.items() if r.startswith("LED") and pin_net(r, 2) == "BQ_CHG"]
rled = [r for r in two_pin("R", "SYS", "LED1_A")]
if len(led) == 1 and pin_net(led[0], 1) == "LED1_A" and len(rled) == 1:
    i_led = SYS_REG[1] / (res_of(rled[0]) * 0.99)
    need(i_led <= 5e-3, f"CHG 灯 {led[0]} 经 {rled[0]} {res_of(rled[0]):g} Ω 接 SYS，灯电流上限（压降按 0 V）{i_led * 1e3:.2f} mA ≤ 5 mA",
         f"CHG 灯电流上限 {i_led * 1e3:.2f} mA 超过 5 mA")
else:
    P(f"CHG 灯接法不对：灯 {led}、电阻 {rled}")
cap_sum = {}
for net in ("VBUS", "BAT", "SYS", "3V3", "TPS_VINA", "CAM_DOVDD", "CAM_AVDD", "CAM_DVDD"):
    cs = [(r, cap_of(r)[0]) for r in two_pin("C", net, "GND")]
    if any(v is None for _, v in cs):
        P(f"{net} 上有电容的容值从器件名读不出来：{cs}")
    cap_sum[net] = (sum(v or 0 for _, v in cs), cs)
F("各网络对地电容：" + "；".join(f"{n} {v * 1e6:.2f} µF {[r for r, _ in cs]}" for n, (v, cs) in cap_sum.items()))
need(1e-6 <= cap_sum["VBUS"][0] <= 10e-6 + 1e-12, "IN（VBUS）电容在 1～10 µF", f"IN（VBUS）电容合计 {cap_sum['VBUS'][0] * 1e6:.2f} µF 不在 1～10 µF")
need(4.7e-6 <= cap_sum["BAT"][0] <= 47e-6, "BAT 电容在 4.7～47 µF", f"BAT 电容合计 {cap_sum['BAT'][0] * 1e6:.2f} µF 不在 4.7～47 µF")
need(4.7e-6 <= cap_sum["SYS"][0] <= 47e-6, "SYS（BQ24074 OUT）上全部电容合计在 4.7～47 µF", f"SYS 电容合计 {cap_sum['SYS'][0] * 1e6:.2f} µF 不在 4.7～47 µF")
P_BQ = (5.25 - SYS_REG[0]) * 0.5 + (SYS_REG[1] - 2.9) * ICHG[1]
TJ_BQ = 40 + P_BQ * 44.5
need(TJ_BQ <= 125, f"BQ24074 最坏功耗 {P_BQ:.3f} W，结温 {TJ_BQ:.1f} °C ≤ 125 °C（RθJA 44.5 是 JEDEC 板的数，两层小板会更热）",
     f"BQ24074 最坏功耗 {P_BQ:.3f} W，结温 {TJ_BQ:.1f} °C 超过 125 °C")

# ======== 四、电池保护 ========
expect("U6", {"1": "DW_OD", "2": "DW_VM", "3": "DW_OC", "4": "", "5": "DW_VCC", "6": "BAT_N"}, "DW01A")
expect("Q1", {"1": "BAT_N", "2": "PROT_D", "3": "GND", "4": "DW_OC", "5": "PROT_D", "6": "DW_OD"}, "FS8205A")
need(refs_on("PROT_D") == ["Q1"], "两颗管子共用的漏极 PROT_D 不接别的", f"PROT_D 上还接了 {refs_on('PROT_D')}")
need(refs_on("BAT_N") == ["C15", "J3", "Q1", "U6"], "BAT_N 只接 J3、DW01A、FS8205A 的 S1 和 DW01A 的 VCC 电容", f"BAT_N 上的器件 {refs_on('BAT_N')}")
r19, R19 = one_res("BAT", "DW_VCC")
c15 = two_pin("C", "DW_VCC", "BAT_N")
r20, R20 = one_res("DW_VM", "GND")
need(r19 and 50 <= R19 <= 150 and len(c15) == 1 and abs((cap_of(c15[0])[0] or 0) - 100e-9) < 1e-12 and r20 and R20 == 1000,
     f"DW01A 外围照典型电路：VCC 经 {r19} {R19:g} Ω 从 BAT 来、{c15} 100 nF 到 BAT_N；VM 经 {r20} 1 kΩ 到 GND",
     f"DW01A 外围不对：VCC 电阻 {r19} {R19}、VCC 电容 {c15}、VM 电阻 {r20} {R20}")
need(4.25 > 4.23, "过充门限 VOC 最小 4.25 V 高于 BQ24074 充电电压最大 4.23 V", "过充门限和充电电压打架")

# ======== 五、TPS63020 ========
expect("U7", {"1": "TPS_VINA", "2": "GND", "3": "TPS_FB", "6": "TPS_L2", "7": "TPS_L2", "8": "TPS_L1", "9": "TPS_L1",
              "12": "TPS_EN", "13": "TPS_VINA", "14": "", "15": "GND"}, "TPS63020 其余的脚")
vina_c = two_pin("C", "TPS_VINA", "GND")
need(refs_on("TPS_VINA") == sorted(["U7"] + vina_c) and len(vina_c) == 1 and (cap_of(vina_c[0])[0] or 1) <= 0.22e-6,
     f"VINA 单独一个网络、不接 SYS，只有 {vina_c} {(cap_of(vina_c[0])[0] or 0) * 1e9 if vina_c else 0:.0f} nF 到地（≤ 0.22 µF）；PS/SYNC 接 VINA",
     f"VINA 网络上的器件 {refs_on('TPS_VINA')}，应只有 U7 和一颗 ≤ 0.22 µF 的电容")
expect("SW3", {"1": "GND", "2": "TPS_EN", "3": "SYS", "4": "GND"}, "拨动开关")
ren, Ren = one_res("TPS_EN")
need(ren and 47e3 <= Ren <= 470e3 and refs_on("TPS_EN") == sorted(["SW3", "U7", ren]), f"EN 一颗 {ren} {Ren:g} Ω 下拉；只有开关拨到 SYS 那头才打开",
     f"EN 的下拉 {ren} {Ren} 不对，或 EN 上还有别的器件 {refs_on('TPS_EN')}")
rtop, Rt = one_res("3V3", "TPS_FB")
rbot, Rb = one_res("TPS_FB")
if rtop and rbot:
    VO = (0.495 * (1 + Rt * 0.99 / (Rb * 1.01)), 0.505 * (1 + Rt * 1.01 / (Rb * 0.99)))
    need(150e3 <= Rb <= 250e3 and VO[0] >= 3.0 and VO[1] <= 3.6, f"反馈 {rtop} {Rt:g} / {rbot} {Rb:g} Ω：3V3 = {VO[0]:.3f}～{VO[1]:.3f} V（在 3.0～3.6 V）",
         f"反馈 {rtop} {Rt} / {rbot} {Rb}：3V3 = {VO[0]:.3f}～{VO[1]:.3f} V，或下电阻不在 150～250 kΩ")
else:
    P("反馈电阻没找到（3V3→FB、FB→GND 各一颗）")
    VO = (3.3, 3.3)
ind = [r for r, c in parts.items() if r.startswith("L") and sorted(q["net"] for q in c["pins"].values()) == ["TPS_L1", "TPS_L2"]]
L_NOM, L_ISAT = 1.5e-6, 7.70    # 长江微电 FHD4020S-1R5MT：1.5 µH ±20%、Isat 7.70 A（摘录第 6 页）
need(len(ind) == 1 and parts[ind[0]]["device"] == "FHD4020S-1R5MT", f"电感 {ind} FHD4020S-1R5MT 接在 L1、L2 之间（1.5 µH）", f"L1、L2 之间的电感 {ind} 不对")
n22 = [r for r in two_pin("C", "3V3", "GND") if cap_of(r)[0] == 22e-6]
need(len(n22) >= 3, f"3V3 上 22 µF {len(n22)} 颗（{n22}）≥ 3", f"3V3 上 22 µF 只有 {len(n22)} 颗")
n10 = [r for r in two_pin("C", "SYS", "GND") if cap_of(r)[0] == 10e-6]
need(len(n10) >= 3, f"SYS 上 10 µF {len(n10)} 颗（{n10}；BQ24074 OUT 一颗、TPS63020 输入两颗、功放一颗由 PCB 阶段按距离分）", f"SYS 上 10 µF 只有 {len(n10)} 颗")

# ======== 六、摄像头三路电 ========
for u, out, nom in (("U3", "CAM_DOVDD", 2.8), ("U4", "CAM_DVDD", 1.5)):
    expect(u, {"1": "3V3", "2": "GND", "3": "3V3", "4": "", "5": out}, f"ME6211（{nom} V）从 3V3 取")
    want = {"U3": "ME6211C28M5G-N", "U4": "ME6211C15M5G-N"}[u]
    if parts[u]["device"] != want:
        P(f"{u} 应该是 {want}，读回 {parts[u]['device']}")
r9, R9 = one_res("CAM_DOVDD", "CAM_AVDD")
need(r9 and 1 <= R9 <= 10, f"AVDD 由 DOVDD 经 {r9} {R9} Ω 得到", f"DOVDD→AVDD 的电阻 {r9} {R9} 不在 1～10 Ω")
for net in ("CAM_DOVDD", "CAM_AVDD", "CAM_DVDD"):
    big = [r for r, v in cap_sum[net][1] if (v or 0) >= 4.7e-6]
    need(big, f"{net} 上有 ≥ 4.7 µF 的电容 {big}", f"{net} 上没有 ≥ 4.7 µF 的电容")
I_DOVDD = 0.040 + 0.015 + 2.8 * 1.02 / 10e3
need(VO[0] - 2.8 * 1.02 >= 0.110, f"U3 压差：3V3 最小 {VO[0]:.3f} − DOVDD 最大 {2.8 * 1.02:.3f} = {VO[0] - 2.856:.3f} V ≥ 110 mV",
     f"U3 压差只有 {VO[0] - 2.856:.3f} V，小于 110 mV")
P_U3, P_U4 = (VO[1] - 2.8 * 0.98) * I_DOVDD, (VO[1] - 1.5 * 0.98) * 0.060
need(P_U3 <= 0.25 and P_U4 <= 0.25, f"U3 功耗 {P_U3 * 1e3:.1f} mW、U4 功耗 {P_U4 * 1e3:.1f} mW，都 ≤ 250 mW", f"U3 {P_U3 * 1e3:.1f} mW、U4 {P_U4 * 1e3:.1f} mW，超过 250 mW")

# ======== 七、麦克风 ========
expect("U9", {"1": "MIC_DATA_M", "2": "GND", "3": "GND", "4": "MIC_CLK_M", "5": "3V3"}, "麦克风：SELECT 接地 = Mic (Low)")
need(VO[1] <= 3.6, f"麦克风 VDD = 3V3 最大 {VO[1]:.3f} V ≤ 3.6 V", f"3V3 最大 {VO[1]:.3f} V 超过麦克风的 3.6 V")
c0g = [r for r, v in cap_sum["3V3"][1] if cap_of(r)[2] == "C0G" and abs((v or 0) - 100e-9) < 1e-12]
need(len(c0g) == 1, f"3V3 上有一颗 100 nF C0G（{c0g}，器件名 {parts[c0g[0]]['device'] if c0g else ''} 的 CG = C0G）专门给麦克风", f"3V3 上 100 nF C0G 的电容 {c0g}，应该正好一颗")

# ======== 八、功放 ========
expect("U8", {"1": "AMP_DIN", "2": "SYS", "3": "GND", "4": "AMP_SDMODE", "5": "", "6": "", "9": "SPK_P", "10": "SPK_N", "11": "GND", "12": "",
              "13": "", "14": "AMP_LRCLK", "15": "GND", "16": "AMP_BCLK", "17": "GND"}, "MAX98357A")
caps_sys = [(r, cap_of(r)[0]) for r in two_pin("C", "SYS", "GND")]
need(any(v == 10e-6 for _, v in caps_sys) and any(v == 100e-9 for _, v in caps_sys), "SYS 上有 10 µF 和 100 nF 给功放", "SYS 上缺 10 µF 或 100 nF")
rsd = two_pin("R", "AMP_SD", "AMP_SDMODE")
if len(rsd) == 1 and res_of(rsd[0]):
    Rsd = res_of(rsd[0])
    v_sd = 0.8 * 3.3 * 92e3 / (92e3 + Rsd * 1.01)
    need(1.5e3 <= Rsd <= 3.3e3 and v_sd > 1.5, f"SD_MODE 经 {rsd[0]} {Rsd:g} Ω 接 AMP_SD：GPIO 高电平最小 2.64 V 时 SD_MODE {v_sd:.3f} V > B2 最大 1.5 V（左声道）",
         f"SD_MODE 的串联电阻 {Rsd} Ω 不在 1.5～3.3 kΩ，或电压 {v_sd:.3f} V 不够")
else:
    P(f"SD_MODE 应该经一颗电阻接 AMP_SD，读到 {rsd}")
need(refs_on("SPK_P") == ["J4", "U8"] and refs_on("SPK_N") == ["J4", "U8"] and pin_net("J4", 1) == "SPK_P" and pin_net("J4", 2) == "SPK_N",
     "功放输出 OUTP、OUTN 只接 J4 的第 1、2 脚", f"SPK_P 上 {refs_on('SPK_P')}、SPK_N 上 {refs_on('SPK_N')}")
for net in ("AMP_DIN", "AMP_BCLK", "AMP_LRCLK"):
    need(refs_on(net) == ["U2", "U8"], f"{net} 直接接模组和功放", f"{net} 上的器件 {refs_on(net)}")

# ======== 九、电池电压分压 ========
rtop_a, Rta = one_res("BAT", "BAT_ADC")
rbot_a, Rba = one_res("BAT_ADC")
cadc = two_pin("C", "BAT_ADC", "GND")
if rtop_a and rbot_a:
    vadc = 4.2 * Rba * 1.01 / (Rba * 1.01 + Rta * 0.99)
    ileak = 4.2 / (Rta * 0.99 + Rba * 0.99)
    need(vadc < VO[0] and ileak <= 10e-6 and cadc, f"分压 {rtop_a} {Rta:g} / {rbot_a} {Rba:g} Ω：电池 4.2 V 时 BAT_ADC 最大 {vadc:.3f} V < 3V3 最小 {VO[0]:.3f} V；漏电 {ileak * 1e6:.2f} µA；电容 {cadc}",
         f"分压不对：BAT_ADC 最大 {vadc:.3f} V、漏电 {ileak * 1e6:.2f} µA、电容 {cadc}")
else:
    P("电池分压电阻没找到")

# ======== 十、电流预算 ========
VOUT_MAX = VO[1]
ETA, ETA_AMP, RSPK = 0.85, 0.85, 8.0
I3 = (0.500 + I_DOVDD + 0.060 + 0.004 + VOUT_MAX / 1e3 + 2 * VOUT_MAX / 4.7e3 + 3 * VOUT_MAX / 10e3 + VOUT_MAX / (92e3 + 2.2e3) + VOUT_MAX / 100e3)
PIN = VOUT_MAX * I3 / ETA
R_PATH = 2 * 0.032 + 0.100 + 2 * 0.020
VFS = 1.274 * 10 ** (6.6 / 20) * math.sqrt(2)


def solve(vbat, rspk=RSPK):
    sys_ = vbat - 0.25
    for _ in range(60):
        vpk = min(sys_, VFS)
        iamp = vpk ** 2 / rspk / (ETA_AMP * sys_) + 0.00335
        ib = PIN / sys_ + iamp + 0.0001
        sys_ = vbat - ib * R_PATH
    return sys_, iamp, ib, min(sys_, VFS) / rspk


rows = {v: solve(v) for v in (3.0, 3.3, 3.7, 4.2)}
for v, (s_, ia, ib, ipk) in rows.items():
    F(f"电池 {v} V：SYS {s_:.3f} V、功放 {ia:.3f} A、电池电流 {ib:.4f} A（3V3 {I3:.4f} A、TPS63020 输入功率 {PIN:.3f} W）")
IB = max(r[2] for r in rows.values())
SYS_MIN = min(r[0] for r in rows.values())
I_SPK = max(r[3] for r in rows.values())
I_SPK = max(I_SPK, min(SYS_REG[1], VFS) / RSPK)    # 插 USB 时 SYS 最高 4.5 V
trip = 0.130 / (2 * 0.032)
need(trip >= 1.2 * IB, f"DW01A 过流起跳最小 {trip:.3f} A ≥ 1.2 × 最坏电池电流 {IB:.4f} A（余量 {trip - IB:.3f} A）",
     f"DW01A 过流起跳最小 {trip:.3f} A，最坏电池电流 {IB:.4f} A，余量不到 20%")
need(IB * 0.100 < 0.200, f"补电短路判定：{IB:.4f} A × 100 mΩ = {IB * 0.1:.3f} V < 200 mV", f"补电时 BAT-OUT 压差 {IB * 0.1:.3f} V 会被判成短路")
need(IB <= 2.0 and IB <= 4.5 and IB <= 6 and IB ** 2 * 2 * 0.032 <= 1.5,
     f"电池电流 {IB:.4f} A ≤ JST 2 A、BQ24074 4.5 A、FS8205A 6 A；FS8205A 功耗 {IB ** 2 * 0.064:.3f} W ≤ 1.5 W", f"电池电流 {IB:.4f} A 超过额定值")
s4, _, ib4, _ = solve(3.0, 4.0)
s4b, _, ib4b, _ = solve(4.2, 4.0)
F(f"对照（不作判据）：换 4 Ω 喇叭，电池 3.0 / 4.2 V 时电池电流 {ib4:.3f} / {ib4b:.3f} A，离 DW01A 起跳 {trip:.3f} A 不到 20%，所以设计按 8 Ω")
D = (VOUT_MAX - SYS_MIN) / VOUT_MAX
IPK = I3 / (ETA * (1 - D)) + SYS_MIN * D / (2 * 2.2e6 * L_NOM * 0.8)
need(SYS_MIN >= 2.5 and I3 <= 2.0, f"TPS63020：SYS 最坏 {SYS_MIN:.3f} V ≥ 2.5 V、3V3 电流 {I3:.4f} A ≤ 2 A", f"TPS63020：SYS 最坏 {SYS_MIN:.3f} V 或电流 {I3:.4f} A 超出 2 A 的条件")
need(IPK <= 3.5 and L_ISAT >= 4.5 and L_ISAT >= 1.2 * IPK, f"TPS63020 峰值电流 {IPK:.3f} A ≤ 开关限流最小 3.5 A；电感饱和 {L_ISAT} A ≥ 限流最大 4.5 A 和 1.2 × 峰值",
     f"峰值电流 {IPK:.3f} A 或电感饱和电流 {L_ISAT} A 不够")
P_TPS = PIN - VOUT_MAX * I3
need(40 + P_TPS * 41.8 <= 125, f"TPS63020 损耗 {P_TPS:.3f} W，结温 {40 + P_TPS * 41.8:.1f} °C ≤ 125 °C", f"TPS63020 结温 {40 + P_TPS * 41.8:.1f} °C 超过 125 °C")
need(2.5 <= SYS_MIN and SYS_REG[1] <= 5.5 and I_SPK <= 1.6, f"功放 VDD = SYS {SYS_MIN:.3f}～{SYS_REG[1]} V 在 2.5～5.5 V；喇叭峰值电流 {I_SPK:.3f} A ≤ 1.6 A",
     f"功放 VDD {SYS_MIN:.3f}～{SYS_REG[1]} V 或峰值 {I_SPK:.3f} A 超出")
F(f"3V3 在电池 3.0 V 时：输出由反馈定在 {VO[0]:.3f}～{VO[1]:.3f} V，和输入无关；输入 SYS {rows[3.0][0]:.3f} V 离芯片能出 2 A 的 2.5 V 还有 {rows[3.0][0] - 2.5:.3f} V、离最低工作电压 1.8 V 还有 {rows[3.0][0] - 1.8:.3f} V")
sys_usb = SYS_REG[0]
iusb = PIN / sys_usb + (min(sys_usb, VFS) ** 2 / RSPK / (ETA_AMP * sys_usb) + 0.00335)
F(f"只插 USB、不接电池（不作判据）：峰值要 {iusb:.3f} A，USB500 只给 0.5 A，会掉电；README 写明")

# ======== 十一、和 PCB 阶段检查用的电流对一下 ========
cfg = json.load(open(BOARD, encoding="utf-8"))
lay = next((c for c in cfg.get("checks") or [] if c.get("name") == "see-speak-layout"), None)
if not lay:
    P("board.json 里没有 see-speak-layout 检查")
else:
    got = {t["net"]: max(t["sinks_A"].values()) if t.get("sinks_A") else 0 for t in lay["args"]["width"]["trees"]}
    tot = {t["net"]: sum(t["sinks_A"].values()) for t in lay["args"]["width"]["trees"]}
    want = {"BAT": IB, "BAT_N": IB, "SYS": IB, "TPS_L1": IPK, "TPS_L2": IPK, "3V3": I3, "VBUS": 0.5, "SPK_P": I_SPK, "SPK_N": I_SPK}
    low = [f"{n} 用 {tot.get(n)} A、这里算出 {v:.4f} A" for n, v in want.items() if (tot.get(n) or 0) < v - 1e-6]
    F("see-speak-layout 用的电流（每根网络负载合计）：" + "；".join(f"{n} {round(tot.get(n) or 0, 4)} A" for n in want))
    if low:
        P("board.json 里 see-speak-layout 用来算线宽的电流比这里算出来的小：" + "；".join(low))
    ipc = lay["args"]["width"]["ipc"]

    def width(i):
        return (i / (ipc["k"] * ipc["dT_C"] ** 0.44)) ** (1 / 0.725) / ipc["copper_mil"]
    F("按 IPC-2221 外层（k " + str(ipc["k"]) + "，温升 " + str(ipc["dT_C"]) + " °C）算的最小线宽：" + "；".join(f"{n} {v:.3f} A → {width(v):.1f} mil" for n, v in want.items()))

for f_ in facts:
    print("读回：" + f_)
for p_ in problems:
    print("问题：" + p_)
print(f"会看会说板接法检查：问题 {len(problems)} 个；3V3 {I3:.4f} A；最坏电池电流 {IB:.4f} A（SYS 最低 {SYS_MIN:.3f} V）；DW01A 起跳 {trip:.3f} A；"
      f"TPS63020 峰值 {IPK:.3f} A；快充 {ICHG[0]:.3f}～{ICHG[1]:.3f} A；BQ24074 结温 {TJ_BQ:.1f} °C")
sys.exit(1 if problems else 0)

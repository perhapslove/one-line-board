#!/usr/bin/env python3
"""电机驱动板的接法、电流预算和发热检查（这块板特有，原理图阶段）：从导出的网表读回每只脚接到哪，按官方资料逐条判。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/motor-wiring-check.py <嘉立创 JSON 网表> <乐鑫 ESP32-S3 上电状态摘录> <board.json>

判据在跑之前写死在下面（出处写在每条后面；「我定的」是我自己定的数，不是官方的）。官方数字的原文都在 evidence/official/ 的摘录里。
一、GPIO（乐鑫 ESP32-S3 手册 v2.2）
  1. 8 根控制网络（M_AIN1、M_AIN2、M_BIN1、M_BIN2、M_NSLEEP、M_NFAULT、SERVO1_PWM、SERVO2_PWM）各自正好接模组 U2 的一只脚，不重复。
  2. 不许用：启动脚 IO0、IO3、IO45、IO46；USB IO19、IO20；JTAG IO39～IO42；串口 0；IO26～IO37（闪存 / PSRAM）；IO48（第 2 级的用户灯）。同第 5 级。
  3. 管电机、舵机动不动的 7 根（4 根 H 桥输入、nSLEEP、两根舵机 PWM）：上电时不能有「高电平毛刺」（Table 2-2，从摘录里解析），
     复位时和复位后不能带内部上拉（Table 2-1 的 At Reset / After Reset 一栏里出现 WPU 的脚，从摘录里解析）。理由：上电那一下电机、舵机不能乱动。
二、DRV8833（TI SLVSAR1E）
  4. 每只脚接的网络和设计一致（VM、GND、第 17 脚散热焊盘接 GND、输出接端子、输入接上面那几根 GPIO）。
  5. VM 上至少一颗 ≥ 10 µF 的陶瓷电容对地（Pin Functions：「A 10-µF (minimum) ceramic bypass capacitor to GND」）。
  6. VCP 和 VM 之间一颗 0.01 µF、耐压 ≥ 16 V、X7R 的电容（「Connect a 0.01-μF, 16-V (minimum) X7R ceramic capacitor to VM」）；容值容差我给 ±20%。
  7. VINT 对地一颗 2.2 µF、耐压 ≥ 6.3 V 的电容（「Bypass to GND with 2.2-μF, 6.3-V capacitor」）；容值容差我给 ±20%。
  8. AISEN、BISEN 各一颗采样电阻接地（「Connect to current sense resistor ... or GND」）。限流 ICHOP = VTRIP / R（式 1），VTRIP 160 / 200 / 240 mV；
     电阻按 ±1%（国巨 RL 系列）和温度系数 ±600 ppm/°C、温差 60 °C（我定的）取最坏，算出每路限流的最小、最大值。
  9. nSLEEP 一颗 4.7～100 kΩ 的电阻下拉到地（范围我定的），保证没上电、程序没管它时芯片在睡眠：H 桥输出全关（Table 4、7.4）。
     ESP32 输出高电平最小 0.8 × 3.3 = 2.64 V（乐鑫 Table 5-4）要不低于 nSLEEP 的 VIH 2.5 V（TI 6.5）。
 10. nFAULT 一颗 1～100 kΩ 的电阻上拉到 3V3（范围我定的；开漏输出，VOL ≤ 0.5 V @ 5 mA），上拉电流 ≤ 5 mA。
三、电源输入和防反接
 11. J2 第 1 脚 VM_IN、第 2 脚 GND；Q1 漏极（5～8）接 VM_IN、源极（1～3）接 VM、栅极经一颗 1～100 kΩ 电阻（我定的）接地。
     这样接法电源正确时体二极管先导通、栅源电压约 −VIN 把管子打开；接反时管子关断（AOS 手册的内部二极管方向）。
 12. 电机这一侧（VM_IN、VM、VM_LED）和 USB 那一侧（VBUS、3V3）不是同一个网络，也没有任何一颗两脚器件直接跨在两边。
 13. 储能电解电容：第 1 脚（正极，见松下摘录末尾）接 VM、第 2 脚接 GND。容量按 −20% 算，合计 ≥ 4 µF/W × 最坏电机功率（TI SLVAFT0 的经验规则
     「1 to 4μF of capacitance for each Watt of motor power」取上限，我定的）；耐压 ≥ 1.5 × VM 上限（我定的，TI 9.1 只说要高于工作电压）；
     纹波电流：两路 H 桥按同相 50% 占空、电流取限流最大值，电容要供的交流有效值 = 2 × ICHOP最大 × 0.5，
     合计额定值（松下表 100 kHz 值 × 10 kHz 一栏的修正系数 0.95，PWM 按 20 kHz）不能小于它。
四、舵机插座
 14. J5、J6：第 1 脚信号（经一颗 470 Ω～2.2 kΩ 串联电阻接 GPIO）、第 2 脚 VM、第 3 脚 GND；GPIO 一侧一颗 10～100 kΩ 下拉（范围我定的）。
     串联电阻限住「舵机有电、ESP32 没电」或「插反」时流进 GPIO 的电流：(3.3 − 0.6) / R ≤ 6 mA（我定的）。
五、电源指示灯
 15. R18 接在 VM 和 VM_LED 之间，LED3 正极接 VM_LED、负极接地。VM 6.0 V、VF 最小 1.8 V、电阻 −1% 时电流 ≤ 20 mA（建涛 IF 25 mA）；
     VM 4.8 V、VF 最大 2.4 V 时电流 ≥ 1 mA（我定的，看得见）；功耗 ≤ 40 mW（建涛 Pd）。
六、电流预算（两路电机、两路舵机最坏同时启动或同时堵转）和各个件够不够
     舵机每路 2.0 A（TowerPro 官网 SG90 页 admin 回复「about 0.5A – 2A」取上限）；电机每路按 8 算出的限流最大值；DRV8833 自身 3 mA（IVM 最大）；指示灯按 15。
     VM 范围 4.8～6.0 V（TowerPro 回复「Voltages from 4.8V – 6V are fine」；DRV8833 2.7～10.8 V 包得住），环境温度 40 °C（我定的）。
 16. 接线端子 J2 额定 16 A（伍尔特 cULus）≥ 总电流；J3、J4 ≥ 每路电机最大电流；舵机插座每针 3 A（兴飞）≥ 2.0 A。
 17. Q1：VDS 40 V ≥ 1.5 × 6.0；VGS ±20 V ≥ 6.0；VM 最低 4.8 V 时栅源电压 ≥ 4.5 V（手册给 RDS(on) 的条件）；稳态 70 °C 额定 8 A ≥ 总电流。
     发热：RDS(on) 取 −4.5 V 时最大 20 mΩ，按 −10 V 那一行 125 °C / 25 °C 的比值 23/15 线性外推随温度上升。
     启动（几秒内）：RθJA 取 t ≤ 10 s 的最大 40 °C/W，结温 ≤ 125 °C（我定的）；四路一直堵着不放：RθJA 取稳态最大 75 °C/W，结温 ≤ 150 °C（AOS TJ 上限）。
 18. DRV8833 发热：每路 I² × (HS 325 + LS 275 mΩ，TI 6.5 在 85 °C 的最大值) × 1.3（TI 10.4：开关损耗约为 10%～30%，取 30%）；
     两路都按限流最大值一直堵着，RθJA 40.5 °C/W（TI 6.4，JEDEC 四层板）；结温 ≤ 125 °C（我定的，比热关断最低 150 °C 留 25 °C）。
 19. 采样电阻功耗 ≤ 额定功率按 85 °C 降额后的一半（国巨：70 °C 满功率、155 °C 降到 0；85 °C 和「一半」是我定的）。
 20. board.json 里 PCB 阶段 motor-layout 检查用来算线宽的电流，不小于这里算出来的电流（两处的数对得上）。
阻值、容值从器件名里的标准编码读；读不出来的算不合格。"""
import json
import math
import re
import sys

NETLIST, ESP, BOARD = sys.argv[1], sys.argv[2], sys.argv[3]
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

# 器件名里看不出耐压、介质的电容，按立创商城的料号说明登记（2026-12-05 查的 productIntroEn，原始返回在本机 _raw/stock/）
CAPS = {"CL21A106KAYNNNE_C15850": (10e-6, 25, "X5R"), "CL21A106KAYNNNE": (10e-6, 25, "X5R"),
        "CL21B103KBANNNC": (10e-9, 50, "X7R"), "CL21B225KAFNNNE": (2.2e-6, 25, "X7R"),
        "CL21A226MAQNNNE": (22e-6, 25, "X5R"), "CL21B104KBCNNNC": (100e-9, 50, "X7R"), "CL21B105KBFNNNE": (1e-6, 50, "X7R")}
ELYT = {"EEEFK1E471P": {"C": 470e-6, "tol": 0.20, "V": 25, "ripple_A": 0.850}}   # 松下 FK 表：25 V、470 µF、10 x 10.2、纹波 850 mA（100 kHz、105 °C）
RS = {"RL2512FK-070R22L": {"R": 0.22, "tol": 0.01, "tcr": 600e-6, "P70": 1.0}}    # 国巨 RL2512：1 W @ 70 °C，±1%，91～360 mΩ 的 TCR ±600 ppm/°C


def res_of(ref):
    dev = parts[ref]["device"]
    if dev in RS:
        return RS[dev]["R"]
    m = re.match(r"0805W8F(\d{3})(\d)T5E", dev)
    return int(m.group(1)) * 10 ** int(m.group(2)) if m else None


def cap_of(ref):
    dev = parts[ref]["device"]
    return CAPS.get(dev, (None, None, None))


def two_pin(kind, net_a, net_b):
    return [r for r, c in parts.items() if r.startswith(kind) and len(c["pins"]) == 2
            and sorted(q["net"] for q in c["pins"].values()) == sorted([net_a, net_b])]


def pin_net(ref, num):
    return parts[ref]["pins"][str(num)]["net"]


# ---- 一、GPIO
CTRL = ["M_AIN1", "M_AIN2", "M_BIN1", "M_BIN2", "M_NSLEEP", "SERVO1_PWM", "SERVO2_PWM"]
SIG = CTRL + ["M_NFAULT"]
BAD = {"IO0": "启动脚", "IO3": "启动脚", "IO45": "启动脚", "IO46": "启动脚", "IO19": "USB D-", "IO20": "USB D+",
       "IO39": "JTAG", "IO40": "JTAG", "IO41": "JTAG", "IO42": "JTAG", "TXD0": "串口 0", "RXD0": "串口 0", "IO48": "用户灯"}
BAD.update({f"IO{k}": "闪存 / PSRAM" for k in range(26, 38)})
etxt = open(ESP, encoding="utf-8").read()
alias = {"U0TXD": "TXD0", "U0RXD": "RXD0", "MTCK": "IO39", "MTDO": "IO40", "MTDI": "IO41", "MTMS": "IO42", "SPICLK_P": "IO47", "SPICLK_N": "IO48"}
pulled = {}
sec = etxt[etxt.index("===== Table 2-1 Pin Overview"):etxt.index("===== Table 2-1 脚注")]
for line in sec.split("\n"):
    m = re.match(r"^\s*\d+\s+(GPIO\d+|U0TXD|U0RXD|MTCK|MTDO|MTDI|MTMS|SPICLK_[PN])\s+IO\s+\S+\s*(.*)$", line)
    if m:
        name = alias.get(m.group(1), m.group(1).replace("GPIO", "IO"))
        rest = m.group(2)
        if "WPU" in rest or "IE 7" in rest:
            pulled[name] = "复位时带内部上拉" + ("（看 eFuse）" if "IE 7" in rest else "")
high = {}
gl = etxt[etxt.index("Table 2-2. Power-Up Glitches"):]
cur = None
for line in gl.split("\n"):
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
gpio = {}
for net in SIG:
    g = [name for ref, n, name in by_net.get(net, []) if ref == "U2"]
    if len(g) != 1:
        P(f"{net} 应该正好接到模组的一只脚，实际 {g}")
        continue
    gpio[net] = g[0]
    if g[0] in BAD:
        P(f"{net} 接到了模组的 {g[0]}，它是{BAD[g[0]]}，不能用")
    if net in CTRL and (g[0] in high or g[0] in pulled):
        P(f"{net} 接到了 {g[0]}，{high.get(g[0]) or pulled.get(g[0])}：上电那一下电机或舵机可能动")
if len(set(gpio.values())) != len(gpio):
    P(f"有 GPIO 被两根网络共用：{gpio}")
F("用到的 GPIO：" + "，".join(f"{n}={g}" for n, g in gpio.items()))

# ---- 二、DRV8833
want = {"1": "M_NSLEEP", "2": "M_AOUT1", "3": "M_AISEN", "4": "M_AOUT2", "5": "M_BOUT2", "6": "M_BISEN", "7": "M_BOUT1", "8": "M_NFAULT",
        "9": "M_BIN1", "10": "M_BIN2", "11": "M_VCP", "12": "VM", "13": "GND", "14": "M_VINT", "15": "M_AIN2", "16": "M_AIN1", "17": "GND"}
if "DRV8833" not in parts.get("U3", {}).get("device", ""):
    P(f"U3 应该是 DRV8833，实际 {parts.get('U3', {}).get('device')}")
else:
    bad = {n: (pin_net("U3", n), w) for n, w in want.items() if pin_net("U3", n) != w}
    if bad:
        P(f"U3 有脚接得和设计不一样（读回, 应该）：{bad}")
    for n, j in (("2", "J3.1"), ("4", "J3.2"), ("7", "J4.1"), ("5", "J4.2")):
        r, k = j.split(".")
        if pin_net(r, k) != pin_net("U3", n):
            P(f"U3 第 {n} 脚 {pin_net('U3', n)} 应该接到 {j}，{j} 上是 {pin_net(r, k)}")
vm_caps = [(r, *cap_of(r)) for r in two_pin("C", "VM", "GND") if cap_of(r)[0]]
F(f"VM 上的陶瓷电容：{[(r, f'{c * 1e6:g} µF', f'{v} V', d) for r, c, v, d in vm_caps]}")
if not any(c >= 10e-6 * 0.999 and v >= 6.0 for _, c, v, _ in vm_caps):
    P("VM 上没有 ≥ 10 µF、耐压不低于 VM 的陶瓷电容（TI：A 10-µF (minimum) ceramic bypass capacitor）")
vcp = two_pin("C", "M_VCP", "VM")
if len(vcp) != 1 or not (0.8e-8 <= (cap_of(vcp[0])[0] or 0) <= 1.2e-8) or (cap_of(vcp[0])[1] or 0) < 16 or cap_of(vcp[0])[2] != "X7R":
    P(f"VCP 和 VM 之间应该一颗 0.01 µF、≥16 V、X7R 的电容，实际 {[(r, cap_of(r)) for r in vcp]}")
vint = two_pin("C", "M_VINT", "GND")
if len(vint) != 1 or not (1.76e-6 <= (cap_of(vint[0])[0] or 0) <= 2.64e-6) or (cap_of(vint[0])[1] or 0) < 6.3:
    P(f"VINT 对地应该一颗 2.2 µF、≥6.3 V 的电容，实际 {[(r, cap_of(r)) for r in vint]}")
VTRIP = (0.160, 0.200, 0.240)
ichop = {}
for net in ("M_AISEN", "M_BISEN"):
    rr = two_pin("R", net, "GND")
    if len(rr) != 1 or parts[rr[0]]["device"] not in RS:
        P(f"{net} 应该正好一颗登记过的采样电阻接地，实际 {rr}")
        continue
    s = RS[parts[rr[0]]["device"]]
    drift = s["tcr"] * 60
    rmin, rmax = s["R"] * (1 - s["tol"] - drift), s["R"] * (1 + s["tol"] + drift)
    ichop[net] = (VTRIP[0] / rmax, VTRIP[1] / s["R"], VTRIP[2] / rmin, rr[0], rmin, rmax, s)
    F(f"{net}：{rr[0]} {s['R']} Ω（±1%、温漂 ±{drift * 100:.1f}%，{rmin:.4f}～{rmax:.4f} Ω）→ 限流 {VTRIP[0] / rmax:.3f} / {VTRIP[1] / s['R']:.3f} / {VTRIP[2] / rmin:.3f} A（最小 / 典型 / 最大）")
I_MOTOR = max(v[2] for v in ichop.values()) if ichop else 0
pd = two_pin("R", "M_NSLEEP", "GND")
if len(pd) != 1 or not (4.7e3 <= (res_of(pd[0]) or 0) <= 100e3):
    P(f"M_NSLEEP 应该正好一颗 4.7～100 kΩ 下拉，实际 {[(r, res_of(r)) for r in pd]}")
VOH = 0.8 * 3.3
F(f"nSLEEP：ESP32 VOH 最小 {VOH:.2f} V 对 DRV8833 VIH 2.5 V，余量 {VOH - 2.5:.2f} V；没人驱动时被 {pd} 拉到地 → 睡眠、H 桥全关")
if VOH < 2.5:
    P("ESP32 的输出高电平够不着 nSLEEP 的 VIH")
pu = two_pin("R", "M_NFAULT", "3V3")
if len(pu) != 1 or not (1e3 <= (res_of(pu[0]) or 0) <= 100e3) or 3.3 / res_of(pu[0]) > 5e-3:
    P(f"M_NFAULT 应该正好一颗 1～100 kΩ 上拉到 3V3，实际 {[(r, res_of(r)) for r in pu]}")

# ---- 三、电源输入和防反接
if pin_net("J2", 1) != "VM_IN" or pin_net("J2", 2) != "GND":
    P(f"J2 应该第 1 脚 VM_IN、第 2 脚 GND，实际 {pin_net('J2', 1)}、{pin_net('J2', 2)}")
q = {n: pin_net("Q1", n) for n in map(str, range(1, 9))}
if any(q[n] != "VM" for n in "123") or any(q[n] != "VM_IN" for n in "5678"):
    P(f"Q1 应该源极 1～3 接 VM、漏极 5～8 接 VM_IN，实际 {q}")
gr = two_pin("R", q["4"], "GND")
if len(gr) != 1 or not (1e3 <= (res_of(gr[0]) or 0) <= 100e3):
    P(f"Q1 栅极（{q['4']}）应该一颗 1～100 kΩ 电阻接地，实际 {gr}")
MOTOR_SIDE, USB_SIDE = {"VM_IN", "VM", "VM_LED"}, {"VBUS", "3V3"}
if MOTOR_SIDE & USB_SIDE:
    P("电机电源和 USB 电源是同一个网络")
bridge = [r for r, c in parts.items() if len(c["pins"]) == 2 and {x["net"] for x in c["pins"].values()} & MOTOR_SIDE and {x["net"] for x in c["pins"].values()} & USB_SIDE]
direct = [m for n in USB_SIDE for m in by_net.get(n, []) if m[0] in ("J2", "Q1", "C6", "C7", "J5", "J6") or (m[0] == "U3" and m[1] == "12")]
F(f"电机一侧网络 {sorted(MOTOR_SIDE)}、USB 一侧 {sorted(USB_SIDE)}；跨两边的两脚器件 {bridge}；USB 一侧网络上出现的电机一侧器件脚 {direct}")
if bridge or direct:
    P("电机电源和 USB 5V / 3V3 之间有器件直接连着")
VMIN, VMAX = 4.8, 6.0
elyt = [r for r in ("C6", "C7") if parts.get(r, {}).get("device") in ELYT]
for r in elyt:
    if pin_net(r, 1) != "VM" or pin_net(r, 2) != "GND":
        P(f"{r} 是电解电容，第 1 脚（正极）应该接 VM、第 2 脚接 GND，实际 {pin_net(r, 1)}、{pin_net(r, 2)}")

# ---- 四、舵机插座
for j, pwm, sig in (("J5", "SERVO1_PWM", "SERVO1_SIG"), ("J6", "SERVO2_PWM", "SERVO2_SIG")):
    if (pin_net(j, 1), pin_net(j, 2), pin_net(j, 3)) != (sig, "VM", "GND"):
        P(f"{j} 应该 1 信号 {sig}、2 VM、3 GND，实际 {pin_net(j, 1)}、{pin_net(j, 2)}、{pin_net(j, 3)}")
    rs = two_pin("R", pwm, sig)
    if len(rs) != 1 or not (470 <= (res_of(rs[0]) or 0) <= 2.2e3) or (3.3 - 0.6) / res_of(rs[0]) > 6e-3:
        P(f"{sig} 和 {pwm} 之间应该一颗 470 Ω～2.2 kΩ 串联电阻，实际 {[(r, res_of(r)) for r in rs]}")
    rp = two_pin("R", pwm, "GND")
    if len(rp) != 1 or not (10e3 <= (res_of(rp[0]) or 0) <= 100e3):
        P(f"{pwm} 应该一颗 10～100 kΩ 下拉，实际 {[(r, res_of(r)) for r in rp]}")
    else:
        F(f"{j}：串联 {rs} {res_of(rs[0]) if rs else '?'} Ω（插反或舵机先上电时流进 GPIO 最多 {(3.3 - 0.6) / res_of(rs[0]) * 1e3:.1f} mA）、下拉 {rp}")

# ---- 五、电源指示灯
rl = two_pin("R", "VM", "VM_LED")
I_LED = 0
if len(rl) != 1 or pin_net("LED3", 1) != "VM_LED" or pin_net("LED3", 2) != "GND":
    P(f"指示灯接法不对：电阻 {rl}，LED3 正 {pin_net('LED3', 1)}、负 {pin_net('LED3', 2)}")
else:
    R = res_of(rl[0])
    I_LED = (VMAX - 1.8) / (R * 0.99)
    i_lo = (VMIN - 2.4) / (R * 1.01)
    p_led = I_LED * 2.4
    F(f"指示灯：{rl[0]} {R:g} Ω，电流 {i_lo * 1e3:.1f}～{I_LED * 1e3:.1f} mA，LED 功耗最多 {p_led * 1e3:.1f} mW")
    if I_LED > 20e-3 or i_lo < 1e-3 or p_led > 40e-3:
        P("指示灯电流或功耗超出范围（≤20 mA、≥1 mA、≤40 mW）")

# ---- 六、电流预算
I_SERVO, IVM = 2.0, 3e-3
loads = [("舵机 1（J5）", I_SERVO), ("舵机 2（J6）", I_SERVO), ("电机 A（限流最大值）", I_MOTOR), ("电机 B（限流最大值）", I_MOTOR),
         ("DRV8833 自身（IVM 最大）", IVM), ("电源指示灯", I_LED)]
I_TOT = sum(v for _, v in loads)
F("电流预算（最坏：四路同时启动或同时堵转）：" + "；".join(f"{n} {v:.3f} A" for n, v in loads) + f"；合计 {I_TOT:.3f} A")
checks = [("J2 接线端子额定 16 A（伍尔特 cULus）", 16.0, I_TOT), ("J3、J4 电机端子额定 16 A", 16.0, I_MOTOR),
          ("舵机插座每针 3 A（兴飞）", 3.0, I_SERVO), ("Q1 稳态 70 °C 额定 8 A（AOS）", 8.0, I_TOT)]
for name, rating, need in checks:
    F(f"{name} ≥ {need:.3f} A：{'够' if rating >= need else '不够'}")
    if rating < need:
        P(f"{name} 小于需要的 {need:.3f} A")
if not (40 >= 1.5 * VMAX and 20 >= VMAX and VMIN >= 4.5):
    P("Q1 的耐压、栅压或栅源驱动不满足")
F(f"Q1：VDS 40 V ≥ {1.5 * VMAX:.1f} V；VGS ±20 V ≥ {VMAX} V；VM 最低 {VMIN} V 时栅源电压 ≈ −{VMIN} V，够到手册 RDS(on) 的条件 −4.5 V")
RDS0, K = 0.020, (23 / 15 - 1) / 100          # 25 °C 时 20 mΩ；每升 1 °C 加 0.533%（由 −10 V 那一行 125 °C 23 mΩ / 25 °C 15 mΩ 外推）
TA = 40.0


def tj_q1(rth):
    t = TA
    for _ in range(50):
        t = TA + rth * I_TOT ** 2 * RDS0 * (1 + K * (t - 25))
    return t


tj_start, tj_hold = tj_q1(40.0), tj_q1(75.0)
F(f"Q1 发热：总电流 {I_TOT:.3f} A；启动（t ≤ 10 s，RθJA 40）结温约 {tj_start:.1f} °C（判据 ≤ 125）；四路一直堵着（稳态 RθJA 75）约 {tj_hold:.1f} °C（判据 ≤ 150）")
if tj_start > 125 or tj_hold > 150:
    P("Q1 结温超过判据")
p_drv = 2 * I_MOTOR ** 2 * (0.325 + 0.275) * 1.3
tj_drv = TA + p_drv * 40.5
F(f"DRV8833 发热：两路都按 {I_MOTOR:.3f} A 一直堵着，功耗 {p_drv:.2f} W，RθJA 40.5 °C/W 时结温约 {tj_drv:.1f} °C（判据 ≤ 125；"
  f"RθJA 超过 {(150 - TA) / p_drv:.0f} °C/W 就会碰到热关断 150 °C，两层小板可能到这个数，没核实）")
if tj_drv > 125:
    P(f"DRV8833 结温 {tj_drv:.1f} °C 超过 125 °C")
for net, (lo, typ, hi, ref, rmin, rmax, s) in ichop.items():
    p = hi ** 2 * rmax
    lim = s["P70"] * (155 - 85) / (155 - 70) / 2
    F(f"{ref} 功耗 {p:.3f} W（判据 ≤ {lim:.3f} W：1 W 在 85 °C 降额后的一半）")
    if p > lim:
        P(f"{ref} 采样电阻功耗 {p:.3f} W 超过 {lim:.3f} W")
    F(f"提醒（不判）：{ref} 上 OCP 典型电流 3.3 A 时 xISEN 会到 {3.3 * rmax:.2f} V，超过绝对最大 0.5 V；只在短路、电流冲过限流的几微秒里出现。TI 自己的例子也用 0.2 Ω")
c_tot = sum(ELYT[parts[r]["device"]]["C"] * (1 - ELYT[parts[r]["device"]]["tol"]) for r in elyt)
p_mot = VMAX * I_TOT
need_c = 4e-6 * p_mot
ripple = 2 * I_MOTOR * 0.5
rip_cap = sum(ELYT[parts[r]["device"]]["ripple_A"] * 0.95 for r in elyt)
vrat = min((ELYT[parts[r]["device"]]["V"] for r in elyt), default=0)
F(f"储能电容 {elyt}：容量按 −20% 合计 {c_tot * 1e6:.0f} µF，要 ≥ 4 µF/W × {p_mot:.1f} W = {need_c * 1e6:.0f} µF；耐压 {vrat} V 要 ≥ {1.5 * VMAX:.1f} V；"
  f"纹波 {ripple:.3f} A 有效值要 ≤ 额定合计 {rip_cap:.3f} A")
if c_tot < need_c or vrat < 1.5 * VMAX or ripple > rip_cap:
    P("储能电容的容量、耐压或纹波电流不够")
drop = I_TOT * (2 * 0.020 + RDS0 * (1 + K * (tj_hold - 25)))
F(f"提醒（不判）：总电流 {I_TOT:.2f} A 时，端子两只触点（各 20 mΩ）加 Q1 的压降约 {drop:.2f} V，VM 输入 {VMIN} V 时舵机那头约剩 {VMIN - drop:.2f} V（走线压降另算）")

# ---- 七、和 PCB 阶段检查用的电流对一下
cfg = json.load(open(BOARD, encoding="utf-8"))
lay = next((c for c in cfg.get("checks") or [] if c.get("name") == "motor-layout"), None)
if not lay:
    P("board.json 里没有 motor-layout 检查")
else:
    a = lay["args"]["width"]
    need = {"VM_IN": I_TOT, "M_AOUT1": I_MOTOR, "M_AOUT2": I_MOTOR, "M_BOUT1": I_MOTOR, "M_BOUT2": I_MOTOR, "M_AISEN": I_MOTOR, "M_BISEN": I_MOTOR}
    got = dict(a["netCurrent_A"])
    sinks = a["vmSinks_A"]
    need_sinks = {"U3.12": 2 * I_MOTOR + IVM, "J5.2": I_SERVO, "J6.2": I_SERVO, rl[0] + "." + ("2" if pin_net(rl[0], 2) == "VM" else "1") if rl else "R18.2": I_LED}
    low = [f"{k} 用 {got.get(k)} A、这里算出 {v:.3f} A" for k, v in need.items() if (got.get(k) or 0) < v - 1e-6]
    low += [f"VM 网络的负载 {k} 用 {sinks.get(k)} A、这里算出 {v:.4f} A" for k, v in need_sinks.items() if (sinks.get(k) or 0) < v - 1e-6]
    F(f"motor-layout 用的电流：{got}；VM 网络各负载 {sinks}")
    if low:
        P("board.json 里 motor-layout 用来算线宽的电流比这里算出来的小：" + "；".join(low))
    k_, dt, t_mil = a["ipc"]["k"], a["ipc"]["dT_C"], a["ipc"]["copper_mil"]

    def width(i):
        return (i / (k_ * dt ** 0.44)) ** (1 / 0.725) / t_mil
    F("按 IPC-2221 外层（k " + str(k_) + "，温升 " + str(dt) + " °C，铜厚 " + str(t_mil) + " mil）算的最小线宽："
      + "；".join(f"{n} {i:.3f} A → {width(i):.1f} mil" for n, i in [("VM_IN / VM 干线", I_TOT), ("每路舵机", I_SERVO), ("DRV8833 的 VM", 2 * I_MOTOR + IVM), ("每路电机输出 / 采样", I_MOTOR)]))
    if width(I_TOT) > 100:
        P(f"VM 干线按电流要 {width(I_TOT):.1f} mil，超过规则集允许的最大线宽 100 mil（2.54 mm）")

for f_ in facts:
    print("读回：" + f_)
for p_ in problems:
    print("问题：" + p_)
print(f"电机驱动板接法检查：问题 {len(problems)} 个；总电流 {I_TOT:.3f} A；每路电机限流最大 {I_MOTOR:.3f} A；Q1 结温 {tj_start:.0f}/{tj_hold:.0f} °C；DRV8833 结温 {tj_drv:.0f} °C")
sys.exit(1 if problems else 0)

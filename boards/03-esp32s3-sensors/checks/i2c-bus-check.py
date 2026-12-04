#!/usr/bin/env python3
"""I2C 总线检查（这块板特有，原理图阶段）：从导出的网表里读回来，查四件事。

用法（在板子目录下运行）：
  python3 checks/i2c-bus-check.py <嘉立创 JSON 网表>

1. 每条总线（SDA、SCL）上正好有一颗上拉电阻接到 3V3，阻值在判据范围里。
   判据（开跑前定死，来源见 README 第 3 节）：下限 967 Ω =（3.3 V − 0.4 V）/ 3 mA，TI SLVA689A 式 (1)；
   上限 4.7 kΩ，奥松 AHT20 手册写的「2.0 ~ 4.7 KΩ」的上沿。
2. 主控和两颗传感器的 SDA、SCL 脚都接在对应的总线上（按库符号上的引脚名找）。
3. 两颗传感器的 I2C 地址不一样。AHT20 的地址固定是 0x38（手册 7.3）；LSM6DS3TR-C 的地址是 110101xb，
   最低位由第 1 脚 SDO/SA0 接到哪决定：接 GND 是 0x6A，接电源是 0x6B（手册 6.3.1）。这一脚接到哪是从网表读回来的。
4. LSM6DS3TR-C 按手册的 I2C 接法接了：CS 接 VDDIO（选 I2C），SDx、SCx 接 GND 或 VDDIO，第 10、11 脚不接，VDD 和 VDDIO 都接 3V3。
顺带算一下：按现在的上拉阻值，总线电容最多能到多少还满足上升时间（TI SLVA689A 式 (6)）。这只是算给人看的，不当判据。"""
import os
import re
import sys

sys.path.insert(0, os.environ.get("OLB_TOOLS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import json  # noqa: E402

import pincmp  # noqa: E402

BUS = {"SDA": "SDA", "SCL": "SCL"}           # 引脚名 → 总线网络名
VDD, GND = "3V3", "GND"
RP_MIN, RP_MAX = 967.0, 4700.0
MASTER = {"ref": "U2", "pins": {"12": "SDA", "17": "SCL"}}   # 模组的 IO8、IO9（Arduino 环境下 ESP32-S3 默认的 I2C 引脚）
AHT, IMU = "U3", "U4"

nl_path = sys.argv[1]
parts = pincmp.load_netlist(nl_path)
values = {c["props"].get("Designator"): c["props"].get("Value", "") for c in json.load(open(nl_path, encoding="utf-8"))["components"].values()}
problems = []


def ohm(text):
    m = re.fullmatch(r"\s*([0-9.]+)\s*([kKmM]?)\s*[ΩR]?\s*", text or "")
    if not m:
        return None
    return float(m.group(1)) * {"": 1, "k": 1e3, "K": 1e3, "m": 1e-3, "M": 1e6}[m.group(2)]


def net_of(ref, pin):
    return parts[ref]["pins"][str(pin)]["net"].upper()


# 1. 上拉电阻
rp = {}
for name, net in BUS.items():
    ups = []
    for ref, c in parts.items():
        if not ref.startswith("R") or len(c["pins"]) != 2:
            continue
        nets = sorted(q["net"].upper() for q in c["pins"].values())
        if nets == sorted([net, VDD]):
            ups.append(ref)
    vals = [ohm(values.get(r)) for r in ups]
    print(f"{net}：上拉电阻 {ups or '没有'}，阻值 {[values.get(r) for r in ups]}")
    if len(ups) != 1:
        problems.append(f"{net} 上应该正好一颗上拉电阻接到 {VDD}，实际 {len(ups)} 颗")
    elif vals[0] is None or not (RP_MIN <= vals[0] <= RP_MAX):
        problems.append(f"{net} 的上拉电阻 {ups[0]} = {values.get(ups[0])}，不在 {RP_MIN:.0f} Ω ~ {RP_MAX:.0f} Ω 里")
    else:
        rp[net] = vals[0]

# 2. 三颗器件都在总线上
for ref, pins in ((MASTER["ref"], MASTER["pins"]),):
    for pin, bus in pins.items():
        got = net_of(ref, pin)
        print(f"{ref}.{pin}（{parts[ref]['pins'][pin]['name']}）接到 {got}")
        if got != BUS[bus]:
            problems.append(f"主控 {ref}.{pin} 应该接 {BUS[bus]}，实际接到 {got}")
for ref in (AHT, IMU):
    for name, net in BUS.items():
        hit = [n for n, q in parts[ref]["pins"].items() if q["name"].upper() == name]
        got = [net_of(ref, n) for n in hit]
        print(f"{ref} 名字叫 {name} 的脚：{hit}，接到 {got}")
        if len(hit) != 1 or got != [net]:
            problems.append(f"{ref} 的 {name} 脚应该正好一只、接到 {net}，实际 {hit} → {got}")

# 3. 地址
sa0 = net_of(IMU, 1)
imu_addr = {GND: 0x6A, VDD: 0x6B}.get(sa0)
addr = {f"{AHT}（AHT20，地址固定）": 0x38, f"{IMU}（LSM6DS3TR-C，第 1 脚 SDO/SA0 接 {sa0}）": imu_addr}
for k, v in addr.items():
    print(f"I2C 地址：{k} = {'定不下来' if v is None else hex(v)}")
if imu_addr is None:
    problems.append(f"{IMU} 第 1 脚 SDO/SA0 接到了 {sa0 or '（空）'}，既不是 {GND} 也不是 {VDD}，地址定不下来")
elif len(set(addr.values())) != len(addr):
    problems.append("两颗传感器的 I2C 地址一样，会冲突")

# 4. LSM6DS3TR-C 的 I2C 接法
want = {"12": [VDD], "2": [GND, VDD], "3": [GND, VDD], "10": [""], "11": [""], "5": [VDD], "8": [VDD], "6": [GND], "7": [GND]}
for pin, ok in want.items():
    got = net_of(IMU, pin)
    name = parts[IMU]["pins"][pin]["name"]
    good = got in ok
    print(f"{IMU}.{pin}（{name}）接到 {got or '（没接）'}：{'对' if good else '不对'}")
    if not good:
        problems.append(f"{IMU}.{pin}（{name}）应该接 {' 或 '.join(x or '（不接）' for x in ok)}，实际 {got or '（没接）'}")

if rp:
    r = max(rp.values())
    print(f"算给人看：上拉 {r:.0f} Ω 时，400 kHz（上升时间上限 300 ns）允许的总线电容约 {300e-9 / (0.8473 * r) * 1e12:.0f} pF，"
          f"100 kHz（1000 ns）约 {1000e-9 / (0.8473 * r) * 1e12:.0f} pF")
for p in problems:
    print("问题：" + p)
print(f"I2C 总线检查：上拉 {len(rp)}/2 条合格 | 地址 {', '.join('?' if v is None else hex(v) for v in addr.values())} | 问题 {len(problems)} 个")
sys.exit(1 if problems else 0)

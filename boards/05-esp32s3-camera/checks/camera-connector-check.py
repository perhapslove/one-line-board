#!/usr/bin/env python3
"""排线座逐脚核对（这块板特有，原理图阶段）：排线座 J2 每一脚接到的网络，对摄像头模组排线的官方脚定义，逐脚对一遍。

用法（在板子目录下运行；通用入口会自动这样调）：
  python3 checks/camera-connector-check.py <嘉立创 JSON 网表> <OmniVision 应用笔记摘录> <乐鑫 S3-EYE 摘录> [位号，默认 J2]

两份官方脚定义（都是看图抄录，抄在摘录文件里）：
  甲：OmniVision「OV2640 Camera Module Hardware Application Notes」Rev 1.04 第 5 页「OV2640 FLEX 24」（24 脚排线，模组厂自己的定义）
  乙：乐鑫 ESP32-S3-EYE 主板原理图 v2.2 第 4 页 J4「FPC_24P_CAM」（乐鑫自己的板子上，排线座每一脚接什么）
先核甲、乙两份彼此一致（叫法不同的按下面 ALIAS 这张表归一，这张表是我定的，打印出来给人看），再核板子。

判据（跑之前写死）：
  每一脚的官方功能 → 板上应接的网络（NET_OF 这张表）。地（AGND、DGND）接 GND；三路电接 CAM_AVDD / CAM_DOVDD / CAM_DVDD；
  SCCB 两根、RESETB、PWDN、VSYNC、HREF、XCLK、PCLK、Y2～Y9 接同名的 CAM_ 网络；
  STRB（闪光灯控制，手册：Default: Input）、Y1、Y0（10 位输出的低两位，应用笔记 2.1：8 位输出只用 D[9:2]）不接——乙在这三只脚上也是打叉不接。
  一致数 = 24 才算过。另外每根信号网络要正好接到模组的一只 GPIO（这里只读出来列给人看，GPIO 选得对不对在 camera-wiring-check.py 里判）。

另附「插反了会怎样」：把排线翻过来插（第 k 脚碰到第 25-k 脚），列出板上的电源和地会碰到模组的哪只脚，
并找出「插好、不通电，用万用表就能量出插反了」的那一对测试点。这一段只是给人看的，不参与过不过。"""
import json
import re
import sys

NETLIST = sys.argv[1]
AN = sys.argv[2]
EYE = sys.argv[3]
REF = sys.argv[4] if len(sys.argv) > 4 else "J2"

ALIAS = {"SIO_D": "SDA", "SIO_C": "SCL", "RESETB": "RESET", "STRB": "NC", "NC1": "NC", "NC2": "NC", "NC3": "NC", "Y1": "NC", "Y0": "NC"}
NET_OF = {"AGND": "GND", "DGND": "GND", "AVDD": "CAM_AVDD", "DOVDD": "CAM_DOVDD", "DVDD": "CAM_DVDD",
          "SDA": "CAM_SIOD", "SCL": "CAM_SIOC", "RESET": "CAM_RESET", "PWDN": "CAM_PWDN", "VSYNC": "CAM_VSYNC", "HREF": "CAM_HREF",
          "XCLK": "CAM_XCLK", "PCLK": "CAM_PCLK", "NC": ""}
for k in range(2, 10):
    NET_OF[f"Y{k}"] = f"CAM_Y{k}"


def table(path, start, end, pat):
    txt = open(path, encoding="utf-8").read()
    sec = txt[txt.index(start):txt.index(end)]
    out = {}
    for line in sec.split("\n"):
        m = re.match(pat, line)
        if m:
            out[int(m.group(1))] = m.group(2)
    return out


an = table(AN, "「OV2640 FLEX 24」脚定义", "===== FLEX 24 END", r"^(\d+)\s+(\S+)\s+/")
eye = table(EYE, "J4「FPC_24P_CAM」脚定义", "===== J4 END", r"^(\d+)\s+(\S+)")
problems = []
if sorted(an) != list(range(1, 25)) or sorted(eye) != list(range(1, 25)):
    print(f"不过：官方脚定义没解析全（甲 {len(an)} 脚，乙 {len(eye)} 脚，应该各 24 脚）")
    sys.exit(1)

nl = json.load(open(NETLIST, encoding="utf-8"))
parts = {}
for c in nl["components"].values():
    p = c["props"]
    if p.get("Designator"):
        parts[p["Designator"]] = {str(q["number"]): {"name": q.get("name") or "", "net": (q.get("net") or "").upper()} for q in c["pinInfoMap"].values()}
by_net = {}
for ref, pins in parts.items():
    for n, q in pins.items():
        if q["net"]:
            by_net.setdefault(q["net"], []).append((ref, n, q["name"]))
j = parts[REF]

print(f"{'脚':>3}  {'甲 OmniVision':14} {'乙 乐鑫 S3-EYE':14} {'归一':7} {'应接':10} {'板上读回':12} 结论    这根网络接到模组哪只脚")
agree_src, ok = 0, 0
rows = []
for k in range(1, 25):
    a, e = an[k], eye[k]
    fa, fe = ALIAS.get(a, a), ALIAS.get(e, e)
    if fa == fe:
        agree_src += 1
    else:
        problems.append(f"第 {k} 脚两份官方资料对不上：甲 {a}、乙 {e}")
    want = NET_OF.get(fa)
    got = j.get(str(k), {}).get("net", None)
    good = want is not None and got == want
    ok += good
    mod = [f"U2.{n} {name}" for ref, n, name in by_net.get(got, []) if ref == "U2"] if got and got != "GND" else []
    rows.append((k, a, e, fa, want, got))
    print(f"{k:>3}  {a:14} {e:14} {fa:7} {want or '（不接）':10} {got or '（没接）':12} {'一致' if good else '不一致 <<<'}  {'、'.join(mod)}")
    if not good:
        problems.append(f"第 {k} 脚：官方 {a}（{e}），应接 {want or '不接'}，板上接的是 {got or '不接'}")
    if want and want.startswith("CAM_") and want not in ("CAM_AVDD", "CAM_DOVDD", "CAM_DVDD") and len(mod) != 1:
        problems.append(f"第 {k} 脚的网络 {got} 应该正好接到模组的一只 GPIO，实际 {mod}")
for k in ("25", "26"):
    if j.get(k, {}).get("net") != "GND":
        problems.append(f"固定脚 {k} 应接 GND（我的约定：两只金属固定脚接地），实际 {j.get(k, {}).get('net') or '不接'}")
print(f"说明：归一表（我定的）{ALIAS}")
print(f"两份官方脚定义彼此一致 {agree_src} / 24")

# ---- 插反了会怎样（只给人看）
print("插反了会怎样（排线翻面插，板上第 k 脚碰到模组第 25-k 脚）：")
power = {"CAM_AVDD", "CAM_DOVDD", "CAM_DVDD", "GND"}
meter = []
for k, a, e, fa, want, got in rows:
    if want in power:
        other = an[25 - k]
        print(f"  板上第 {k:>2} 脚 {want:9} → 碰到模组第 {25 - k:>2} 脚 {other}")
        if want != "GND" and ALIAS.get(other, other) in ("AGND", "DGND"):
            meter.append(f"{want}（板上第 {k} 脚）对 GND")
if meter:
    print("  插反时会把电源直接碰到模组的地。插好排线、先不通电，用万用表电阻档量：" + "；".join(meter) + "。接近 0 Ω 就是插反了，别通电")
for p in problems:
    print("  问题：" + p)
print(f"排线座逐脚核对：{REF} 24 脚，一致 {ok}，不一致 {24 - ok} | 两份官方脚定义一致 {agree_src}/24 | 问题 {len(problems)} 个")
sys.exit(1 if problems else 0)

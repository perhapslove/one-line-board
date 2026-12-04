# 运行报告：05-esp32s3-camera

> 这份报告由 `tools/olb.py` 自动生成，不要手改。每一行是一道闸门最近一次的结果。

- 一句话：在第 2 级那块 ESP32-S3 最小系统板的基础上，加一个摄像头接口：24 脚排线座，接常见的 DVP 并口摄像头（例如 OV2640 一类），板上给摄像头供好它要的几路电。
- 客户端：lceda-pro 4.1.123，HALF_OFFLINE 模式
- 最近一次运行：2026-12-04T23:38:03 开始，2026-12-04T23:38:14 结束；跑了这几步：place、wire、erc、gate1、checks-sch
- 结论：**没有全部通过**（没过：[]；还没跑：['pcb-import', 'pcb-place', 'route', 'widen', 'pour', 'route-gnd', 'drc', 'checks-pcb', 'export', 'shots']）

| # | 步骤 | 结果 | 关键数字 | 证据 | 用时 | 时间 |
|---|---|---|---|---|---|---|
| 1 | detect<br>探测客户端 | 过 | cli=lceda-pro；version=4.1.123；mode=HALF_OFFLINE；connected=True；versionMatch=True |  | 1.1 秒 | 2026-12-04T23:36:16 |
| 2 | project<br>建工程 | 过 | created=True；attempts=1；waitedForDefaultBoard_s=1；selfCreatedBoard=False；duplicateBoardRemoved=False；boards=1；schematic=Schematic1；pages=1；pcb=PCB1；projectFile=project/ESP32-S3摄像头板.eprj3 | `_raw/02-project-create.json` `_raw/02-project-context.json` `project/ESP32-S3摄像头板.eprj3` | 11.2 秒 | 2026-12-04T23:36:27 |
| 3 | place<br>放器件 | 过 | wanted=39；placed=39；replaced=39；errors=0；offGridPins=0 | `_raw/03-place.json` | 5.3 秒 | 2026-12-04T23:38:09 |
| 4 | wire<br>连线 | 过 | pins=202；wires=179；noConnect=23；failed=0；netsTable=202 | `_raw/04-wire.json` | 1.1 秒 | 2026-12-04T23:38:10 |
| 5 | erc<br>电气规则检查 ERC | 过 | violations=0；passed=True；saved=True | `_raw/05-erc.json` | 1.1 秒 | 2026-12-04T23:38:11 |
| 6 | gate1<br>关卡一：逐脚对账 | 过 | pins=202；mismatches=0；components=39；componentsWanted=39；lcscChecked=39；lcscMismatches=0 | `evidence/gate1-whole-board.txt` `outputs/netlist/netlist-jlceda.json` `outputs/netlist/pin-to-net.json` `outputs/schematic.png` | 0.6 秒 | 2026-12-04T23:38:11 |
| 7 | checks-sch<br>板级检查（原理图阶段） | 过 | checks=6；gate2-u2-symbol-vs-official=官方表解析出 41 脚 / 库符号 41 脚 / 一致 40 / 不一致 1（其中已登记 1，没登记 0）；gate2-j2-symbol-vs-official=J2（afc01）：官方表解析出 26 脚 / 库符号 26 脚 / 一致 26 / 不一致 0（其中已登记 0，没登记 0） / 封装对图纸问题 0 个；gate2-u3-symbol-vs-official=U3（me6211）：官方表解析出 5 脚 / 库符号 5 脚 / 一致 5 / 不一致 0（其中已登记 0，没登记 0）；gate2-u4-symbol-vs-official=U4（tlv758p）：官方表解析出 5 脚 / 库符号 5 脚 / 一致 5 / 不一致 0（其中已登记 0，没登记 0）；camera-connector=排线座逐脚核对：J2 24 脚，一致 24，不一致 0 / 两份官方脚定义一致 24/24 / 问题 0 个；camera-wiring=摄像头接法检查：GPIO 16 根、和乐鑫 S3-EYE 一样 14/14；DOVDD 2.74～2.86 V、DVDD 1.272～1.328 V / 问题 0 个 | `evidence/gate2-u2-symbol-vs-official.txt` `evidence/gate2-j2-symbol-vs-official.txt` `evidence/gate2-u3-symbol-vs-official.txt` `evidence/gate2-u4-symbol-vs-official.txt` `evidence/check-camera-connector.txt` `evidence/check-camera-wiring.txt` | 0.1 秒 | 2026-12-04T23:38:12 |

`_raw/` 开头的证据是命令的原始返回，只留在本机（里面可能有本机路径），不进版本库。

## 没核实的地方（闸门全过也不代表这些没问题）

- 电路没仿真、没打样、没人复核，线是自动布的（极速布线引擎）
- （沿自第 3 级）极速布线引擎的布线规则只对齐了 DRC 的两项间距，别的规则项没有逐项核对；依据只是布完后 DRC 0 条
- （沿自第 3 级）极速引擎补布地线时不认铺出来的铜皮，接地除了铜皮还多连了很多段地线，没有清理
- （沿自第 2 级）Type-C 座（C2765186）的厂家图纸没核到，接口伸出板边 0.5 mm 是按封装外形定的
- （沿自第 2 级）轻触按键（C318884）内部哪两只脚相连没核到，所以只接了对角两只脚
- （沿自第 2 级）LED 的压降和亮度没核，限流电阻 1 kΩ 是保守取值
- （沿自第 2 级的料）C5（1 µF，C28323）立创商城 2026-12-04 查到库存 0，这次没换
- 排线怎么插：钜硕图纸核到了座子一侧（下接，排线导体面朝下插；第 1 脚在哪一端；配套排线的第 1 路在哪一侧）。但没取到任何一家 OV2640 24 脚模组的机械图：模组排线的第 1 脚在哪一侧、金手指在哪一面、插好后镜头朝上还是朝下，没核实。插反时板上 CAM_DVDD 会直接碰到模组的地，板级检查 camera-connector 给了通电前用万用表的测法
- 乐鑫 ESP32-S3-EYE 的原理图没写排线座的料号，不知道它用的是上接还是下接，所以「同一个模组插这块板和插乐鑫的板子方向相同」没核实
- DVDD 取 1.3 V，依据是 OmniVision 的手册（VDD-D 1.24～1.36 V）和应用笔记（DVDD is 1.3V）；乐鑫 ESP32-S3-EYE 给的是 1.5 V，原因没查到（推断是为了兼容 OV3660、OV5640 一类模组）。要接 DVDD 要 1.5 V 的模组得改 R10、R11，没算没核
- 模组排线第 10 脚 DVDD 是直接接传感器的 DVDD，还是先进模组上的稳压（传感器有 EVDD「Power for internal regulator」），各家模组不一样，没核实
- 摄像头输出高电平：OV2640 手册只给了 1.8 V IO 时的 VOH；DOVDD = 2.8 V 时按「接近 DOVDD」假设，ESP32 的 VIH 余量约 0.27 V
- 上电先后：OmniVision 应用笔记说三路电可以同时上，分开上要 DOVDD → DVDD → AVDD；这块板两颗稳压芯片都从 VBUS 取电、常开，实际谁先谁后没测。RESET 接了 IO21，程序可以在上电稳定后再复位一次
- ME6211 手册和钜硕承认书是立创商城转存的厂家原件（官网没有直接下载）；OmniVision 的两份是乐鑫、Arducam 服务器上挂的原件（OmniVision 官网没找到 OV2640）；OmniVision 应用笔记原件标着 Company Confidential
- AVDD 的滤波电阻用 4.7 Ω（库里有货的、最接近应用笔记 5 Ω 的）：40 mA 时掉 0.19 V，AVDD 最坏 2.55 V，离手册下限 2.5 V 只差 0.05 V
- 稳压芯片的发热按 VBUS 5.25 V（USB 2.0 规定的上限，不出自本板的资料）算：TLV75801P 在 60 mA 时约 0.24 W、环境 50 °C 时结温约 92 °C
- 只从排针的 3V3 脚给板子供电、不插 USB 时，摄像头没有电（两颗稳压芯片接的是 VBUS）
- 并口 12 根线没做等长；PCLK、XCLK 只量了总长（判据 25 mm 是我定的）
- XCLK 用 esp32-camera 默认的 20 MHz，在 OV2640 手册 6～24 MHz 范围里；这是程序里的设置，板子不管
- 排线座两只固定脚（25、26）接地是我定的，图纸只写了 Fitting Nail
- 2 MB Quad PSRAM 够不够看用法：esp32-camera 说 CIF 以上的分辨率要 PSRAM；高分辨率 RGB、多帧缓冲、跑 AI 可能不够，那时换 N8R8（这张 GPIO 分配表不用改）
- 板子从 33.5 x 52.1 mm 变成 41.1 x 72.4 mm（排线座要靠板边），左排针 H1 不再在板边

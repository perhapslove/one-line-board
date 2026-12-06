# 运行报告：05-esp32s3-camera

> 这份报告由 `tools/olb.py` 自动生成，不要手改。每一行是一道闸门最近一次的结果。

- 一句话：在第 2 级那块 ESP32-S3 最小系统板的基础上，加一个摄像头接口：24 脚排线座，接常见的 DVP 并口摄像头（例如 OV2640 一类），板上给摄像头供好它要的几路电。
- 客户端：lceda-pro 4.1.126，HALF_OFFLINE 模式
- 最近一次运行：2026-12-06T12:31:27 开始，2026-12-06T12:33:00 结束；从建工程开始整块重做（--fresh）
- 结论：**17 道闸门全部通过**

| # | 步骤 | 结果 | 关键数字 | 证据 | 用时 | 时间 |
|---|---|---|---|---|---|---|
| 1 | detect<br>探测客户端 | 过 | cli=lceda-pro；version=4.1.126；mode=HALF_OFFLINE；connected=True；versionMatch=True |  | 1.1 秒 | 2026-12-06T12:31:28 |
| 2 | project<br>建工程 | 过 | previousProjectMovedTo=_raw/project-prev-20261206-123128；created=True；attempts=1；waitedForDefaultBoard_s=1；selfCreatedBoard=False；duplicateBoardRemoved=False；boards=1；schematic=Schematic1；pages=1；pcb=PCB1；projectFile=project/ESP32-S3摄像头板.eprj3 | `_raw/02-project-create.json` `_raw/02-project-context.json` `project/ESP32-S3摄像头板.eprj3` | 11.4 秒 | 2026-12-06T12:31:40 |
| 3 | place<br>放器件 | 过 | wanted=37；placed=37；replaced=0；errors=0；offGridPins=0 | `_raw/03-place.json` | 10.8 秒 | 2026-12-06T12:31:51 |
| 4 | wire<br>连线 | 过 | pins=198；wires=174；noConnect=24；failed=0；netsTable=198 | `_raw/04-wire.json` | 1.1 秒 | 2026-12-06T12:31:52 |
| 5 | erc<br>电气规则检查 ERC | 过 | violations=0；passed=True；saved=True | `_raw/05-erc.json` | 1.1 秒 | 2026-12-06T12:31:53 |
| 6 | gate1<br>关卡一：逐脚对账 | 过 | pins=198；mismatches=0；components=37；componentsWanted=37；lcscChecked=37；lcscMismatches=0 | `evidence/gate1-whole-board.txt` `outputs/netlist/netlist-jlceda.json` `outputs/netlist/pin-to-net.json` `outputs/schematic.png` | 0.7 秒 | 2026-12-06T12:31:53 |
| 7 | checks-sch<br>板级检查（原理图阶段） | 过 | checks=6；gate2-u2-symbol-vs-official=官方表解析出 41 脚 / 库符号 41 脚 / 一致 40 / 不一致 1（其中已登记 1，没登记 0）；gate2-j2-symbol-vs-official=J2（afc01）：官方表解析出 26 脚 / 库符号 26 脚 / 一致 26 / 不一致 0（其中已登记 0，没登记 0） / 封装对图纸问题 0 个；gate2-u3-symbol-vs-official=U3（me6211）：官方表解析出 5 脚 / 库符号 5 脚 / 一致 5 / 不一致 0（其中已登记 0，没登记 0）；gate2-u4-symbol-vs-official=U4（lp5907）：官方表解析出 5 脚 / 库符号 5 脚 / 一致 5 / 不一致 0（其中已登记 0，没登记 0）；camera-connector=排线座逐脚核对：J2 24 脚，一致 24，不一致 0 / 两份官方脚定义一致 24/24 / 问题 0 个；camera-wiring=摄像头接法检查：GPIO 16 根、和乐鑫 S3-EYE 一样 14/14；DOVDD 2.74～2.86 V、DVDD 1.455～1.545 V / 问题 0 个 | `evidence/gate2-u2-symbol-vs-official.txt` `evidence/gate2-j2-symbol-vs-official.txt` `evidence/gate2-u3-symbol-vs-official.txt` `evidence/gate2-u4-symbol-vs-official.txt` `evidence/check-camera-connector.txt` `evidence/check-camera-wiring.txt` | 0.1 秒 | 2026-12-06T12:31:54 |
| 8 | pcb-import<br>原理图导入 PCB | 过 | components=37；componentsWanted=37；nets=49 | `_raw/07-pcb-import.json` | 3.2 秒 | 2026-12-06T12:31:57 |
| 9 | pcb-place<br>PCB 布局和板框 | 过 | moved=37；wanted=37；missingInLayout=0；notOnPcb=0；board_mm=41.15 x 72.39；cleared={"lines": 0, "vias": 0, "pours": 0, "outlines": 0}；keepoutsWanted=4；keepoutsMade=4；footprintVias=0；footprintViasNetted=0；footprintViasLeftEmpty=0 | `_raw/08-pcb-place.json` `_raw/08-pcb-place-fpvias.json` | 1.9 秒 | 2026-12-06T12:31:59 |
| 10 | route<br>自动布线 | 过 | engine=ultra-fast；attempts=1；state=completed；seconds=3；lines=631；vias=65；unrouted=0；gndLeftForPour=45；skipGnd=True；footprintVias=0；footprintViasNetted=0；footprintViasLeftEmpty=0 | `_raw/09-route-1.json` `_raw/09-route-fpvias.json` | 5.2 秒 | 2026-12-06T12:32:04 |
| 11 | widen<br>电源线加粗 | 过 | powerNets=["3V3", "VBUS"]；changed=119；revertedSegments=33；necksKept=2；widths={"3V3@20": 41, "3V3@10": 17, "3V3@5": 2, "VBUS@20": 45, "VBUS@10": 16}；clearanceErrorsLeft=0 | `_raw/10-widen.json` | 6.9 秒 | 2026-12-06T12:32:11 |
| 12 | pour<br>铺铜 | 过 | pours=2；copperRegions=2；ratlinesAfterPour=9；footprintVias=0；footprintViasNetted=0；footprintViasLeftEmpty=0 | `_raw/11-pour.json` | 2.0 秒 | 2026-12-06T12:32:13 |
| 13 | route-gnd<br>补布地线并重建铜皮 | 过 | ratlinesBefore=9；rerouted=True；state=completed；seconds=2；lines=823；vias=79；ratlines=0 | `_raw/12-route-gnd-before.json` `_raw/12-route-gnd.json` | 4.2 秒 | 2026-12-06T12:32:17 |
| 14 | drc<br>设计规则检查 DRC | 过 | rule=JLCPCB Capability(Two Layers Board)；passed=True；state=passed；total=0；ratlines=0；groupsWithErrors={}；onReopenedProject=True | `_raw/13-drc.json` `outputs/pcb-2d.png` | 10.0 秒 | 2026-12-06T12:32:27 |
| 15 | checks-pcb<br>板级检查（PCB 阶段） | 过 | checks=2；antenna-keepout={"copperInAntennaZone": 0, "antennaOutsideBoard": true, "antennaStartsAboveBoardTopBy_mil": 2.69, "pass": true}；camera-layout={"edge": "left", "edgeGap_mil": -0.02, "openingAngle_deg": 0, "capDistance_mm": {"CAM_AVDD": "C10 4.15", "CAM_DVDD": "C12 4.16", "CAM_DOVDD": "C9 4.42"}, "netLength_mm": {"CAM_XCLK": 14.66, "CAM_PCLK": 24.37}, "netPads": {"CAM_XCLK": ["J2.13", "U2.8"], "CAM_PCLK": ["J2.17", "U2.21"]}, "problemCount": 0, "pass": true} | `evidence/check-antenna-keepout.json` `evidence/check-camera-layout.json` | 0.9 秒 | 2026-12-06T12:32:28 |
| 16 | export<br>导出生产文件 | 过 | files=7；missing=[]；exportErrors={}；gerberFiles=15；gerberDrillFiles=3；gerberOutline_mm=[41.148, 72.39]；bomLines=21；bomParts=37；pickAndPlaceRows=37；step_MB=23.1 | `_raw/14-export.json` `outputs/manufacturing/gerber.zip` `outputs/manufacturing/bom.xlsx` `outputs/manufacturing/bom.csv` `outputs/manufacturing/pick-and-place.xlsx` `outputs/manufacturing/pick-and-place.csv` `outputs/manufacturing/board-3d.step` `outputs/manufacturing/pcb-netlist.enet` | 7.4 秒 | 2026-12-06T12:32:35 |
| 17 | shots<br>截图 | 过 | schematic.png=1440 KB；pcb-2d.png=876 KB；pcb-3d.png=685 KB；cameraAdjustable=True | `outputs/schematic.png` `outputs/pcb-2d.png` `outputs/pcb-3d.png` | 23.1 秒 | 2026-12-06T12:32:58 |

`_raw/` 开头的证据是命令的原始返回，只留在本机（里面可能有本机路径），不进版本库。

## 没核实的地方（闸门全过也不代表这些没问题）

- 电路没仿真、没打样、没人复核，线是自动布的（极速布线引擎）
- （沿自第 3 级）极速布线引擎的布线规则只对齐了 DRC 的两项间距，别的规则项没有逐项核对；依据只是布完后 DRC 0 条
- （沿自第 3 级）极速引擎补布地线时不认铺出来的铜皮，接地除了铜皮还多连了很多段地线，没有清理
- （沿自第 2 级）Type-C 座（C2765186）的厂家图纸没核到，接口伸出板边 0.5 mm 是按封装外形定的
- （沿自第 2 级）轻触按键（C318884）内部哪两只脚相连没核到，所以只接了对角两只脚
- （沿自第 2 级）LED 的压降和亮度没核，限流电阻 1 kΩ 是保守取值
- （沿自第 2 级的料）C5（1 µF，C28323）立创商城 2026-12-04 查到库存 0，这次没换
- 排线怎么插：钜硕图纸核到的是座子一侧——下接（排线导体面朝下插）、顶视图上第 1 路在左端、封装和推荐焊盘图一致。排线一侧没核到：钜硕上接、下接两种座子的图纸用的是同一张排线图，看不出导体在哪一面；也没取到任何一家 OV2640 24 脚模组的机械图。所以「模组排线的第 1 脚插进去落在座子第 1 脚上、而不是第 24 脚上」以及插好后镜头朝哪边，没核实。插反时板上 CAM_DVDD 会直接碰到模组的地，板级检查 camera-connector 给了通电前用万用表的测法
- 乐鑫 ESP32-S3-EYE 的原理图没写排线座的料号，不知道它用的是上接还是下接，所以「同一个模组插这块板和插乐鑫的板子方向相同」没核实
- DVDD 取 1.5 V（12-05 仓库主人拍板：「DVDD 用 1.5V，按乐鑫的来」），电压照抄乐鑫 ESP32-S3-EYE 原理图 v2.2 的 U7 ME6211C15（12-06 起这块板的 U4 换成 TI LP5907MFX-1.5，电压不变、型号和乐鑫不再相同）。风险：OmniVision OV2640 手册 VDD-D 是 1.24～1.36 V，1.5 V（12-06 起最坏 1.545 V，TI ±3%）超出上限；1.5 V 能用的前提是模组排线第 10 脚 DVDD 先进模组上的稳压、而不是直通传感器（传感器有 EVDD「Power for internal regulator」）。各家模组不一样，没核实：拿到模组先看背面有没有小稳压芯片，或问卖家
- 摄像头输出高电平：OV2640 手册只给了 1.8 V IO 时的 VOH；DOVDD = 2.8 V 时按「接近 DOVDD」假设，ESP32 的 VIH 余量约 0.27 V
- 上电先后：OmniVision 应用笔记说三路电可以同时上，分开上要 DOVDD → DVDD → AVDD；这块板两颗稳压芯片都从 VBUS 取电、常开，实际谁先谁后没测。RESET 接了 IO21，程序可以在上电稳定后再复位一次
- ME6211 手册（U3 用）和钜硕承认书是立创商城转存的厂家原件（官网没有直接下载）；OmniVision 的两份是乐鑫、Arducam 服务器上挂的原件（OmniVision 官网没找到 OV2640）；OmniVision 应用笔记原件标着 Company Confidential
- AVDD 的滤波电阻用 4.7 Ω（库里有货的、最接近应用笔记 5 Ω 的）：40 mA 时掉 0.19 V，AVDD 最坏 2.55 V，离手册下限 2.5 V 只差 0.05 V
- U4 发热（12-06 换成 TI LP5907MFX-1.5 后）：按 VBUS 5.25 V（USB 2.0 规定的上限，不出自本板的资料）、最坏输出 1.455 V、60 mA 算，功耗约 0.228 W，按 TI 手册 DBV 热阻 193.4 °C/W、50 °C 环境算结温约 94 °C（上限 125 °C）。TI 热参数表没写是什么测试板，表注指向 TI 的热参数应用笔记；按惯例这类表是 JEDEC 标准测试板（推断），这块两层小板上 U4 周围的铜不多，实际可能更热，没测。乐鑫板子的 U7 是从 3.3 V 降到 1.5 V（约 0.11 W），这块板从 5 V 降，热了一倍
- U4 输入余量（12-06 换 LP5907 后）：TI 手册推荐输入（VIN、VEN）最大 5.5 V，VBUS 按 USB 2.0 上限 5.25 V 算，余量 0.25 V（ME6211 手册写工作电压 2～6.0 V，原来余量 0.75 V）；插的充电器 / 电脑口输出高于 5.5 V、或插拔时的过冲，超出推荐范围（绝对最大 6 V），这块板没有加保护，没核实
- U4 输出电容（12-06 换 LP5907 后）：TI 手册 5.6 COUT 0.7～10 µF（Capacitance for stability）。板上 CAM_DVDD 是 C11 4.7 µF + C12 100 nF = 4.8 µF；摄像头模组上 DVDD 自带多少电容没核实，模组自带的电容加上板上的如果超过 10 µF，超出 TI 写的稳定范围
- 只从排针的 3V3 脚给板子供电、不插 USB 时，摄像头没有电（两颗稳压芯片接的是 VBUS）
- 并口 12 根线没做等长；PCLK、XCLK 只量了总长（判据 25 mm 是我定的）
- XCLK 用 esp32-camera 默认的 20 MHz，在 OV2640 手册 6～24 MHz 范围里；这是程序里的设置，板子不管
- 排线座两只固定脚（25、26）接地是我定的，图纸只写了 Fitting Nail
- 2 MB Quad PSRAM 够不够看用法：esp32-camera 说 CIF 以上的分辨率要 PSRAM；高分辨率 RGB、多帧缓冲、跑 AI 可能不够，那时换 N8R8（这张 GPIO 分配表不用改）
- 板子从 33.5 x 52.1 mm 变成 41.1 x 72.4 mm（排线座要靠板边），左排针 H1 不再在板边

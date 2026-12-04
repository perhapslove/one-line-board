# 运行报告：04-esp32s3-audio

> 这份报告由 `tools/olb.py` 自动生成，不要手改。每一行是一道闸门最近一次的结果。

- 一句话：在第 2 级那块 ESP32-S3 最小系统板的基础上，加上一个数字麦克风和一个带功放的喇叭输出，都走 I2S。
- 客户端：lceda-pro 4.1.123，HALF_OFFLINE 模式
- 最近一次运行：2026-12-04T22:51:54 开始，2026-12-04T22:52:24 结束；跑了这几步：shots
- 结论：**没有全部通过**（没过：['checks-pcb']；还没跑：[]）

| # | 步骤 | 结果 | 关键数字 | 证据 | 用时 | 时间 |
|---|---|---|---|---|---|---|
| 1 | detect<br>探测客户端 | 过 | cli=lceda-pro；version=4.1.123；mode=HALF_OFFLINE；connected=True；versionMatch=True |  | 1.1 秒 | 2026-12-04T22:50:38 |
| 2 | project<br>建工程 | 过 | previousProjectMovedTo=_raw/project-prev-20261204-225038；created=True；attempts=1；waitedForDefaultBoard_s=1；selfCreatedBoard=False；duplicateBoardRemoved=False；boards=1；schematic=Schematic1；pages=1；pcb=PCB1；projectFile=project/ESP32-S3音频板.eprj3 | `_raw/02-project-create.json` `_raw/02-project-context.json` `project/ESP32-S3音频板.eprj3` | 11.0 秒 | 2026-12-04T22:50:49 |
| 3 | place<br>放器件 | 过 | wanted=30；placed=30；replaced=0；errors=0；offGridPins=0 | `_raw/03-place.json` | 10.5 秒 | 2026-12-04T22:50:59 |
| 4 | wire<br>连线 | 过 | pins=173；wires=162；noConnect=11；failed=0；netsTable=173 | `_raw/04-wire.json` | 1.1 秒 | 2026-12-04T22:51:00 |
| 5 | erc<br>电气规则检查 ERC | 过 | violations=0；passed=True；saved=True | `_raw/05-erc.json` | 1.1 秒 | 2026-12-04T22:51:01 |
| 6 | gate1<br>关卡一：逐脚对账 | 过 | pins=173；mismatches=0；components=30；componentsWanted=30；lcscChecked=30；lcscMismatches=0 | `evidence/gate1-whole-board.txt` `outputs/netlist/netlist-jlceda.json` `outputs/netlist/pin-to-net.json` `outputs/schematic.png` | 0.6 秒 | 2026-12-04T22:51:02 |
| 7 | checks-sch<br>板级检查（原理图阶段） | 过 | checks=4；gate2-u2-symbol-vs-official=官方表解析出 41 脚 / 库符号 41 脚 / 一致 40 / 不一致 1（其中已登记 1，没登记 0）；gate2-u3-symbol-vs-official=U3（ics43434）：官方表解析出 6 脚 / 库符号 6 脚 / 一致 6 / 不一致 0（其中已登记 0，没登记 0）；gate2-u4-symbol-vs-official=U4（max98357a）：官方表解析出 17 脚 / 库符号 17 脚 / 一致 16 / 不一致 1（其中已登记 1，没登记 0）；i2s-wiring=I2S 接法检查：麦克风用 ['IO16', 'IO17', 'IO18']，功放用 ['IO35', 'IO36', 'IO37', 'IO38'] / 问题 0 个 | `evidence/gate2-u2-symbol-vs-official.txt` `evidence/gate2-u3-symbol-vs-official.txt` `evidence/gate2-u4-symbol-vs-official.txt` `evidence/check-i2s-wiring.txt` | 0.1 秒 | 2026-12-04T22:51:02 |
| 8 | pcb-import<br>原理图导入 PCB | 过 | components=30；componentsWanted=30；nets=49 | `_raw/07-pcb-import.json` | 3.1 秒 | 2026-12-04T22:51:05 |
| 9 | pcb-place<br>PCB 布局和板框 | 过 | moved=30；wanted=30；missingInLayout=0；notOnPcb=0；board_mm=33.53 x 66.04；cleared={"lines": 0, "vias": 0, "pours": 0, "outlines": 0}；keepoutsWanted=6；keepoutsMade=6 | `_raw/08-pcb-place.json` | 1.4 秒 | 2026-12-04T22:51:06 |
| 10 | route<br>自动布线 | 过 | engine=ultra-fast；attempts=1；state=completed；seconds=3；lines=551；vias=63；unrouted=0；gndLeftForPour=44；skipGnd=True | `_raw/09-route-1.json` | 4.8 秒 | 2026-12-04T22:51:11 |
| 11 | widen<br>电源线加粗 | 过 | powerNets=["3V3", "VBUS"]；changed=100；revertedSegments=30；necksKept=3；widths={"3V3@20": 45, "3V3@10": 6, "VBUS@10": 24, "VBUS@5": 3, "VBUS@20": 25}；clearanceErrorsLeft=0 | `_raw/10-widen.json` | 5.9 秒 | 2026-12-04T22:51:17 |
| 12 | pour<br>铺铜 | 过 | pours=2；copperRegions=2；ratlinesAfterPour=9 | `_raw/11-pour.json` | 1.6 秒 | 2026-12-04T22:51:19 |
| 13 | route-gnd<br>补布地线并重建铜皮 | 过 | ratlinesBefore=9；rerouted=True；state=completed；seconds=2；lines=719；vias=75；ratlines=0 | `_raw/12-route-gnd-before.json` `_raw/12-route-gnd.json` | 4.2 秒 | 2026-12-04T22:51:23 |
| 14 | drc<br>设计规则检查 DRC | 过 | rule=JLCPCB Capability(Two Layers Board)；passed=True；state=passed；total=0；ratlines=0；groupsWithErrors={}；onReopenedProject=True | `_raw/13-drc.json` `outputs/pcb-2d.png` | 9.8 秒 | 2026-12-04T22:51:33 |
| 15 | checks-pcb<br>板级检查（PCB 阶段） | **不过** | checks=2；antenna-keepout={"copperInAntennaZone": 0, "antennaOutsideBoard": true, "antennaStartsAboveBoardTopBy_mil": 2.69, "pass": true}；audio-layout={"micToAmp_mm": 21.61, "micToConnector_mm": 22.62, "spkTrackToMic_mm": 19.6, "spkThinOutsideNeck": 0, "spkWideSegments": 15, "holeOffset_mil": 0.17, "holeDiameter_mil": 15.75, "copperInHole": 0, "maxCapDistance_mm": 3.68, "problemCount": 1, "pass": false} | `evidence/check-antenna-keepout.json` `evidence/check-audio-layout.json` | 1.0 秒 | 2026-12-04T22:51:34 |
| 16 | export<br>导出生产文件 | 过 | files=7；missing=[]；exportErrors={}；gerberFiles=15；gerberDrillFiles=3；gerberOutline_mm=[33.528, 66.04]；bomLines=20；bomParts=30；pickAndPlaceRows=30；step_MB=20.8 | `_raw/14-export.json` `outputs/manufacturing/gerber.zip` `outputs/manufacturing/bom.xlsx` `outputs/manufacturing/bom.csv` `outputs/manufacturing/pick-and-place.xlsx` `outputs/manufacturing/pick-and-place.csv` `outputs/manufacturing/board-3d.step` `outputs/manufacturing/pcb-netlist.enet` | 11.5 秒 | 2026-12-04T22:51:53 |
| 17 | shots<br>截图 | 过 | schematic.png=1461 KB；pcb-2d.png=864 KB；pcb-3d.png=833 KB；cameraAdjustable=False | `outputs/schematic.png` `outputs/pcb-2d.png` `outputs/pcb-3d.png` | 28.0 秒 | 2026-12-04T22:52:22 |

`_raw/` 开头的证据是命令的原始返回，只留在本机（里面可能有本机路径），不进版本库。

## 没核实的地方（闸门全过也不代表这些没问题）

- 电路没仿真、没打样、没人复核，线是自动布的（极速布线引擎）
- （沿自第 3 级）极速布线引擎用的是它自己的布线规则，没有逐项核对它和 DRC 规则集是否一致；依据只是布完后 DRC 0 条
- （沿自第 3 级）极速引擎补布地线时不认铺出来的铜皮，接地除了铜皮还多连了很多段地线，没有清理。音频板上地线怎么走（模拟地、功放的大电流回路）没有懂的人看过
- （沿自第 2 级）Type-C 座（C2765186）的厂家图纸没核到，接口伸出板边 0.5 mm 是按封装外形定的
- （沿自第 2 级）轻触按键（C318884）内部哪两只脚相连没核到，所以只接了对角两只脚
- （沿自第 2 级）LED 的压降和亮度没核，限流电阻 1 kΩ 是保守取值
- ICS-43434 在 TDK 产品页上标的是 EOL（停产）。2026-12-04 立创商城还有 6196 颗；量产或以后补货要换料，替代料比对见 substitutes/
- ICS-43434 的手册是立创商城转存的厂家原件（TDK 官网两条下载地址返回 403、或要跑脚本），不是从 TDK 官网直接取的
- 麦克风的进音孔用的是元件库封装自带的 0.40 mm 不镀铜孔，比 TDK 手册推荐的最小 0.5 mm 小（板级检查 audio-layout 照实报了不过）；板厂钻孔有公差，孔做小了会挡住麦克风 0.375 mm 的进音口。TDK 的底部进音麦克风安装说明 AN-1003 没取到。三种开大孔的办法见 board.json 的 pcb._进音孔说明
- 不镀铜的 0.40 mm 孔板厂能不能做、公差多大，只靠 DRC 用的规则集「嘉立创双层板工艺能力」判，没有另查板厂的工艺说明
- 功放的元件库封装（C910544，TQFN-16 EP1.5）和 ADI 推荐焊盘图 90-0031 不一样：库里焊盘 0.25 x 0.60 mm、两排中心距 3.00 mm、中间散热焊盘 1.50 mm；ADI 推荐 0.30 x 0.80 mm、2.85 mm、1.23 mm。没有改封装（工具不支持改封装），焊得好不好没有依据
- 功放中间的散热焊盘只连了地，底下没有打散热过孔（工具不支持在焊盘里打过孔）；ADI 手册只写了「接到整片地上散热」
- 喇叭的大小没定：增益 6 dB 时满幅输出约 2.54 Vrms（按 ADI 手册的公式 2.1 dBV + 6 dB 算的），接 8 Ω 约 0.8 W、接 4 Ω 约 1.6 W，是我算的，没测；USB 口能给多大电流（Type-C 只接了 5.1 kΩ 下拉）和喇叭响时会不会把电压拉低，没测
- 功放输出没加磁珠和电容（ADI 手册说这颗是 filterless，不需要输出滤波）；喇叭线长了会不会超电磁辐射标准，没测
- 功放关断脚串了 2.2 kΩ：ADI 手册说只有功放电源比控制脚电压低时才需要（约 2 kΩ），这块板是为了「只从排针 3V3 供电、USB 没插」的情况加的，是我的判断；分压后关断脚约 3.2 V，用的是 3.3 V 的标称值，ESP32-S3 引脚的高电平最低是多少没核
- 「I2S 能接到任意 GPIO」：依据是乐鑫硬件设计指南里「外设信号经 GPIO 交换矩阵接到引脚」那句话和 ESP-IDF 的 I2S 说明，没有找到一句直接写「I2S 可以接任意 GPIO」的原文
- 喇叭插座 JST PH 2 脚（C131337）的厂家图纸没核，引脚号来自元件库；喇叭的正负极接反了只是相位反，不坏东西
- 麦克风离功放、离喇叭座的距离判据（15 mm）、去耦电容的距离判据（3 mm、5 mm）是我定的，不是官方数字
- 麦克风封装的第 3 脚（接地环）在元件库里是 4 段拼成的环，内径 ø1.125 mm、段间有约 0.2 mm 的缝；TDK 推荐焊盘图是一整圈、内径 ø1.025 mm。环是进音口的密封圈，有缝会不会漏声，没有依据

# 运行报告：03-esp32s3-sensors

> 这份报告由 `tools/olb.py` 自动生成，不要手改。每一行是一道闸门最近一次的结果。

- 一句话：在第 2 级那块 ESP32-S3 最小系统板的基础上，加上一颗温湿度传感器和一颗六轴运动传感器，都走 I2C。
- 客户端：lceda-pro 4.1.123，HALF_OFFLINE 模式
- 最近一次运行：2026-12-04T20:50:15 开始，2026-12-04T20:51:42 结束；从建工程开始整块重做（--fresh）
- 结论：**17 道闸门全部通过**

| # | 步骤 | 结果 | 关键数字 | 证据 | 用时 | 时间 |
|---|---|---|---|---|---|---|
| 1 | detect<br>探测客户端 | 过 | cli=lceda-pro；version=4.1.123；mode=HALF_OFFLINE；connected=True；versionMatch=True |  | 1.1 秒 | 2026-12-04T20:50:16 |
| 2 | project<br>建工程 | 过 | previousProjectMovedTo=_raw/project-prev-20261204-205016；created=True；attempts=1；waitedForDefaultBoard_s=1；selfCreatedBoard=False；duplicateBoardRemoved=False；boards=1；schematic=Schematic1；pages=1；pcb=PCB1；projectFile=project/ESP32-S3传感器板.eprj3 | `_raw/02-project-create.json` `_raw/02-project-context.json` `project/ESP32-S3传感器板.eprj3` | 11.0 秒 | 2026-12-04T20:50:27 |
| 3 | place<br>放器件 | 过 | wanted=30；placed=30；replaced=0；errors=0；offGridPins=0 | `_raw/03-place.json` | 10.3 秒 | 2026-12-04T20:50:37 |
| 4 | wire<br>连线 | 过 | pins=170；wires=158；noConnect=12；failed=0；netsTable=170 | `_raw/04-wire.json` | 1.1 秒 | 2026-12-04T20:50:38 |
| 5 | erc<br>电气规则检查 ERC | 过 | violations=0；passed=True；saved=True | `_raw/05-erc.json` | 1.1 秒 | 2026-12-04T20:50:39 |
| 6 | gate1<br>关卡一：逐脚对账 | 过 | pins=170；mismatches=0；components=30；componentsWanted=30；lcscChecked=30；lcscMismatches=0 | `evidence/gate1-whole-board.txt` `outputs/netlist/netlist-jlceda.json` `outputs/netlist/pin-to-net.json` `outputs/schematic.png` | 0.6 秒 | 2026-12-04T20:50:40 |
| 7 | checks-sch<br>板级检查（原理图阶段） | 过 | checks=4；gate2-u2-symbol-vs-official=官方表解析出 41 脚 / 库符号 41 脚 / 一致 40 / 不一致 1（其中已登记 1，没登记 0）；gate2-u3-symbol-vs-official=U3（aht20）：官方表解析出 6 脚 / 库符号 6 脚 / 一致 6 / 不一致 0（其中已登记 0，没登记 0）；gate2-u4-symbol-vs-official=U4（lsm6ds3tr-c）：官方表解析出 14 脚 / 库符号 14 脚 / 一致 14 / 不一致 0（其中已登记 0，没登记 0）；i2c-bus=I2C 总线检查：上拉 2/2 条合格 / 地址 0x38, 0x6a / 问题 0 个 | `evidence/gate2-u2-symbol-vs-official.txt` `evidence/gate2-u3-symbol-vs-official.txt` `evidence/gate2-u4-symbol-vs-official.txt` `evidence/check-i2c-bus.txt` | 0.1 秒 | 2026-12-04T20:50:40 |
| 8 | pcb-import<br>原理图导入 PCB | 过 | components=30；componentsWanted=30；nets=47 | `_raw/07-pcb-import.json` | 3.1 秒 | 2026-12-04T20:50:43 |
| 9 | pcb-place<br>PCB 布局和板框 | 过 | moved=30；wanted=30；missingInLayout=0；notOnPcb=0；board_mm=33.53 x 66.04；cleared={"lines": 0, "vias": 0, "pours": 0, "outlines": 0}；keepoutsWanted=7；keepoutsMade=7 | `_raw/08-pcb-place.json` | 1.4 秒 | 2026-12-04T20:50:45 |
| 10 | route<br>自动布线 | 过 | engine=ultra-fast；attempts=1；state=completed；seconds=2；lines=464；vias=40；unrouted=0；gndLeftForPour=40；skipGnd=True | `_raw/09-route-1.json` | 3.8 秒 | 2026-12-04T20:50:48 |
| 11 | widen<br>电源线加粗 | 过 | powerNets=["3V3", "VBUS"]；changed=103；revertedSegments=23；widths={"3V3@10": 20, "3V3@20": 64, "VBUS@20": 16, "VBUS@10": 3}；clearanceErrorsLeft=0 | `_raw/10-widen.json` | 6.3 秒 | 2026-12-04T20:50:55 |
| 12 | pour<br>铺铜 | 过 | pours=2；copperRegions=2；ratlinesAfterPour=10 | `_raw/11-pour.json` | 1.5 秒 | 2026-12-04T20:50:56 |
| 13 | route-gnd<br>补布地线并重建铜皮 | 过 | ratlinesBefore=10；rerouted=True；state=completed；seconds=2；lines=623；vias=53；ratlines=0 | `_raw/12-route-gnd-before.json` `_raw/12-route-gnd.json` | 4.1 秒 | 2026-12-04T20:51:00 |
| 14 | drc<br>设计规则检查 DRC | 过 | rule=JLCPCB Capability(Two Layers Board)；passed=True；state=passed；total=0；ratlines=0；groupsWithErrors={}；onReopenedProject=True | `_raw/13-drc.json` `outputs/pcb-2d.png` | 9.9 秒 | 2026-12-04T20:51:10 |
| 15 | checks-pcb<br>板级检查（PCB 阶段） | 过 | checks=2；antenna-keepout={"copperInAntennaZone": 0, "antennaOutsideBoard": true, "antennaStartsAboveBoardTopBy_mil": 2.69, "pass": true}；sensor-placement={"minDistanceToHeat_mm": 26.38, "maxCapDistance_mm": 3.46, "copperUnderSensor": 0, "problemCount": 0, "pass": true} | `evidence/check-antenna-keepout.json` `evidence/check-sensor-placement.json` | 0.9 秒 | 2026-12-04T20:51:11 |
| 16 | export<br>导出生产文件 | 过 | files=7；missing=[]；exportErrors={}；gerberFiles=15；gerberDrillFiles=3；gerberOutline_mm=[33.528, 66.04]；bomLines=19；bomParts=30；pickAndPlaceRows=30；step_MB=19.3 | `_raw/14-export.json` `outputs/manufacturing/gerber.zip` `outputs/manufacturing/bom.xlsx` `outputs/manufacturing/bom.csv` `outputs/manufacturing/pick-and-place.xlsx` `outputs/manufacturing/pick-and-place.csv` `outputs/manufacturing/board-3d.step` `outputs/manufacturing/pcb-netlist.enet` | 6.7 秒 | 2026-12-04T20:51:18 |
| 17 | shots<br>截图 | 过 | schematic.png=1290 KB；pcb-2d.png=808 KB；pcb-3d.png=814 KB；cameraAdjustable=False | `outputs/schematic.png` `outputs/pcb-2d.png` `outputs/pcb-3d.png` | 22.7 秒 | 2026-12-04T20:51:40 |

`_raw/` 开头的证据是命令的原始返回，只留在本机（里面可能有本机路径），不进版本库。

## 没核实的地方（闸门全过也不代表这些没问题）

- 电路没仿真、没打样、没人复核，线是自动布的（极速布线引擎）
- 极速布线引擎用的是它自己的布线规则，没有逐项核对它和 DRC 规则集是否一致；这次的依据只是布完后 DRC 0 条
- 极速引擎补布地线时不认铺出来的铜皮，接地除了铜皮还多连了一百多段地线，没有清理
- AHT20 的 10 µF 滤波电容接在串联电阻靠传感器的一侧，官方参考电路图上画在靠电源的一侧，是我的判断，没人复核
- （沿自第 2 级）Type-C 座（C2765186）的厂家图纸没核到，接口伸出板边 0.5 mm 是按封装外形定的
- （沿自第 2 级）轻触按键（C318884）内部哪两只脚相连没核到，所以只接了对角两只脚
- （沿自第 2 级）LED 的压降和亮度没核，限流电阻 1 kΩ 是保守取值
- I2C 规范原文（NXP UM10204）没取到（官网地址 404）；上升时间、低电平电压这几个数用的是 TI 应用报告 SLVA689A 里转述的
- 总线电容没有实测也没有估算依据；上拉取 4.7 kΩ 时 400 kHz 允许的总线电容约 75 pF，这块板线短、只挂两颗器件，我推断够用，没验证
- AHT20 官方引脚表在 PDF 里是图片，「官方」一侧是看图抄的，不是程序解析的
- AHT20 手册推荐焊盘图上两列焊盘之间标的 2.0 mm，我读作两列的中心距（把图放大后看的），没法从文字确认；按这个读法，库封装的焊盘大小和间距与厂家推荐的一致
- ST 的 LGA 焊盘设计建议（手册说在 st.com/mems 上）没有去取；LSM6DS3TR-C 的焊盘用的是元件库封装
- 两颗传感器都是底部焊盘（看不见焊点）的封装，手工烙铁焊不了，要贴片或热风；LGA-14 的焊接良率没有依据
- 六轴传感器离按键、板边多远才不受应力影响，没有核官方的摆放建议
- 温湿度传感器离发热件 20 mm、去耦电容 5 mm 以内这两个判据是我定的，不是官方数字；实际温升没测

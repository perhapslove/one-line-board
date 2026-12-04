# 运行报告：02-esp32s3-minimal

> 这份报告由 `tools/olb.py` 自动生成，不要手改。每一行是一道闸门最近一次的结果。

- 一句话：做一块 ESP32-S3 最小系统板：Type-C 供电和下载程序，有复位键和下载键，引出常用引脚。
- 客户端：lceda-pro 4.1.123，HALF_OFFLINE 模式
- 最近一次运行：2026-12-04T20:45:52 开始，2026-12-04T20:47:15 结束；从建工程开始整块重做（--fresh）
- 结论：**17 道闸门全部通过**

| # | 步骤 | 结果 | 关键数字 | 证据 | 用时 | 时间 |
|---|---|---|---|---|---|---|
| 1 | detect<br>探测客户端 | 过 | cli=lceda-pro；version=4.1.123；mode=HALF_OFFLINE；connected=True；versionMatch=True |  | 1.1 秒 | 2026-12-04T20:45:53 |
| 2 | project<br>建工程 | 过 | previousProjectMovedTo=_raw/project-prev-20261204-204553；created=True；attempts=1；waitedForDefaultBoard_s=1；selfCreatedBoard=False；duplicateBoardRemoved=False；boards=1；schematic=Schematic1；pages=1；pcb=PCB1；projectFile=project/ESP32-S3最小系统板.eprj3 | `_raw/02-project-create.json` `_raw/02-project-context.json` `project/ESP32-S3最小系统板.eprj3` | 11.2 秒 | 2026-12-04T20:46:05 |
| 3 | place<br>放器件 | 过 | wanted=22；placed=22；replaced=0；errors=0；offGridPins=0 | `_raw/03-place.json` | 8.6 秒 | 2026-12-04T20:46:13 |
| 4 | wire<br>连线 | 过 | pins=138；wires=131；noConnect=7；failed=0；netsTable=138 | `_raw/04-wire.json` | 1.1 秒 | 2026-12-04T20:46:14 |
| 5 | erc<br>电气规则检查 ERC | 过 | violations=0；passed=True；saved=True | `_raw/05-erc.json` | 1.1 秒 | 2026-12-04T20:46:15 |
| 6 | gate1<br>关卡一：逐脚对账 | 过 | pins=138；mismatches=0；components=22；componentsWanted=22；lcscChecked=22；lcscMismatches=0 | `evidence/gate1-whole-board.txt` `outputs/netlist/netlist-jlceda.json` `outputs/netlist/pin-to-net.json` `outputs/schematic.png` | 0.6 秒 | 2026-12-04T20:46:16 |
| 7 | checks-sch<br>板级检查（原理图阶段） | 过 | checks=1；gate2-u2-symbol-vs-official=官方表解析出 41 脚 / 库符号 41 脚 / 一致 40 / 不一致 1（其中已登记 1，没登记 0） | `evidence/gate2-symbol-vs-official.txt` | 0.0 秒 | 2026-12-04T20:46:16 |
| 8 | pcb-import<br>原理图导入 PCB | 过 | components=22；componentsWanted=22；nets=46 | `_raw/07-pcb-import.json` | 3.1 秒 | 2026-12-04T20:46:19 |
| 9 | pcb-place<br>PCB 布局和板框 | 过 | moved=22；wanted=22；missingInLayout=0；notOnPcb=0；board_mm=33.53 x 52.07；cleared={"lines": 0, "vias": 0, "pours": 0, "outlines": 0}；keepoutsWanted=4；keepoutsMade=4 | `_raw/08-pcb-place.json` | 1.3 秒 | 2026-12-04T20:46:20 |
| 10 | route<br>自动布线 | 过 | engine=ultra-fast；attempts=1；state=completed；seconds=2；lines=369；vias=25；unrouted=0；gndLeftForPour=31；skipGnd=True | `_raw/09-route-1.json` | 3.8 秒 | 2026-12-04T20:46:24 |
| 11 | widen<br>电源线加粗 | 过 | powerNets=["3V3", "VBUS"]；changed=64；revertedSegments=10；widths={"3V3@20": 35, "3V3@10": 5, "VBUS@20": 19, "VBUS@10": 5}；clearanceErrorsLeft=0 | `_raw/10-widen.json` | 6.1 秒 | 2026-12-04T20:46:30 |
| 12 | pour<br>铺铜 | 过 | pours=2；copperRegions=2；ratlinesAfterPour=2 | `_raw/11-pour.json` | 1.5 秒 | 2026-12-04T20:46:32 |
| 13 | route-gnd<br>补布地线并重建铜皮 | 过 | ratlinesBefore=2；rerouted=True；state=completed；seconds=1；lines=476；vias=31；ratlines=0 | `_raw/12-route-gnd-before.json` `_raw/12-route-gnd.json` | 3.1 秒 | 2026-12-04T20:46:35 |
| 14 | drc<br>设计规则检查 DRC | 过 | rule=JLCPCB Capability(Two Layers Board)；passed=True；state=passed；total=0；ratlines=0；groupsWithErrors={}；onReopenedProject=True | `_raw/13-drc.json` `outputs/pcb-2d.png` | 9.9 秒 | 2026-12-04T20:46:45 |
| 15 | checks-pcb<br>板级检查（PCB 阶段） | 过 | checks=1；antenna-keepout={"copperInAntennaZone": 0, "antennaOutsideBoard": true, "antennaStartsAboveBoardTopBy_mil": 2.69, "pass": true} | `evidence/check-antenna-keepout.json` | 0.5 秒 | 2026-12-04T20:46:45 |
| 16 | export<br>导出生产文件 | 过 | files=7；missing=[]；exportErrors={}；gerberFiles=15；gerberDrillFiles=3；gerberOutline_mm=[33.528, 52.07]；bomLines=15；bomParts=22；pickAndPlaceRows=22；step_MB=15.7 | `_raw/14-export.json` `outputs/manufacturing/gerber.zip` `outputs/manufacturing/bom.xlsx` `outputs/manufacturing/bom.csv` `outputs/manufacturing/pick-and-place.xlsx` `outputs/manufacturing/pick-and-place.csv` `outputs/manufacturing/board-3d.step` `outputs/manufacturing/pcb-netlist.enet` | 5.9 秒 | 2026-12-04T20:46:51 |
| 17 | shots<br>截图 | 过 | schematic.png=1129 KB；pcb-2d.png=872 KB；pcb-3d.png=897 KB；cameraAdjustable=False | `outputs/schematic.png` `outputs/pcb-2d.png` `outputs/pcb-3d.png` | 22.7 秒 | 2026-12-04T20:47:14 |

`_raw/` 开头的证据是命令的原始返回，只留在本机（里面可能有本机路径），不进版本库。

## 没核实的地方（闸门全过也不代表这些没问题）

- 电路没仿真、没打样、没人复核，线是自动布的
- Type-C 座（C2765186）的厂家图纸没核到，接口伸出板边 0.5 mm 是按封装外形定的
- 轻触按键（C318884）内部哪两只脚相连没核到，所以只接了对角两只脚
- LED 的压降和亮度没核，限流电阻 1 kΩ 是保守取值

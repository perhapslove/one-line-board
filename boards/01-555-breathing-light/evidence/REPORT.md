# 运行报告：01-555-breathing-light

> 这份报告由 `tools/olb.py` 自动生成，不要手改。每一行是一道闸门最近一次的结果。

- 一句话：请先安装并使用嘉立创EDA CLI Skill，做一块锂电池供电的 555 呼吸灯板，要能 Type-C 充电。
- 客户端：lceda-pro 4.1.123，HALF_OFFLINE 模式
- 最近一次运行：2026-12-04T18:37:10 开始，2026-12-04T18:38:56 结束；从建工程开始整块重做（--fresh）
- 结论：**17 道闸门全部通过**

| # | 步骤 | 结果 | 关键数字 | 证据 | 用时 | 时间 |
|---|---|---|---|---|---|---|
| 1 | detect<br>探测客户端 | 过 | cli=lceda-pro；version=4.1.123；mode=HALF_OFFLINE；connected=True；versionMatch=True |  | 1.1 秒 | 2026-12-04T18:37:12 |
| 2 | project<br>建工程 | 过 | previousProjectMovedTo=_raw/project-prev-20261204-183712；created=True；attempts=1；waitedForDefaultBoard_s=1；selfCreatedBoard=False；duplicateBoardRemoved=False；boards=1；schematic=Schematic1；pages=1；pcb=PCB1；projectFile=project/锂电555呼吸灯练习.eprj3 | `_raw/02-project-create.json` `_raw/02-project-context.json` `project/锂电555呼吸灯练习.eprj3` | 11.2 秒 | 2026-12-04T18:37:23 |
| 3 | place<br>放器件 | 过 | wanted=29；placed=29；replaced=0；errors=0；offGridPins=0 | `_raw/03-place.json` | 10.4 秒 | 2026-12-04T18:37:33 |
| 4 | wire<br>连线 | 过 | pins=88；wires=85；noConnect=3；failed=0；netsTable=88 | `_raw/04-wire.json` | 1.1 秒 | 2026-12-04T18:37:34 |
| 5 | erc<br>电气规则检查 ERC | 过 | violations=0；passed=True；saved=True | `_raw/05-erc.json` | 1.1 秒 | 2026-12-04T18:37:35 |
| 6 | gate1<br>关卡一：逐脚对账 | 过 | pins=88；mismatches=0；components=29；componentsWanted=29；lcscChecked=29；lcscMismatches=0 | `evidence/gate1-whole-board.txt` `outputs/netlist/netlist-jlceda.json` `outputs/netlist/pin-to-net.json` `outputs/schematic.png` | 0.6 秒 | 2026-12-04T18:37:36 |
| 7 | checks-sch<br>板级检查（原理图阶段） | 过 | checks=0<br>这块板没有配这一阶段的检查 |  | 0.0 秒 | 2026-12-04T18:37:36 |
| 8 | pcb-import<br>原理图导入 PCB | 过 | components=29；componentsWanted=29；nets=23 | `_raw/07-pcb-import.json` | 3.1 秒 | 2026-12-04T18:37:39 |
| 9 | pcb-place<br>PCB 布局和板框 | 过 | moved=29；wanted=29；missingInLayout=0；notOnPcb=0；board_mm=45.72 x 27.94；cleared={"lines": 0, "vias": 0, "pours": 0, "outlines": 0} | `_raw/08-pcb-place.json` | 1.3 秒 | 2026-12-04T18:37:40 |
| 10 | route<br>自动布线 | 过 | attempts=1；state=completed；seconds=22；lines=285；vias=11；unrouted=0；gndLeftForPour=0；skipGnd=False | `_raw/09-route-1.json` | 23.8 秒 | 2026-12-04T18:38:04 |
| 11 | widen<br>电源线加粗 | 过 | powerNets=0<br>这块板没有配要加粗的电源网络，全板一种线宽 |  | 0.0 秒 | 2026-12-04T18:38:04 |
| 12 | pour<br>铺铜 | 过 | pours=2；copperRegions=2；ratlinesAfterPour=1 | `_raw/11-pour.json` | 1.5 秒 | 2026-12-04T18:38:06 |
| 13 | route-gnd<br>补布地线并重建铜皮 | 过 | ratlinesBefore=1；rerouted=True；state=completed；seconds=1；lines=285；vias=11；ratlines=0；ratlinesInSession=1；recheckedAfterReopen=True | `_raw/12-route-gnd-before.json` `_raw/12-route-gnd.json` `_raw/12-route-gnd-recheck.json` | 10.2 秒 | 2026-12-04T18:38:16 |
| 14 | drc<br>设计规则检查 DRC | 过 | rule=JLCPCB Capability(Two Layers Board)；passed=True；state=passed；total=0；ratlines=0；groupsWithErrors={}；onReopenedProject=True | `_raw/13-drc.json` `outputs/pcb-2d.png` | 10.3 秒 | 2026-12-04T18:38:26 |
| 15 | checks-pcb<br>板级检查（PCB 阶段） | 过 | checks=0<br>这块板没有配这一阶段的检查 |  | 0.0 秒 | 2026-12-04T18:38:26 |
| 16 | export<br>导出生产文件 | 过 | files=7；missing=[]；exportErrors={}；gerberFiles=15；gerberDrillFiles=3；gerberOutline_mm=[45.72, 27.94]；bomLines=18；bomParts=29；pickAndPlaceRows=29；step_MB=21.5 | `_raw/14-export.json` `outputs/manufacturing/gerber.zip` `outputs/manufacturing/bom.xlsx` `outputs/manufacturing/bom.csv` `outputs/manufacturing/pick-and-place.xlsx` `outputs/manufacturing/pick-and-place.csv` `outputs/manufacturing/board-3d.step` `outputs/manufacturing/pcb-netlist.enet` | 5.9 秒 | 2026-12-04T18:38:32 |
| 17 | shots<br>截图 | 过 | schematic.png=989 KB；pcb-2d.png=866 KB；pcb-3d.png=581 KB；cameraAdjustable=False | `outputs/schematic.png` `outputs/pcb-2d.png` `outputs/pcb-3d.png` | 22.5 秒 | 2026-12-04T18:38:55 |

`_raw/` 开头的证据是命令的原始返回，只留在本机（里面可能有本机路径），不进版本库。

## 没核实的地方（闸门全过也不代表这些没问题）

- 电路没仿真、没打样、没人复核
- 阈值、公式等参数没有对着官方手册核（见 README 第 3 节标「没核实」的地方）
- 电池插座 J2 的正负极要对着实物电池核

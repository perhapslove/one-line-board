# 运行报告：06-esp32s3-motor

> 这份报告由 `tools/olb.py` 自动生成，不要手改。每一行是一道闸门最近一次的结果。

- 一句话：在第 2 级那块 ESP32-S3 最小系统板的基础上，加上驱动两路小直流电机和两路舵机的能力，电机和舵机用单独的一路电源输入。
- 客户端：lceda-pro 4.1.123，HALF_OFFLINE 模式
- 最近一次运行：2026-12-05T11:22:19 开始，2026-12-05T11:24:22 结束；跑了这几步：pcb-place、route、widen、pour、route-gnd、drc、checks-pcb、export、shots
- 结论：**17 道闸门全部通过**

| # | 步骤 | 结果 | 关键数字 | 证据 | 用时 | 时间 |
|---|---|---|---|---|---|---|
| 1 | detect<br>探测客户端 | 过 | cli=lceda-pro；version=4.1.123；mode=HALF_OFFLINE；connected=True；versionMatch=True |  | 1.1 秒 | 2026-12-05T11:14:03 |
| 2 | project<br>建工程 | 过 | previousProjectMovedTo=_raw/project-prev-20261205-111403；created=True；attempts=1；waitedForDefaultBoard_s=1；selfCreatedBoard=False；duplicateBoardRemoved=False；boards=1；schematic=Schematic1；pages=1；pcb=PCB1；projectFile=project/ESP32-S3电机驱动板.eprj3 | `_raw/02-project-create.json` `_raw/02-project-context.json` `project/ESP32-S3电机驱动板.eprj3` | 11.1 秒 | 2026-12-05T11:14:14 |
| 3 | place<br>放器件 | 过 | wanted=45；placed=45；replaced=0；errors=0；offGridPins=0 | `_raw/03-place.json` | 12.5 秒 | 2026-12-05T11:14:27 |
| 4 | wire<br>连线 | 过 | pins=207；wires=200；noConnect=7；failed=0；netsTable=207 | `_raw/04-wire.json` | 1.1 秒 | 2026-12-05T11:14:28 |
| 5 | erc<br>电气规则检查 ERC | 过 | violations=0；passed=True；saved=True | `_raw/05-erc.json` | 1.2 秒 | 2026-12-05T11:14:29 |
| 6 | gate1<br>关卡一：逐脚对账 | 过 | pins=207；mismatches=0；components=45；componentsWanted=45；lcscChecked=45；lcscMismatches=0 | `evidence/gate1-whole-board.txt` `outputs/netlist/netlist-jlceda.json` `outputs/netlist/pin-to-net.json` `outputs/schematic.png` | 0.6 秒 | 2026-12-05T11:14:30 |
| 7 | checks-sch<br>板级检查（原理图阶段） | 过 | checks=6；gate2-u2-symbol-vs-official=官方表解析出 41 脚 / 库符号 41 脚 / 一致 40 / 不一致 1（其中已登记 1，没登记 0）；gate2-u3-symbol-vs-official=过：U3 库符号对官方引脚表 17/17 一致，封装出入都已登记；gate2-q1-symbol-vs-official=过：Q1 库符号对官方引脚表 8/8 一致；gate2-j2-symbol-vs-official=过：J2 库符号对官方引脚表 2/2 一致，封装出入都已登记；gate2-j5-symbol-vs-official=过：J5 库符号对官方引脚表 3/3 一致，封装出入都已登记；motor-wiring=电机驱动板接法检查：问题 0 个；总电流 6.294 A；每路电机限流最大 1.144 A；Q1 结温 81/134 °C；DRV8833 结温 123 °C | `evidence/gate2-u2-symbol-vs-official.txt` `evidence/gate2-u3-symbol-vs-official.txt` `evidence/gate2-q1-symbol-vs-official.txt` `evidence/gate2-j2-symbol-vs-official.txt` `evidence/gate2-j5-symbol-vs-official.txt` `evidence/check-motor-wiring.txt` | 0.1 秒 | 2026-12-05T11:14:30 |
| 8 | pcb-import<br>原理图导入 PCB | 过 | components=45；componentsWanted=45；nets=60 | `_raw/07-pcb-import.json` | 3.1 秒 | 2026-12-05T11:14:33 |
| 9 | pcb-place<br>PCB 布局和板框 | 过 | moved=45；wanted=45；missingInLayout=0；notOnPcb=0；board_mm=71.12 x 52.07；cleared={"lines": 0, "vias": 4, "pours": 0, "outlines": 1}；keepoutsWanted=6；keepoutsMade=6；footprintVias=0；footprintViasNetted=0；footprintViasLeftEmpty=0 | `_raw/08-pcb-place.json` `_raw/08-pcb-place-fpvias.json` | 7.6 秒 | 2026-12-05T11:22:26 |
| 10 | route<br>自动布线 | 过 | engine=ultra-fast；attempts=1；state=completed；seconds=4；lines=654；vias=50；unrouted=0；gndLeftForPour=47；skipGnd=True；footprintVias=0；footprintViasNetted=0；footprintViasLeftEmpty=0 | `_raw/09-route-1.json` `_raw/09-route-fpvias.json` | 6.4 秒 | 2026-12-05T11:22:33 |
| 11 | widen<br>电源线加粗 | 过 | powerNets=["3V3", "VBUS"]；changed=83；revertedSegments=20；necksKept=1；widths={"3V3@20": 43, "3V3@10": 15, "3V3@5": 1, "VBUS@20": 20, "VBUS@10": 5}；clearanceErrorsLeft=0 | `_raw/10-widen.json` | 10.5 秒 | 2026-12-05T11:22:43 |
| 12 | pour<br>铺铜 | 过 | pours=2；copperRegions=2；ratlinesAfterPour=2；footprintVias=0；footprintViasNetted=0；footprintViasLeftEmpty=0；viasWanted=10；viasMade=10；viasRemovedFirst=0 | `_raw/11-pour.json` | 2.1 秒 | 2026-12-05T11:22:45 |
| 13 | route-gnd<br>补布地线并重建铜皮 | 过 | ratlinesBefore=2；rerouted=True；state=completed；seconds=51；lines=833；vias=73；ratlines=0 | `_raw/12-route-gnd-before.json` `_raw/12-route-gnd.json` | 53.3 秒 | 2026-12-05T11:23:39 |
| 14 | drc<br>设计规则检查 DRC | 过 | rule=JLCPCB Capability(Two Layers Board)；passed=True；state=passed；total=0；ratlines=0；groupsWithErrors={}；onReopenedProject=True | `_raw/13-drc.json` `outputs/pcb-2d.png` | 10.7 秒 | 2026-12-05T11:23:49 |
| 15 | checks-pcb<br>板级检查（PCB 阶段） | 过 | checks=2；antenna-keepout={"copperInAntennaZone": 0, "antennaOutsideBoard": true, "antennaStartsAboveBoardTopBy_mil": 2.69, "pass": true}；motor-layout={"tooThinSegments": 0, "requiredWidth_mil": {"VM_IN": 98.33, "M_AOUT1": 9.42, "M_AOUT2": 9.42, "M_BOUT1": 9.42, "M_BOUT2": 9.42, "M_AISEN": 9.42, "M_BISEN": 9.42, "VM（负载总和）": 98.44}, "thermal": {"epCenter": [2100, 1150], "epHalf_mil": [53.95, 53.95], "metalHalf_mil": [66.93, 98.43], "viasInEp": 8, "viasInMetal": 14, "holes_mil": [11.8, 12], "allViasOnBoard": 77, "gndViasOnBoard": 27, "bottomCopper": {"solid": 14, "spokeOrEdge": 0, "notTouching": 0, "sample": [{"at": [2100, 1195], "bottomSolid": true, "bottomEdge_mil": 97.95, "touches": true}, {"at": [2100, 1105], "bottomSolid": true, "bottomEdge_mil": 97.95, "touches": true}, {"at": [2145, 1150], "bottomSolid": true, "bottomEdge_mil": 52.95, "touches": true}, {"at": [2055, 1150], "bottomSolid": true, "bottomEdge_mil": 61.88, "touches": true}]}, "sanityCornersBottomCopper": [false, true, false, true]}, "zone": {"outside": [], "inside": []}, "returnPaths_mm": {"U3.13": 24.98, "U3.17": 23.46, "R9.2": 14.55, "R10.2": 24.88, "C6.2": 23.35, "C7.2": 24.97, "J5.3": 31.18, "J6.3": 28.13}, "decouple_mm": {"C8→U3.12": 2.98, "C9→U3.11": 3.49, "C10→U3.14": 3.26, "R9→U3.3": 4.36, "R10→U3.6": 4.36, "C6→U3.12": 22.03}, "edge": {"J2": {"gap_mil": 5.42, "bbox": [2494.21, 98.15, 2799.58, 501.85]}, "J3": {"gap_mil": 5.42, "bbox": [2494.21, 598.15, 2799.58, 1001.85]}, "J4": {"gap_mil": 5.42, "bbox": [2494.21, 1298.15, 2799.58, 1701.85]}}, "problemCount": 0, "pass": true} | `evidence/check-antenna-keepout.json` `evidence/check-motor-layout.json` | 1.0 秒 | 2026-12-05T11:23:50 |
| 16 | export<br>导出生产文件 | 过 | files=7；missing=[]；exportErrors={}；gerberFiles=15；gerberDrillFiles=3；gerberOutline_mm=[71.12, 52.07]；bomLines=24；bomParts=45；pickAndPlaceRows=45；step_MB=26.9 | `_raw/14-export.json` `outputs/manufacturing/gerber.zip` `outputs/manufacturing/bom.xlsx` `outputs/manufacturing/bom.csv` `outputs/manufacturing/pick-and-place.xlsx` `outputs/manufacturing/pick-and-place.csv` `outputs/manufacturing/board-3d.step` `outputs/manufacturing/pcb-netlist.enet` | 8.1 秒 | 2026-12-05T11:23:58 |
| 17 | shots<br>截图 | 过 | schematic.png=1402 KB；pcb-2d.png=1289 KB；pcb-3d.png=1008 KB；cameraAdjustable=False | `outputs/schematic.png` `outputs/pcb-2d.png` `outputs/pcb-3d.png` | 22.6 秒 | 2026-12-05T11:24:21 |

`_raw/` 开头的证据是命令的原始返回，只留在本机（里面可能有本机路径），不进版本库。

## 没核实的地方（闸门全过也不代表这些没问题）

- 电路没仿真、没打样、没人复核，线是自动布的（极速布线引擎）
- （沿自第 3 级）极速布线引擎的布线规则只对齐了 DRC 的两项间距，别的规则项没有逐项核对；依据只是布完后 DRC 0 条
- （沿自第 3 级）极速引擎补布地线时不认铺出来的铜皮，接地除了铜皮还多连了很多段地线，没有清理
- （沿自第 2 级）Type-C 座（C2765186）的厂家图纸没核到，接口伸出板边 0.5 mm 是按封装外形定的
- （沿自第 2 级）轻触按键（C318884）内部哪两只脚相连没核到，所以只接了对角两只脚
- （沿自第 2 级）LED1、LED2 的压降和亮度没核，限流电阻 1 kΩ 是保守取值
- （沿自第 2 级的料）C5（1 µF，C28323）第 5 级查时立创商城库存 0，这次没再查、没换
- 舵机的电流只核到 TowerPro 官网 SG90 页面评论区里 admin 的一句回答「about 0.5A – 2A」和「Voltages from 4.8V – 6V are fine」，规格栏只写了 4.8 V，没有堵转电流的正式规格；取的那一页标题是 SG90 Digital。别的牌子、大一号的舵机（比如 MG996R 一类）堵转电流大得多，这块板没按它们算
- 舵机信号脚接受 3.3 V 的高电平没核到（TowerPro 没给输入门限）
- IPC-2221 的线宽公式和常数（外层 k = 0.048）没取到 IPC 原文（要付费），用的是行业里流传的拟合式；温升 20 °C 是我定的
- 线宽只按直流（最坏同时堵转）算，PWM 纹波电流在储能电容和驱动芯片之间那一段的发热没算进线宽
- DRV8833 的热阻 40.5 °C/W 是 TI 按 JEDEC 四层板测的，这块是两层小板，实际更大；两路一直按限流最大值堵着时，算出的结温 122～123 °C 离我定的 125 °C 很近，RθJA 超过约 54 °C/W 就会碰到 150 °C 热关断（芯片会自己关断并拉低 nFAULT）
- AO4485 的热阻 75 °C/W 是 AOS 在 1 平方英寸 2 盎司铜上测的，这块板上那颗管子下面的铜没那么多，实际会更热；四路一直堵着时算出约 134 °C（上限 150 °C）
- 库封装和 TI 推荐焊盘图有两处出入：信号焊盘长 1.30 对 1.5 mm；散热焊盘 2.74 mm 见方对 TI 露铜 2.46 x 2.31 mm。散热焊盘的锡膏开窗按库封装出，过大可能让芯片浮起或连锡，没核
- 散热过孔没做塞孔或盖油（TI 注 10 建议 vias under paste 要 filled, plugged or tented），过孔开在散热焊盘里，焊接时锡可能顺着孔流走；下单时可以选过孔塞油，或请人在界面里改
- 采样电阻 0.22 Ω：短路时电流冲到 OCP 的几微秒里，xISEN 可能超过绝对最大 0.5 V（TI 自己的例子也用 0.2 Ω），没核
- AOS 的 SOIC-8 引脚图上没印脚号，1～3 S、4 G、5～8 D 是看图按通用编号读的
- 伍尔特端子进线口朝哪一面：图纸没有文字说明，按侧视图推断在离针较远的一面；布局时按这个推断摆，没核实
- 两路电源共地：电机电源接反、而且电机电源的负极和电脑（USB 那头）的地本来就是连着的（比如同一个插线板上接地的适配器），防反接管拦不住这条地回路，没做处理
- 兴飞排针、建涛指示灯的资料是立创商城挂的图纸 / 承认书，没去厂家官网找；松下电解电容、国巨电阻官网取不到，用的也是立创商城挂的厂家原件
- 电机最大电流按限流算（每路约 0.72～1.14 A）：要带更大的电机得把 R9、R10 换小，那时总电流、线宽、端子、Q1 发热都要重算

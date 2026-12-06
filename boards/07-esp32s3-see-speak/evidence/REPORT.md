# 运行报告：07-esp32s3-see-speak

> 这份报告由 `tools/olb.py` 自动生成，不要手改。每一行是一道闸门最近一次的结果。

- 一句话：ESP32-S3 模组 + DVP 摄像头排线座 + 数字麦克风 + I2S 功放和喇叭座 + 单节锂电池充电 + USB Type-C。能用电池独立工作，插 USB 时边用边充。
- 客户端：lceda-pro 4.1.126，HALF_OFFLINE 模式
- 最近一次运行：2026-12-06T12:02:08 开始，2026-12-06T12:02:19 结束；跑了这几步：place、wire、erc、gate1、checks-sch
- 结论：**没有全部通过**（没过：[]；还没跑：['pcb-import', 'pcb-place', 'route', 'widen', 'pour', 'route-gnd', 'drc', 'checks-pcb', 'export', 'shots']）

| # | 步骤 | 结果 | 关键数字 | 证据 | 用时 | 时间 |
|---|---|---|---|---|---|---|
| 1 | detect<br>探测客户端 | 过 | cli=lceda-pro；version=4.1.126；mode=HALF_OFFLINE；connected=True；versionMatch=True |  | 1.1 秒 | 2026-12-06T12:01:14 |
| 2 | project<br>建工程 | 过 | created=True；attempts=1；waitedForDefaultBoard_s=1；selfCreatedBoard=False；duplicateBoardRemoved=False；boards=1；schematic=Schematic1；pages=1；pcb=PCB1；projectFile=project/ESP32-S3会看会说小设备板.eprj3 | `_raw/02-project-create.json` `_raw/02-project-context.json` `project/ESP32-S3会看会说小设备板.eprj3` | 11.3 秒 | 2026-12-06T12:01:25 |
| 3 | place<br>放器件 | 过 | wanted=69；placed=69；replaced=69；errors=0；offGridPins=0 | `_raw/03-place.json` | 5.6 秒 | 2026-12-06T12:02:14 |
| 4 | wire<br>连线 | 过 | pins=279；wires=250；noConnect=29；failed=0；netsTable=279 | `_raw/04-wire.json` | 1.2 秒 | 2026-12-06T12:02:15 |
| 5 | erc<br>电气规则检查 ERC | 过 | violations=0；passed=True；saved=True | `_raw/05-erc.json` | 1.2 秒 | 2026-12-06T12:02:16 |
| 6 | gate1<br>关卡一：逐脚对账 | 过 | pins=279；mismatches=0；components=69；componentsWanted=69；lcscChecked=69；lcscMismatches=0 | `evidence/gate1-whole-board.txt` `outputs/netlist/netlist-jlceda.json` `outputs/netlist/pin-to-net.json` `outputs/schematic.png` | 0.8 秒 | 2026-12-06T12:02:17 |
| 7 | checks-sch<br>板级检查（原理图阶段） | 过 | checks=16；gate2-u2-symbol-vs-official=官方表解析出 41 脚 / 库符号 41 脚 / 一致 40 / 不一致 1（其中已登记 1，没登记 0）；gate2-j2-symbol-vs-official=J2（afc01）：官方表解析出 26 脚 / 库符号 26 脚 / 一致 26 / 不一致 0（其中已登记 0，没登记 0） / 封装对图纸问题 0 个；gate2-u3-symbol-vs-official=U3（me6211）：官方表解析出 5 脚 / 库符号 5 脚 / 一致 5 / 不一致 0（其中已登记 0，没登记 0）；gate2-u4-symbol-vs-official=U4（me6211）：官方表解析出 5 脚 / 库符号 5 脚 / 一致 5 / 不一致 0（其中已登记 0，没登记 0）；camera-connector=排线座逐脚核对：J2 24 脚，一致 24，不一致 0 / 两份官方脚定义一致 24/24 / 问题 0 个；gate2-u8-symbol-vs-official=U8（max98357a）：官方表解析出 17 脚 / 库符号 17 脚 / 一致 16 / 不一致 1（其中已登记 1，没登记 0）；gate2-u5-symbol-vs-official=过：U5 库符号对官方引脚表 13/17 一致，封装出入都已登记；gate2-u7-symbol-vs-official=过：U7 库符号对官方引脚表 15/15 一致，封装出入都已登记；gate2-l1-symbol-vs-official=过：L1 库符号对官方引脚表 2/2 一致，封装出入都已登记；gate2-u6-symbol-vs-official=过：U6 库符号对官方引脚表 6/6 一致；gate2-q1-symbol-vs-official=过：Q1 库符号对官方引脚表 6/6 一致；gate2-j3-symbol-vs-official=过：J3 库符号对官方引脚表 2/2 一致，封装出入都已登记；gate2-sw3-symbol-vs-official=过：SW3 库符号对官方引脚表 4/4 一致，封装出入都已登记；gate2-j4-symbol-vs-official=过：J4 库符号对官方引脚表 2/2 一致，封装出入都已登记；gate2-u9-symbol-vs-official=过：U9 库符号对官方引脚表 4/5 一致，封装出入都已登记；see-speak-wiring=会看会说板接法检查：问题 0 个；3V3 0.6252 A；最坏电池电流 1.3116 A（SYS 最低 2.732 V）；DW01A 起跳 2.031 A；TPS63020 峰值 1.004 A；快充 0.395～0.492 A；BQ24074 结温 96.2 °C | `evidence/gate2-u2-symbol-vs-official.txt` `evidence/gate2-j2-symbol-vs-official.txt` `evidence/gate2-u3-symbol-vs-official.txt` `evidence/gate2-u4-symbol-vs-official.txt` `evidence/check-camera-connector.txt` `evidence/gate2-u8-symbol-vs-official.txt` `evidence/gate2-u5-symbol-vs-official.txt` `evidence/gate2-u7-symbol-vs-official.txt` `evidence/gate2-l1-symbol-vs-official.txt` `evidence/gate2-u6-symbol-vs-official.txt` `evidence/gate2-q1-symbol-vs-official.txt` `evidence/gate2-j3-symbol-vs-official.txt` `evidence/gate2-sw3-symbol-vs-official.txt` `evidence/gate2-j4-symbol-vs-official.txt` `evidence/gate2-u9-symbol-vs-official.txt` `evidence/check-see-speak-wiring.txt` | 0.4 秒 | 2026-12-06T12:02:17 |

`_raw/` 开头的证据是命令的原始返回，只留在本机（里面可能有本机路径），不进版本库。

## 没核实的地方（闸门全过也不代表这些没问题）

- 电路没仿真、没打样、没人复核，线是自动布的（极速布线引擎）；电池供电、边用边充都没上电试过
- （沿自第 3 级）极速布线引擎的布线规则只对齐了 DRC 的两项间距，别的规则项没有逐项核对；依据只是布完后 DRC 0 条
- （沿自第 3 级）极速引擎补布地线时不认铺出来的铜皮，接地除了铜皮还多连了很多段地线，没有清理
- 官方资料：风华 1206CG104J500NT、长江微电 FHD4020S、迪浦 DW01A、富芯森美 FS8205A、JST PH、首韩 MSK12C02 这 6 份手册是立创商城给料号挂的厂家 PDF（海外站接口 pdfUrl），不是从厂家官网直接取的
- BQ24074：手册引脚图写的是 RGT0016B 封装，推荐焊盘图只有 RGT0016C，B、C 差在哪手册没写；库封装按 C 版核，两列焊盘中心距 3.0 对 2.8 mm、焊盘长 0.85 对 0.6 mm（多出的在外端）
- BQ24074 结温约 96 °C 是用 TI 的 JEDEC 热阻 44.5 °C/W 算的；这是两层小板，散热焊盘下只有 4 个 0.3 mm 过孔，实际会更热，没测。芯片超过 125 °C 会自己降充电电流（TI 叫 thermal regulation），不会烧，但充得慢
- TPS63020：PS/SYNC 接高 = 一直强制 PWM（照 TI Figure 7），轻负载效率比省电模式低，待机电流会大一些，没算多大；负载突变时 3V3 往下掉多少没仿真
- TPS63020 散热焊盘里只放了 3 个 0.3 mm 过孔（TI 推荐图 15 个 0.2 mm），按损耗约 0.37 W 算不是瓶颈（推断）
- 电感 FHD4020S-1R5MT、拨动开关 MSK12C02、JST 插座、麦克风的库封装和厂家推荐焊盘有出入（焊盘偏大或孔偏大、麦克风接地环分 4 段），工具改不了库封装，都登记在关卡二的 --allow-fp 里
- 麦克风：Syntiant 手册只给了 1.8 V 供电时的电流，3.3 V 时的电流是按电压比例推的（约 4 mA）；接地环分 4 段对声学密封有没有影响没核
- 麦克风的进音孔 ø0.65 mm 是元件库封装自带的挖孔；机壳开孔（Syntiant 推荐 1.0～1.5 mm）和垫圈不在这块板的范围里
- 电池：板上没有 NTC，BQ24074 的 TS 脚接 10 kΩ 到地，充电时不看电池温度；电池插座反接没有保护（BQ24074 的 BAT 脚绝对最大值 -0.3 V），只靠丝印 + / - 和 README 提醒；JST PH 线序各家电池不统一
- 电池放到 2.5～3.0 V 之间时 DW01A 还没断（过放门限 2.4～2.6 V），TPS63020 仍能工作；程序应在 BAT_ADC 读到约 3.0 V 时自己关机，这一条是固件的事，板子管不了
- 只插 USB、不接电池时，射频 + 功放同时到峰值约要 1.06 A，USB500 只给 0.5 A，会掉电（README 2.1）；只插 USB 时能开机、能跑轻负载，没试
- USB 只用 5.1 kΩ 下拉、不读 CC 上的电流档位，输入限流 500 mA；BQ24074 的 ILIM 1.8 kΩ 在 USB500 模式下不起作用（改接法时约 0.9 A）
- BAT_ADC 接 ADC1 的说法（用 Wi-Fi 时 ADC2 不能用）来自乐鑫 ESP-IDF 文档，没摘
- 功放 8 Ω 喇叭是设计值；接 4 Ω 喇叭时最坏电池电流离 DW01A 过流起跳不到 20%（原理图检查打印了这一条），README 写明只能接 8 Ω
- 丝印字高 1 mm、线宽 0.153 mm 是嘉立创丝印的最小要求，凭记忆，没摘
- PCB 去耦距离、麦克风旁 Class 2 电容 5 mm、拨杆伸出板边 10～80 mil 这些数是我定的，官方没给数

---
author: Claude 子 agent（Claude Code 派出的子会话）
date: 2026-12-04
layer: AI 草稿·未过目
status: 流程走完（选型 → 原理图 → ERC → PCB → DRC → 生产文件 → 2D / 3D 全部在命令行完成）；两道检查关卡都过了；电路没仿真、没打样、没人复核
client: 嘉立创EDA 专业版 4.1.123（大陆版，lceda-pro），半离线模式，全程没登录
skill: 官方 easyeda-cli Skill 的 SKILL.md（命令以本机 --help 和 doc 的输出为准）
previous: 板子阶梯第 1 级 = ../01-555-breathing-light/README.md（本文多处写「第 1 级」指的就是它）
---

# 板子阶梯第 2 级：ESP32-S3 最小系统板

## 迁移说明（2026-12-04 晚）

**目录结构已迁到通用工具，下面是 12-04 第一次手工走通时的记录。**

- 这块板现在只留自己的东西：`board.json`（板级配置）、三张表（`parts.json` `nets.json` `pcb-layout.json`）、`checks/`（这块板特有的两个检查）、`substitutes/`（替代料比对的例子）、`project/`、`outputs/`、`evidence/`。编辑器脚本全仓库只留一份，在 `tools/eda/`。
- 重跑整块板只要一条命令（在仓库根目录）：`python3 tools/olb.py run boards/02-esp32s3-minimal --fresh`。
- `project/` 和 `outputs/` 在 2026-12-04 18:39 换成了用通用入口从建工程开始重跑（`--fresh`）的结果（提交 `1805fd1`）；20:44 又换成了极速引擎那次回归的结果，见下面「第二次回归」一节。12-04 下午第一次手工产出的那一版在 git 历史里（提交 `96d7caa`）。重跑的逐步结果在 `evidence/REPORT.md`，屏幕输出在 `evidence/last-run.txt`。
- 下文命令里的脚本路径已经改成现在的位置。脚本在迁移时有改动（参数见各脚本开头的说明），所以下文的命令是历史记录，不保证照抄还能跑；现在也不需要逐条手敲。
- 下文提到的 `evidence/` 下数字开头的 `.json`、`component-ids.json`、`pcb-route-round1.png`、`pcb-layout-round1.json`（每步命令的原始返回和第一轮的中间产物）当时没有放进公开仓库。这次重跑的原始返回在本机的 `_raw/`，里面有本机路径，同样不进仓库。

回归对比（判据没有改）：

| 闸门 | 第一次手工（下文） | 通用入口重跑 |
|---|---|---|
| ERC | 0 条 | 0 条 |
| 关卡一：逐脚对账（138 只脚） | 差异 0 | 差异 0 |
| 关卡二：模组符号对官方引脚表（41 只脚） | 一致 40、不一致 1（第 41 脚 EPAD / GND） | 一致 40、不一致 1（同一只脚，现在登记在 `board.json` 里） |
| 自动布线（先跳过 GND） | 第二版布局布通 | 布通（这一次是第 1 次就通） |
| 电源线加粗 | 3V3、VBUS 到 20 mil，11 小段退回 10 mil | 3V3、VBUS 到 20 mil，12 小段退回 10 mil |
| 铺铜后补布 GND | 剩 5 处，补布后 0 | 剩 6 处，补布后 0 |
| DRC | 0 条 | 0 条（对着重新打开的磁盘工程跑） |
| 天线禁布 | 天线区里的铜 0 处 | 0 处（读数在 `evidence/check-antenna-keepout.json`） |
| 生产文件 | Gerber（15 个文件、3 个钻孔文件）、BOM、坐标、STEP、PCB 网表 | 同样齐；板框 33.528 × 52.070 mm；BOM 15 行 22 颗；坐标 22 行 |

**要照实说的一点：同一份布局，自动布线不是每次都通。** 今天用通用入口对这份布局一共布了 4 次信号线：前两次各剩 1 根没连上（一次是 IO38，一次是 USB_DN），后两次全通。第一次手工跑时是 1 次就通。也就是说这份布局对布线器来说偏紧，通用入口靠「没通就清掉重布，最多 3 次」兜住；3 次都不通它会停下来让人改布局。走线数、过孔数每次也不一样（这次最后是 327 段、27 个过孔，第一次是 348 段、29 个），所以下文里这些数字和图元编号对不上现在 `project/` 里的文件，属正常。

## 第二次回归：换成极速布线引擎（2026-12-04 20:44）

起因是第 3 级板用原来的布线引擎怎么都布不通，换成客户端文档推荐的极速引擎后通了（见 [第 3 级 README](../03-esp32s3-sensors/README.md)）。按约定在这块板上回归一次：`board.json` 里加了 `routing.engine: "ultra-fast"`，从建工程开始整块重跑。

```bash
python3 tools/olb.py run boards/02-esp32s3-minimal --fresh      # 17 步全过，约 1 分半
```

**`project/` 和 `outputs/` 里现在放的是这一次的结果。** 判据没有改。

| 闸门 | 上一次（常规引擎，18:39） | 这一次（极速引擎，20:44） |
|---|---|---|
| ERC | 0 条 | 0 条 |
| 关卡一：逐脚对账（138 只脚） | 差异 0 | 差异 0 |
| 关卡二：模组符号对官方引脚表 | 一致 40、不一致 1（已登记） | 一致 40、不一致 1（已登记） |
| 自动布线（先跳过 GND） | 当天布了 4 次，剩 1、1、0、0 根；每次 40 到 55 秒 | 当天布了 3 次，每次都是第 1 次就 0 根没连上；每次约 2 秒；后两次的走线数、过孔数一模一样（369 段、25 个） |
| 电源线加粗 | 12 小段退回 10 mil | 10 小段退回 10 mil |
| 铺铜后补布 GND | 剩 6 处，补布后 0 | 剩 2 处，补布后 0 |
| DRC | 0 条 | 0 条 |
| 天线禁布 | 天线区里的铜 0 处 | 0 处 |
| 生产文件 | 齐；板框 33.528 × 52.070 mm；BOM 15 行 22 颗；坐标 22 行 | 同左 |

布线比原来稳：3 次都是一次通，而且快了二十多倍。但换引擎带出一个新问题，前两次整块重跑因此没过，要照实记：

- **极速引擎会把线贴着 Type-C 座的两个定位孔走**（不镀铜的孔）。第一次停在电源线加粗这一步，DRC 报 2 条「线到孔」的间距错误（VBUS 的线从孔上穿过去）。原来的引擎没出过这个问题。
- 对策是在 `board.json` 的 `pcb.keepouts` 里给两个孔各配一块两面都禁布线的区域。第二次我把孔的位置看错了（把 DRC 报的坐标当成了孔的中心），禁布区只盖住孔的一半，DRC 又报了 4 条（GND 的线贴着右边那个孔）。读回孔的外形范围后改对，第三次 17 步全过。
- 极速引擎补布地线时不认铺出来的铜皮，会把接地用线再连一遍：补布前 369 段线，补布后 476 段，多出来的一百来段都是地线。电气上没坏处（地线和铜皮是同一个网络），只是板上多了些其实不需要的线。

下文两节是之前的记录，里面的走线数、图元编号对不上现在 `project/` 里的文件。

## 第一次手工走通的记录

题目（一句话）：

> 做一块 ESP32-S3 最小系统板：Type-C 供电和下载程序，有复位键和下载键，引出常用引脚。

## 0. 一句话结论

从空白工程到「一包能上传给板厂的文件」，全部用命令行做完了，没有一步需要人在界面上点，也没有要求登录。电气规则检查 0 条，设计规则检查 0 条，22 颗器件全部布通。模组 41 只脚接到哪里，用三种办法读回来都和设计意图一致；元件库里模组的引脚表和乐鑫官方手册逐脚对过，40 只脚名字相同，1 只叫法不同（都是接地）。

**能不能下单**：文件是齐的。**我不建议直接下单。** 这块板没有仿真、没有实物、没有懂电路的人看过，线是软件自动布的。下单前请先过一遍第 8 节。

**我对「焊好后能上电、能下载程序」的把握：大约七成**（这是我的推断，不是测出来的）。理由和主要风险写在第 7.1 节。

## 1. 进度表

| 步骤 | 状态 | 证据在哪 |
|---|---|---|
| 1 探测接口 | 完成 | 大陆版 4.1.123，半离线，没登录；`evidence/00-detect.json` `02-probe.json` |
| 2 核官方资料 | 完成 | 乐鑫模组手册 v1.8、乐鑫硬件设计指南两页、Diodes AP2112 手册；原文摘录在 `evidence/official/`；有两样没核到（3.7） |
| 3 选型（查元件库） | 完成 | 15 种料、22 颗器件；`evidence/03a-search-main.json` `03b-search-rest.json` |
| 4 原理图 | 完成 | 22 颗器件、131 段引出线、7 只脚标了不接；`outputs/schematic.png`；`evidence/07-place.json` `09-wire.json` |
| 5 电气规则检查 ERC | 完成，0 条 | `evidence/10-erc-round1.json` |
| 6 关卡一：模组逐脚对账 | 通过：41 只脚差异 0；整板 138 只脚差异 0 | `evidence/gate1-u2-pin-nets.txt` `gate1-whole-board.txt` |
| 7 关卡二：库符号对官方引脚表 | 一致 40、不一致 1（第 41 脚：官方叫 EPAD，库里叫 GND，功能都是接地） | `evidence/gate2-symbol-vs-official.txt` |
| 8 PCB 布局布线（含天线禁布） | 完成。第一轮布通率只有 89%，改布局后第二轮 100% | 板子 33.53 × 52.07 mm，双面板；348 段线、29 个过孔；天线区里的铜 = 0；`evidence/17-*.json` `22-antenna-keepout-check.json` |
| 9 设计规则检查 DRC | 完成，0 条 | 规则集「JLCPCB Capability(Two Layers Board)」；`evidence/18-pcb-drc-final.json` |
| 10 导出生产文件 | 完成 | `outputs/manufacturing/`：Gerber 压缩包（内含 3 个钻孔文件）、BOM、坐标文件、STEP；`evidence/20-export-manufacturing.json` |
| 11 2D / 3D 截图 | 完成 | `outputs/pcb-2d.png` `outputs/pcb-3d.png` |

## 2. 每一步做了什么

下面的 `$S` 是会话号（开一个编辑器窗口就得到一个）。命令都在本目录下运行；`$PWD` 是本目录的完整路径（编辑器存文件的接口要完整路径）。脚本现在在仓库的 `tools/eda/` 里（下面写成相对本目录的 `../../tools/eda/…`），每个脚本开头都有一句中文说明。当时所有命令的原始返回都存在 `evidence/` 里（数字开头的那些没有放进公开仓库，见上面的迁移说明）。

### 2.1 探测接口

**干什么**：确认电脑上装了客户端、命令行能用、现在是什么模式。

```bash
bash <Skill 目录>/scripts/detect-easyeda-cli.sh --doctor
lceda-pro mode query        # 返回 HALF_OFFLINE（半离线：文件存本机，元件库可以联网查）
lceda-pro open              # 弹出一个编辑器窗口，返回会话号
lceda-pro invoke --session $S --code-file ../../tools/eda/00-probe.js
```

**结果**：大陆版 4.1.123，命令行可用，半离线模式，没有登录任何账号。上一轮结束时客户端已被停掉，`lceda-pro open` 会自己把它启动起来。

### 2.2 核官方资料

**干什么**：这一级的新要求。关键参数不许凭记忆，要打开官方页面看原文。

```bash
curl -L -o wroom1.pdf "https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf"
pdftotext -layout wroom1.pdf wroom1.txt       # PDF 转成纯文本，方便搜索和摘录
curl -L -o sc.html "https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html"
pandoc -f html -t plain --wrap=none sc.html -o sc.txt
```

**结果**：四份资料都打开了，核了六样参数，全部写在第 3 节，每条都有地址和原文。有两样没核到（Type-C 座和按键的厂家图纸），写在 3.7。

**她该看哪里**：第 3 节。想对原文就打开 `evidence/official/` 里的四个文本文件。

### 2.3 选型

**干什么**：决定用哪些具体的零件。每颗料都要有立创商城编号（C 开头）。

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/01b-search-one.js \
  --args '{"queries":[{"wd":"ESP32-S3-WROOM-1-N8R2","limit":5},{"wd":"AP2112K-3.3TRG1","limit":4}, ...]}'
```

**结果**：15 种料（清单见 4.2 和 `outputs/manufacturing/bom.csv`）。同一个型号搜出来常常有好几条（比如 AP2112K-3.3TRG1 有 4 条，分别是 4 个厂家的），我挑的是原厂那条（Diodes，C51118），因为核过的手册就是这一家的。

### 2.4 原理图

**干什么**：原理图是「哪只脚接哪只脚」的图，只讲连接关系。

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/02-create-project.js \
  --args '{"friendlyName":"ESP32-S3最小系统板","name":"esp32s3-minimal-board","description":"..."}'   # 建工程
# 关掉窗口，把工程文件夹从「文档/LCEDA-Pro/projects」搬到本目录的 project/，再打开：
lceda-pro open --path "$PWD/project/ESP32-S3最小系统板.eprj3"
lceda-pro invoke --session $S --code-file ../../tools/eda/04-place.js --args "$(cat parts.json)"       # 放 22 颗器件
lceda-pro invoke --session $S --code-file ../../tools/eda/06-wire.js \
  --args "$(jq -c --slurpfile ids evidence/component-ids.json '{ids:$ids[0], nets:.nets, stub:20}' nets.json)"   # 连线
```

连线的做法和第 1 级一样：每只脚引出一小段线，线上写一个名字，**名字相同的线就是连在一起的**。连接关系的原始表在 `nets.json`。

这张表里，模组 41 只脚各自「应该叫什么名字」是我照着官方手册的引脚表敲进去的。连线脚本会拿它和元件库符号上的名字比，对不上就报错停下。这次一只都没报，这其实就是关卡二的第一遍。

**她该看哪里**：`outputs/schematic.png`。上面一排从左到右是 Type-C 口 J1、几颗电阻电容、稳压芯片 U1、两颗灯；中间大方块是模组 U2，右边两条竖的是两排排针 H1、H2；最右边是两个按键。找一下 U2 左边第 3 脚 EN 和右下角的 IO0，再去右边找名字也叫 EN、IO0 的线，就能看出按键是怎么接到模组上的。

### 2.5 电气规则检查（ERC）

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/07-erc.js
```

**结果**：一次通过，0 条。原始返回（节选）：`"saved":true, "passed":true, "count":0`。

有 7 只脚是故意不接的，已在图上打了叉：Type-C 的 SBU1、SBU2（这块板用不到的两根辅助线）、稳压芯片的 NC 脚（厂家规定的空脚）、两个按键各自的第 2、3 脚（理由见 4.3）。

第 1 级在这一步栽过「红色 LED 的引脚不在网格上」。这次提前绕开了：先试放一遍读回引脚坐标（`evidence/07a-trial-place.json`），算好位置再正式放。

### 2.6 PCB 布局布线，和天线禁布

**干什么**：决定每颗零件摆在板子哪里，再用铜线把该连的脚连起来。

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/10-pcb-import.js --args '{"doImport":true}'    # 把原理图导入 PCB
lceda-pro invoke --session $S --code-file ../../tools/eda/12-pcb-place.js \
  --args "$(jq -c '. + {drawOutline:true}' pcb-layout.json)"                             # 摆零件、画板框
lceda-pro invoke --session $S --timeout 900000 --code-file ../../tools/eda/13-pcb-autoroute.js \
  --args '{"optimization":1,"ignoreNets":["GND"],"existingPrimitiveMode":"remove"}'              # 自动布线，接地先不布
lceda-pro invoke --session $S --code-file ../../tools/eda/13b-pcb-widen-power.js \
  --args '{"nets":["3V3","VBUS"],"width":20,"fallback":10}'                                      # 电源线加粗
lceda-pro invoke --session $S --code-file ../../tools/eda/15-pcb-pour.js --args '{"board":[0,0,1320,2050]}'   # 两面铺接地铜皮
lceda-pro invoke --session $S --code-file ../../tools/eda/13-pcb-autoroute.js \
  --args '{"optimization":1,"RoutingNets":["GND"],"existingPrimitiveMode":"keep"}'               # 铜皮够不着的几处接地，补布
lceda-pro invoke --session $S --code-file checks/antenna-keepout-check.js \
  --args '{"module":"U2","antenna":{"halfW":354.33,"y0":407.69,"y1":645.47}}'                    # 核对天线禁布
```

**板子长什么样**：33.53 × 52.07 mm，双面板。模组在上，Type-C 口在下边正中，两排排针在左右两边（间距 1200 mil = 30.48 mm），其余零件都收在中间。零件位置是我定的（`pcb-layout.json`），线是软件自动布的。

**布线走了两轮**：

| | 第一轮 | 第二轮（现在的结果） |
|---|---|---|
| 排针间距 | 1100 mil | 1200 mil |
| 零件位置 | 按键、灯分散在左下、右下 | 全部收到中间，两侧和左右两条边空出来给引脚出线 |
| 接地线 | 和别的线一起布 | 先不布，留给铺铜 |
| 用时 | 142 秒 | 46 秒 + 补接地 11 秒 |
| 结果 | 布通率 89%，5 根线没连上（EN、IO11、IO14、IO40、一根地） | 全部连上，0 根飞线 |

第一轮为什么不通：模组的引脚间距是 1.27 mm，排针是 2.54 mm，模组一侧 14 只脚要「拉开」一倍才能接到排针上，线都挤在模组和排针之间那条窄缝里；同时模组底边的引脚要斜穿整块板去找排针，路上又被按键、电阻挡住。第一轮的截图存在 `evidence/pcb-route-round1.png`。

**电源线加粗**：自动布线全板都是 10 mil（0.254 mm）一种线宽。布完以后我把 3V3 和 VBUS 两个网络的线改成 20 mil，再跑检查，把因此离焊盘太近的 11 小段改回 10 mil。最后 3V3 有 18 段粗的、3 段细的，VBUS 有 18 段粗的、8 段细的（`evidence/17b-widen-power-20.json`）。

**天线禁布怎么落实的**：照官方说的第一种做法（3.5），让模组的天线整段伸到板子外面。板子上边缘画在模组第 1 脚上方约 1 mm 处，天线区从板边外 0.2 mm 的地方才开始。板子都没有了，自然没有铜、没有线。

脚本读回来的数字（`evidence/22-antenna-keepout-check.json`，单位 mil，1 mil = 0.0254 mm）：

```json
{"moduleXY":[660,1650],"antennaZone_mil":{"x0":305.67,"x1":1014.33,"y0":2057.69,"y1":2295.47},
 "boardOutline_mil":{"minX":-5,"minY":-5,"maxX":1325,"maxY":2055},"antennaOutsideBoard":true,
 "pourOutlineMaxY":2050.1,"maxLineOrViaCopperY":2009.36,"maxPadCenterY":2004.4,"copperInAntennaZone":0,"pass":true}
```

读法：天线区的下沿在 y = 2057.69；板框上沿画在 y = 2050（表里的 2055 把板框线自己的宽度也算进去了）；走线和过孔最高到 2009；落在天线区里的铜是 0 处。我另外解压了 Gerber 核了一遍：顶层、底层铜的最高点都是 51.712 mm，板子上沿是 52.070 mm，天线区从 52.265 mm 开始。

**元件库的封装里没有画禁布区。** 我翻了工程文件里内嵌的模组封装：只有一条白字线标出天线的位置，没有任何「禁止铺铜 / 禁止走线」的区域。也就是说，如果把模组整个放在板子里面，软件不会拦着你在天线下面走线，要自己加禁布区或者像这次一样让天线伸出去。

**她该看哪里**：`outputs/pcb-2d.png`。红色是顶层的铜，蓝色是底层的铜，黄色是印在板上的白字和零件外框，紫色框是板子边缘。这张图是按板框截的，伸出去的天线没截进来，要看天线请看 3D 图。

### 2.7 设计规则检查（DRC）

**干什么**：检查工厂做不做得出来（线太细、离得太近、孔太小），以及 PCB 上的连接和原理图是不是一致。

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/14-pcb-drc.js --args "{\"shot\":\"$PWD/outputs/pcb-2d.png\"}"
```

**结果**（最后一次的原始返回，节选）：

```json
{"rule":"JLCPCB Capability(Two Layers Board)","passed":true,"state":"passed","total":0,"failedItems":0,
 "groups":[{"name":"Clearance Error","count":0},{"name":"Clearance Error in the same footprint","count":0},
 {"name":"Physical Error","count":0},{"name":"Differential Pair Error","count":0},{"name":"Connection Error","count":0},
 {"name":"Netlist Error","count":0},{"name":"Panel Interference","count":0},{"name":"Creepage Error","count":0}],"ratlines":0}
```

规则集是新建工程自带的「嘉立创双层板工艺能力」，我没有改过任何规则。模组伸出板边这件事，DRC 没有报。

### 2.8 导出生产文件

```bash
lceda-pro invoke --session $S --timeout 280000 --code-file ../../tools/eda/16-export-manufacturing.js --args "{\"dir\":\"$PWD/outputs/manufacturing/\"}"
```

| 文件 | 是什么 | 给谁用 |
|---|---|---|
| `outputs/manufacturing/gerber.zip` | 制版文件。每层铜、白字、阻焊各一个文件，外加 3 个钻孔文件（`.DRL`）和板框 | 做板子的工厂 |
| `outputs/manufacturing/bom.xlsx` / `bom.csv` | 物料清单：15 行、22 颗 | 买料、贴片 |
| `outputs/manufacturing/pick-and-place.xlsx` / `.csv` | 坐标文件：22 颗料各自的位置和角度 | 贴片机 |
| `outputs/manufacturing/board-3d.step` | 3D 模型（15 MB） | 设计外壳 |
| `outputs/manufacturing/pcb-netlist.enet` | PCB 一侧的网表 | 核对用 |

我解压核对过 Gerber 包：15 个文件；板框 33.528 × 52.070 mm；钻孔文件里有 29 个过孔（0.305 mm）、40 个排针孔（1.05 mm）、Type-C 外壳的 4 个长孔、Type-C 的 2 个定位孔（0.7 mm，不镀铜）。

原理图一侧也导了一份 BOM，和 PCB 一侧的逐字相同，只留了一份。

**没有调用任何下单接口。**

### 2.9 3D

```bash
lceda-pro invoke --session $S --timeout 180000 --code-file ../../tools/eda/17-3d-preview.js --args "{\"dst\":\"$PWD/outputs/pcb-3d.png\",\"waitMs\":20000}"
```

**她该看哪里**：`outputs/pcb-3d.png`。远处那头，模组顶上那段弯弯曲曲的线就是天线，可以看到它伸在板子外面，下面是悬空的。近处是 Type-C 口。

## 3. 对着官方资料核过的参数（这一级的硬要求）

下面每一条都是这次**实际打开**的页面和从里面抄出来的原文。原文摘录存在 `evidence/official/`，可以对照。

打开的四份资料：

| 编号 | 资料 | 地址 | 版本 |
|---|---|---|---|
| A | 乐鑫 ESP32-S3-WROOM-1 / WROOM-1U 模组数据手册（PDF） | https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf （会跳转到 documentation.espressif.com 上的同名文件） | Datasheet Version 1.8 |
| B | 乐鑫 ESP32-S3 硬件设计指南 · 原理图检查清单 | https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html | latest，2026-12-04 取 |
| C | 乐鑫 ESP32-S3 硬件设计指南 · PCB 版图设计 | https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html | latest，2026-12-04 取 |
| D | Diodes 公司 AP2112 稳压芯片数据手册（PDF） | https://www.diodes.com/assets/Datasheets/AP2112.pdf | DS39724 Rev. 2-2 |

### 3.1 模组的引脚定义

来源 A，Table 3-1 Pin Definitions，原文第一句：「The module has 41 pins.」41 只脚的名字和编号全表见 `evidence/official/espressif-wroom1-datasheet-v1.8-excerpts.txt`，和元件库符号的逐脚对比见第 5 节关卡二。

和这块板直接有关的几行原文：

```
3V3        2        P      Power supply
EN         3        I      High: on, enables the chip. Low: off, the chip powers off. Note: Do not leave the EN pin floating.
IO19       13     I/O/T    RTC_GPIO19, GPIO19, U1RTS, ADC2_CH8, CLK_OUT2, USB_D-
IO20       14     I/O/T    RTC_GPIO20, GPIO20, U1CTS, ADC2_CH9, CLK_OUT1, USB_D+
IO46       16     I/O/T    GPIO46
IO45       26     I/O/T    GPIO45
IO0        27     I/O/T    RTC_GPIO0, GPIO0
EPAD       41       P      GND
```

表下的脚注 b 决定了我选哪个型号：「For modules with Octal SPI PSRAM, i.e., modules embedded with ESP32-S3R8 or ESP32-S3R16V, pins IO35, IO36, and IO37 are connected to the Octal SPI PSRAM and are not available for other uses.」所以选了 N8R2（8 MB 闪存 + 2 MB 内存，Table 1-1 里写的是 Quad SPI），IO35、36、37 三只脚还能用。

### 3.2 上电与复位（EN 脚的电阻电容）

来源 A，第 9 章 Peripheral Schematics 图下的说明：

> To ensure that the power supply to the ESP32-S3 chip is stable during power-up, it is advised to add an RC delay circuit at the EN pin. The recommended setting for the RC delay circuit is usually R = 10 kΩ and C = 1 µF.

来源 B 的同一条建议写的是 CHIP_PU（芯片上 EN 脚的名字），数值相同，另有两句：「CHIP_PU must not be left floating.」「To avoid reboots caused by external interferences, make the CHIP_PU trace as short as possible.」

**落到板上**：R5 = 10 kΩ 从 3V3 拉到 EN，C5 = 1 µF 从 EN 接地，复位键 SW1 按下时把 EN 接地。「走线尽量短」这一条没完全做到，见第 7 节。

### 3.3 启动相关的引脚（GPIO0、GPIO45、GPIO46、GPIO3）

来源 A，第 4 章 Boot Configurations。

Table 4-1（上电时这几只脚自己的默认状态）：

```
Strapping Pin    Default Configuration    Bit Value
GPIO0                Weak pull-up             1
GPIO3                   Floating              –
GPIO45              Weak pull-down            0
GPIO46              Weak pull-down            0
```

Table 4-3（怎么进下载模式）：

```
Boot Mode                     GPIO0    GPIO46
SPI Boot                          1   Any value
Joint Download Boot               0         0
```

「Joint Download Boot mode supports the following download methods: USB Download Boot (USB-Serial-JTAG Download Boot, USB-OTG Download Boot), UART Download Boot」

Table 4-4（GPIO45 管闪存供电电压）：默认 EFUSE_VDD_SPI_FORCE = 0 时，GPIO45 = 0 是 3.3 V，GPIO45 = 1 是 1.8 V。

来源 B，Strapping Pins 一节的两条提醒：「It is recommended to place a pull-up resistor at the GPIO0 pin.」「Do not add high-value capacitors at GPIO0, or the chip may enter download mode.」

**落到板上**：

- GPIO0：R6 = 10 kΩ 上拉到 3V3，下载键 SW2 按下接地。没有给 GPIO0 加电容。
- GPIO46：板上什么都没接，只引到排针。靠芯片内部的弱下拉保持 0，这正是进下载模式要的值。
- GPIO45：板上什么都没接，只引到排针。靠内部弱下拉保持 0，闪存电压是 3.3 V。
- GPIO3：板上什么都没接，只引到排针。Table 4-5 里默认配置（三个 eFuse 都是 0）那一行，GPIO3 一栏写的是「Ignored」。
- 这三只脚（45、46、3）在排针上都能碰到。**上电那一瞬间不要从外面把 GPIO45 或 GPIO46 拉高**，否则闪存电压或启动模式会变。

### 3.4 USB 的 D+ / D- 在哪两只脚

来源 B，USB 一节：

> GPIO19 and GPIO20 can be used as D- and D+ of USB respectively. It is recommended to reserve series resistors (initial value can be 22/33 Ω) and capacitors to ground on the traces (initially can be unpopulated), and place them close to the chip.

和来源 A 引脚表里 IO19 = USB_D-、IO20 = USB_D+ 一致。

**落到板上**：Type-C 的 D- 经 R3（22 Ω）到 IO19，D+ 经 R4（22 Ω）到 IO20。对地的小电容官方说「一开始可以不焊」，我没有留这两个位置。IO19、IO20 没有引到排针上，专给 USB 用。

### 3.5 天线下方和周围的禁布要求

来源 C，「General Principles of PCB Layout for Modules (Positioning a Module on a Base Board)」一节：

> It is suggested to place the module's on-board PCB antenna outside the base board, and the feed point of the antenna close to the edge of the base board.

> If the antenna cannot extend beyond the board edge, the feed point should still be placed as close to the board edge as possible. Then cut off the base board on both sides of the antenna and below it ... Note that the module should not be placed in the center of the board with clearance created by hollowing out on all four sides. ... Please note that sufficient ground copper and dense ground vias should be placed on the base board near the antenna.

> A clearance of at least 15 mm is recommended in all directions.（这句说的是装进外壳以后，天线四周留的空间）

天线区有多大：来源 A，Figure 11-1 推荐焊盘图上标着「Antenna Area」，高 6 mm、宽 18 mm（模组全宽）；第 1 脚中心离模组顶边 7.49 mm。

**落到板上**：用官方说的第一种做法，让天线伸出板子。落实情况和读回的数字见第 2.6 节。

### 3.6 稳压芯片的输入输出电容和压差

来源 D（AP2112），原文：

- 「Stable with 1.0µF Flexible Cap: Ceramic, Tantalum and Aluminum Electrolytic」
- Typical Applications Circuit 图上 CIN、COUT 各 1 µF；Note 4：「It is recommended to use X7R or X5R dielectric capacitor if 1.0µF ceramic capacitor is selected as input/output capacitors.」
- AP2112-3.3 电气参数表，Dropout Voltage（压差）：IOUT = 300 mA 时典型 125 mV、最大 200 mV；IOUT = 600 mA 时典型 250 mV、最大 400 mV。
- Maximum Output Current：最小 600 mA。
- SOT25 封装引脚：1 VIN、2 GND、3 EN、4 NC、5 VOUT。EN 脚「H – normal work, L – shutdown output」，内部有 3 MΩ 下拉（EN Pull Down Resistor 典型 3.0 MΩ），所以 EN 不能悬空，要接到输入。

模组要多大电流：来源 A，Table 6-2，「Current delivered by external power supply」最小 0.5 A；供电电压 3.0 ~ 3.6 V。来源 B：「the recommended power supply voltage is 3.3 V and the output current is no less than 500 mA」「It is suggested to add an ESD protection diode and at least 10 μF capacitor at the main power entrance」。来源 A 的参考电路在模组 3V3 脚旁边画的是 22 µF + 0.1 µF。

**落到板上**：输入 C1 = 10 µF（X5R），输出 C2 = 10 µF（X5R），模组旁 C3 = 22 µF、C4 = 100 nF；U1 的 EN 脚接 VBUS。USB 的 5 V 减去最大压差 0.4 V 还有 4.6 V，离 3.3 V 很远，够用。600 mA 大于模组要求的 500 mA。ESD 保护二极管没有加，见第 7 节。

### 3.7 没核到的

- **Type-C 座（C2765186，首韩 TYPE-C 16PIN 2MD(073)）的厂家图纸**：元件库里给的手册链接返回 405 打不开；搜到的另一个 PDF 地址下载下来是网页不是 PDF。试了两次，停手。影响：接口前沿该伸出板边多少，我没有厂家数字，现在是按封装外形让它伸出 0.5 mm，**没核实**。
- **轻触按键（C318884，TS-1187A-B-A-B）的厂家图纸**：没找到能打开的官方 PDF。4 只脚里哪两只在内部是连着的，**没核实**。应对办法见第 4 节「按键只用对角两只脚」。
- **排针、电阻、电容、LED 的手册**：没有逐个打开。它们的引脚和封装来自元件库。
- **LED 的压降和亮度**：没核实。限流电阻 1 kΩ 是保守取值。

## 4. 这块板的电路为什么这样设计

先说清楚：**电路是我做的选择。** 关键参数对过官方资料（第 3 节），连接关系用命令行逐脚读回对过（第 5 节）。但没有仿真，没有实物，也没有懂电路的人看过。

### 4.1 电和信号是怎么走的

```
Type-C 口 ──5V(VBUS)──> 稳压芯片 U1 ──3.3V──> 模组 U2
Type-C 口 ──D- / D+──> 22Ω ──> 模组的 IO19 / IO20（模组自带 USB，直接用它下载程序和打印日志）
复位键 SW1 ──> 模组 EN 脚        下载键 SW2 ──> 模组 IO0 脚
模组其余 34 只可用引脚 ──> 左右两排排针
```

### 4.2 每个器件是干什么的

料号、封装、引脚名全部来自编辑器系统元件库的搜索结果（`evidence/03a-search-main.json` `03b-search-rest.json`），没有凭记忆写。

| 位号 | 料（立创编号） | 干什么 | 备注 |
|---|---|---|---|
| U2 | ESP32-S3-WROOM-1-N8R2（C2913204） | 主角。一个「模组」：里面已经有芯片、闪存、晶振、天线，外面罩着金属壳 | 为什么选 N8R2 见 3.1 |
| J1 | Type-C 母座 16 脚（C2765186） | 插数据线。供电和下载程序都走它 | 第 1 级用的是 6 脚的（只能供电），这次要传数据，换成 16 脚 |
| R1、R2 | 5.1 kΩ（C27834） | 接在 Type-C 的 CC1、CC2 到地之间，告诉对面「我是用电的一方」 | 和第 1 级相同 |
| R3、R4 | 22 Ω（C17561） | 串在 USB 两根数据线上 | 官方建议，见 3.4 |
| U1 | AP2112K-3.3（C51118） | 把 USB 的 5 V 降成 3.3 V，最大 600 mA | 见 3.6 |
| C1 | 10 µF（C15850） | 稳压芯片输入端的电容 | |
| C2 | 10 µF（C15850） | 稳压芯片输出端的电容 | |
| C3、C4 | 22 µF（C45783）、100 nF（C1711） | 模组电源脚旁边的电容，模组发射无线信号的瞬间电流很大，靠它们顶一下 | 数值照官方参考电路 |
| R5、C5 | 10 kΩ（C17414）、1 µF（C28323） | EN 脚的上拉电阻和延时电容：刚上电时让模组晚一点点启动，等电源稳了再开 | 数值照官方，见 3.2 |
| SW1 | 轻触按键（C318884） | 复位键。按下把 EN 拉到地，松开模组重新启动 | |
| R6 | 10 kΩ（C17414） | IO0 的上拉电阻 | 官方建议 |
| SW2 | 轻触按键（C318884） | 下载键。按住它再按一下复位，模组进入下载模式 | 见 3.3 |
| LED1 + R7 | 绿灯（C2297）+ 1 kΩ（C17513） | 电源指示灯，3.3 V 有电就亮 | |
| LED2 + R8 | 红灯（C2295）+ 1 kΩ（C17513） | 用户灯，接在 IO48。程序把 IO48 输出高电平它就亮 | 为什么是 IO48 见 4.3 |
| H1、H2 | 1×20 排针 2.54 mm（C22465880）× 2 | 把引脚引出来 | 排列见 4.4 |

一共 15 种料、22 颗器件。

### 4.3 我做的几个选择和理由

1. **USB 直接接模组，不加 USB 转串口芯片。** ESP32-S3 芯片里自带 USB（官方资料 B：「ESP32-S3 integrates a USB Serial/JTAG controller」），Type-C 的两根数据线直接接 IO19、IO20 就能下载程序。少一颗芯片，少一处出错的地方。代价：IO19、IO20 被 USB 占用，没有引到排针上。
2. **按键只用对角的两只脚。** 这种按键有 4 只脚，内部两两相连，按下时两组接通。我没核到厂家图纸（3.7），不能确定哪两只是一组。元件库的符号画的是 1-2 一组、3-4 一组。我只接了 1 脚和 4 脚（封装上是对角），2、3 脚不接。这样无论实际是「1-2 / 3-4」还是「1-3 / 2-4」，不按时都是断开的，按下都能接通，不会出现一上电就短路的情况。
3. **用户灯接 IO48。** 挑它的理由：它不是启动相关的脚（0、3、45、46），不是 USB（19、20）、不是串口（43、44），也没有模拟输入功能，占用它损失最小。提醒：官方手册脚注 c 说 N16R16V 这个型号的 IO47、IO48 是 1.8 V 的，换那个型号时这颗灯要改。N8R2 没有这个问题。
4. **两颗灯的电阻都放在灯和地之间，都是 1 kΩ。** 电流大约 1 mA 多，偏暗但省电，也不会让 IO48 吃力。LED 的参数没核实，所以取了保守值。
5. **没有加的东西**：USB 口的防静电二极管（官方资料 B 是「建议」加）、保险丝、防反灌二极管、安装孔。理由是第一块模组板先求最简。排针上的 5V 脚和 USB 的 5 V 是直通的，**不要一边插着 USB 一边从 5V 脚灌另一路电**。

### 4.4 两排排针的排列

从天线那一头往 USB 那一头数（1 → 20）：

| 脚 | 左排 H1 | 右排 H2 |
|---|---|---|
| 1 | 3V3 | GND |
| 2 | EN | IO1 |
| 3 | IO4 | IO2 |
| 4 | IO5 | TXD0（GPIO43） |
| 5 | IO6 | RXD0（GPIO44） |
| 6 | IO7 | IO42 |
| 7 | IO15 | IO41 |
| 8 | IO16 | IO40 |
| 9 | IO17 | IO39 |
| 10 | IO18 | IO38 |
| 11 | IO8 | IO37 |
| 12 | IO3 ⚠ | IO36 |
| 13 | IO46 ⚠ | IO35 |
| 14 | IO9 | IO0 ⚠（下载键） |
| 15 | IO10 | IO45 ⚠ |
| 16 | IO11 | IO48（用户灯） |
| 17 | IO12 | IO47 |
| 18 | IO13 | IO21 |
| 19 | IO14 | GND |
| 20 | 5V（USB 直通） | GND |

⚠ = 启动相关的脚，上电瞬间的电平有讲究（3.3）。顺序是照着模组一圈引脚的顺序排的，这样板上的线不用互相跨越。它和乐鑫官方开发板的排针顺序**不一样**，接线时要看这张表。

## 5. 两道检查关卡

### 关卡一：读出模组每只脚接到的网络，和设计意图逐脚对账

**结果：模组 41 只脚，差异 0。** 三条路都读了，结果相同。顺手把整板也对了：138 只脚，差异 0。

| 路 | 命令 | 读到 | 和设计意图的差异 |
|---|---|---|---|
| 一：原理图网表接口 | `../../tools/eda/08-pin-nets.js --args '{"designator":"U2"}'` | 41 只脚，带引脚名 | 0 |
| 二：PCB 一侧读焊盘 | `../../tools/eda/08b-pin-nets-pcb.js --args '{"designator":"U2"}'` | 49 个焊盘（第 41 脚在封装上是 9 个小方块）、41 个不同的引脚号 | 0 |
| 三：不开客户端，直接读 `project/pcb/PCB1.epcb2` | 第 1 级 README 第 4 节的那两行 `grep` | 49 条记录、41 个引脚号 | 0 |

对账用的脚本和原始输出：

```bash
# 当时用的是 scripts/check-gate1-pin-nets.py；迁移后它并进了 ../../tools/pincmp.py，由通用入口的 gate1 这一步调用：
python3 ../../tools/olb.py run . --only gate1      # 整板：对账引脚数: 138 | 设计意图表: 138 | 网表读回: 138 | 差异数: 0
python3 ../../tools/olb.py pins . U2                # 只看 U2：每只脚的名字和接到的网络
# 当时两次运行的最后一行：对账引脚数: 41 | … | 差异数: 0 和 对账引脚数: 138 | … | 差异数: 0
```

逐脚的结果在 `evidence/gate1-u2-pin-nets.txt`，每行一只脚，例如：

```
U2.2     库引脚名=3V3    设计意图=3V3      读回=3V3      一致
U2.3     库引脚名=EN     设计意图=EN       读回=EN       一致
U2.13    库引脚名=IO19   设计意图=IO19     读回=IO19     一致
U2.27    库引脚名=IO0    设计意图=IO0      读回=IO0      一致
```

这道关卡能防什么：防「我以为接了，其实没接上 / 接错了」。它防不了「设计意图本身就是错的」，那要靠关卡二和第 3 节。

### 关卡二：元件库里模组符号的引脚表，对乐鑫官方引脚表

**结果：41 只脚，一致 40，不一致 1。**

不一致的那一条：

| 引脚号 | 官方手册（Table 3-1） | 元件库符号 | 要紧吗 |
|---|---|---|---|
| 41 | EPAD（功能一栏写的是 GND） | GND | 不要紧。只是叫法不同，模组肚子底下那块散热焊盘本来就是接地的，板上也接了地 |

```bash
# 当时的脚本是 scripts/check-gate2-symbol-vs-official.py；现在是 checks/gate2-u2-official-pins.py，库符号一侧改成直接读导出的网表：
python3 checks/gate2-u2-official-pins.py evidence/official/espressif-wroom1-datasheet-v1.8-excerpts.txt outputs/netlist/netlist-jlceda.json U2 --allow 41:EPAD=GND
# 最后一行：官方表解析出 41 脚 | 库符号 41 脚 | 一致 40 | 不一致 1
```

做法：官方那一侧，是脚本从 PDF 转出的文本里把「名字、编号」一行行解析出来的，不是我手敲的；元件库那一侧，是路一读回来的引脚号和引脚名。逐脚结果在 `evidence/gate2-symbol-vs-official.txt`。

**顺带对了封装（焊盘的物理位置）**。符号对了不等于封装对，所以把模组焊盘在板上的坐标也读回来看了：第 1 到 14 脚在左边从上往下排，15 到 26 脚在底边从左往右，27 到 40 脚在右边从下往上，和官方 Figure 3-1 的顶视图一致；相邻两脚间距 50 mil = 1.27 mm，左右两列中心距 689 mil = 17.5 mm，天线线到模组顶边 6.04 mm，第 1 脚到顶边 7.50 mm，和官方图上的 1.27、17.5、6、7.49 对得上（`evidence/16-pcb-place.json` 里 U2 的 pads）。

稳压芯片 U1 也对了一遍：库符号 1 VIN、2 GND、3 EN、4 NC、5 VOUT，和 Diodes 手册 SOT25 那一栏相同。

## 6. 踩到的坑

第 1 级记了 11 个坑。这次又遇到的标「重现」，新的标「新」。

1. **（重现，而且挖深了一层）新建工程会多出一套板子。** 第 1 级的结论是「4.1.123 新建工程自带一套板子，别再手动建」。这次我让脚本先看一眼工程树、没有板子才建，结果还是多了一套。原因：自带的那套是「晚到」的，`waitForReady` 刚返回时工程树里还没有它，过一两秒才冒出来。`../../tools/eda/02-create-project.js` 已改成先等最多 8 秒；这次多出来的那套用 `02b` 删掉了（迁移后 `02b` 并进了 `02-create-project.js`）。
2. **（新）刚 `open --path` 完马上发命令，会报「没有当前工程」。** 等 3 秒再发就好了。
3. **（新）第一轮自动布线只通了 89%。** 见 2.6。教训三条：模组两侧要给出线留够宽的通道；零件别挡在引脚去排针的路上；接地别让布线器一根根去拉，留给铺铜。
4. **（新）改线宽以后，旧的图元编号会失效。** 把一段线加粗后，编辑器会把首尾相接、宽度相同的线段合并成一段，原来的编号就查不到了，脚本报 `Cannot read properties of undefined (reading 'isAsync')`。要每改一批就重新取一遍全部走线。
5. **（新）电源线加粗会带出间距错误。** 加粗到 20 mil 后 DRC 报了几处「线离焊盘太近」。做法是把报错的那几段改回细线，其余保持粗。
6. **（新）铺完铜还有 5 处接地没连上。** 有些接地焊盘被别的线围住了，铜皮流不进去（比如 Type-C 的外壳脚、模组肚子底下的 9 个小方块之间）。再对 GND 单独跑一次自动布线才全部连上。
7. **（新）元件库的模组封装不带天线禁布区。** 见 2.6。
8. **（新）工程文件里有「墓碑」记录。** 直接数 `PCB1.epcb2` 里的 `"type":"LINE"` 得到 702 条，而编辑器里只有 348 段线。多出来的 354 条内容是空的，是被删掉的走线留下的记号。第 1 级「路三」那种直接读文件的办法，数数量时要把空记录去掉（读焊盘网络不受影响）。
9. **（新）官方的文件校验命令对编辑器自己存的 PCB 文件报 4 个错。** `lceda-pro format validate --file project/pcb/PCB1.epcb2` 报缺少 `preferenceConfig`、`display` 等必填字段（`evidence/23-format-validate-pcb.json`）。这个文件不是我手写的，是编辑器存的，DRC、导出都正常。我判断是校验器比编辑器严，没有去动文件。原理图文件校验是 0 错。
10. **（新）PDF 里的表格转成文本会折行。** 关卡二第一次跑出「不一致 4」，其中 3 条是假的：第 18、20、22 脚的功能说明太长，在 PDF 里折成了三行，我的解析漏掉了。修了解析以后是「不一致 1」。对官方资料做自动比对时，先人眼看一下解析出来的行数对不对（这里应该是 41）。
11. **（新）厂家手册不一定打得开。** 元件库里每颗料都带一个手册链接，Type-C 座的那个返回 405。另找的地址下回来是网页。
12. **（重现）`batchSearchDevices` 报错**，继续用 `search`。**（重现）CSV 是 UTF-16**，已转成 UTF-8。**（重现）Gerber 包里有一个 GBK 编码的中文文件名**，`unzip` 报 `disk full?`，其余 14 个文件正常。**（重现）3D 预览的两个辅助接口报错**，截图成功，视角调不了。**（重现）工程只能先建在「文档 / LCEDA-Pro / projects」再搬过来。**
13. **（新）同一个型号搜出好几家。** 搜 AP2112K-3.3TRG1 出来 4 条，原厂 1 条、国产同名 3 条，封装名还不一样。要看厂家那一栏再挑。

## 7. 没做成的事和没把握的地方

### 7.1 我对「打样焊好后能上电、能下载程序」的把握：大约七成

这是推断。撑着它的东西：

- 模组 41 只脚的定义对过官方手册，接法三条路读回都一致。
- EN、IO0、USB、稳压这几处的接法和数值都抄自官方资料的原文。
- ERC、DRC 都是 0，原理图和 PCB 的连接一致。
- 稳压芯片的引脚对过原厂手册。

拉低它的东西（按我担心的程度排）：

1. **Type-C 座的封装和位置没对过厂家图纸。** 焊盘位置来自元件库，接口伸出板边 0.5 mm 是我按外形定的。位置偏了可能插不到底。
2. **按键内部哪两只脚相连没核实。** 已经用「只接对角」的办法兜住了常见的两种情况，但我没见到厂家的图。
3. **没有人复核，没有仿真，线是自动布的。** 我没有逐条看过每根线的走法。
4. **EN 的线偏长。** 官方说 EN 的走线要尽量短。模组在板子最上面，复位键和阻容在板子中间，这根线有两厘米多。日常使用我估计没事，在干扰大的环境里可能偶尔误复位。
5. **USB 的两颗 22 Ω 电阻离模组不近。** 官方说要靠近芯片放。我为了给引脚出线让路，把它们放在了离 IO19、IO20 两只脚约 8 mm 的地方。USB 走的是 12 Mbps 的全速，我估计没影响，没验证。
6. **USB 两根数据线没有按「一对线」来布。** 两根线没有刻意等长、并行。同上，全速 USB 一般不讲究，没验证。
7. **没有防静电器件。** 干燥天气用手摸 USB 口有打坏芯片的可能。
8. **Type-C 各脚的定义（A6/B6 是 D+，A7/B7 是 D-，A5/B5 是 CC）用的是元件库符号上的名字。** 和我记忆里的 USB 规范一致，但这次没有打开 USB 规范去核。

没法估的：**无线信号好不好。** 天线伸出板边是官方推荐的摆法，但实际效果要靠实测。

### 7.2 没做的

- **没有仿真，没有实物。**
- **白字（丝印）有压叠。** 看 `outputs/pcb-3d.png`：R3、R4、R5 几个位号叠在一起，R7 和 R1 的位号也叠了。不影响电气，只是不好认。没修。
- **排针旁边没有印引脚名。** 现在板上看不出哪只脚是 IO 几，要对着 4.4 的表。这对一块开发板来说是明显的缺点。
- **原理图不好看。** Type-C 口左边和模组底边的名字挤在一起。连接是对的（关卡一），只是可读性差。
- **没有加安装孔，没有印板名。**
- **没查库存、价格，没统计哪些料是基础库。** 两排排针是直插件，贴片厂一般不贴，要自己焊。
- **模组伸出板边，贴片时工厂可能要加「工艺边」。** 没核实嘉立创对伸出板边的器件怎么处理。
- **没放在面包板上试过排针间距。** 1200 mil 的间距插不进一块普通面包板，可以用杜邦线，或者以后改板。
- **窗口关了，客户端进程还在。** Skill 规定不许我执行 `stop`，留给主会话处理。

## 8. 需要她本人做的事

**只能本人做的**：登录嘉立创账号、下单、付款、决定要不要发布工程。这次全程没有登录，也没有生成任何订单。

**下单前建议核对**（按重要程度排）：

1. **找一个懂电路的人看一眼 `outputs/schematic.png` 和 `outputs/pcb-2d.png`。** 重点请他看 7.1 的第 1、4、5、6 条。
2. **Type-C 口伸出板边多少。** 在客户端里打开工程，量一下接口前沿到板边的距离（现在是伸出 0.5 mm），和手上实物或厂家图纸对一下。
3. **拿到按键实物后用万用表量一下。** 不按的时候，对角两只脚应该不通；按下应该通。
4. **决定排针间距。** 现在 30.48 mm，偏宽。想插面包板的话要改板，代价是布线更挤。
5. **要不要印引脚名。** 我建议印。这一步在界面里做比较快。
6. **问一下贴片厂**：模组天线伸出板边 6 mm，要不要加工艺边。
7. 在界面里亲眼看一遍工程：`lceda-pro open --path "$PWD/project/ESP32-S3最小系统板.eprj3"`。

**板子回来以后第一次上电**（建议）：先不接别的东西，插上 USB，绿灯应该亮；用万用表量左排第 1 脚（3V3）和右排第 1 脚（GND）之间，应该是 3.3 V 左右；电脑上应该多出一个串口设备（新模组里没有程序，这个设备可能时有时无，这一句是我的推断）。然后按住下载键、点一下复位键、再松开下载键，设备应该稳定出现，这时就可以下载程序了。

## 9. 和第 1 级相比，这一级新学到的

1. **「模组」是什么。** 第 1 级用的都是单颗的芯片和零件。这次的主角是模组：乐鑫把芯片、存程序的闪存、晶振、天线和配套的小零件预先做在一块小板上，罩上金属壳，当成一颗大零件卖。好处是最难的无线部分不用自己画，认证也是现成的。代价是它很大（18 × 25.5 mm），而且有自己的规矩，比如天线怎么摆。
2. **为什么要有下载键。** 芯片上电时会看一眼 IO0 这只脚：是高电平就正常运行存好的程序，是低电平就进入「等电脑发程序过来」的状态。下载键做的事就是在上电那一瞬间把 IO0 按到低。复位键是让芯片重新上电一次。所以「按住下载键，点一下复位」就是进下载模式的手法。这类上电瞬间被读取、决定启动方式的脚叫启动配置脚，这颗芯片有 4 只（0、3、45、46），它们平时能当普通脚用，但上电那一下的电平不能乱。
3. **天线为什么不能压铜。** 模组顶上那段弯线就是天线，它靠周围的空间把信号送出去。下面或旁边有铜皮、走线，信号会被吸掉或改变方向，轻则距离变短，重则连不上。所以官方建议让天线伸出板子，或者把天线下面的板子挖掉。
4. **「凭记忆」和「看了原文」是两回事。** 第 1 级的 README 里有十来处「没核实」。这次把最要紧的六样对着官方原文核了。过程中发现两处我原本会想当然的地方：一是 N16R8 这类型号的 IO35 到 37 不能用，二是官方明确写了 IO0 上不要加大电容。
5. **符号对了不等于封装对。** 原理图上的符号只管「第几脚叫什么」，PCB 上的封装管「第几脚在什么位置」。两样都来自元件库，都可能错，所以关卡二之外又把焊盘位置对了一遍官方的图。
6. **电源线和信号线不一样。** 信号线上的电流很小，细线就行。电源线要走几百毫安，线细了会发热、掉电压。自动布线不懂这个，要事后加粗。
7. **铺铜可以代替接地线。** 接地的脚最多（这块板有 22 只脚、30 多个焊盘要接地）。与其一根根连，不如把两面空白的地方都铺成一整片接地的铜，接地的脚自然就连上了。这样还腾出了走线的空间，第二轮能布通，这一条帮了大忙。
8. **布不通是布局的问题，不是布线的问题。** 第一轮 89%，没有去调布线参数，而是把板子加宽 2.5 mm、把零件挪开，第二轮就通了，用时还短了。
9. **USB 的数据线。** 第 1 级的 Type-C 只取电，用 6 脚的座子。要传数据就得用 16 脚的，多出来的是 D+、D- 两根数据线（正反面各一组，所以符号上各有两只脚，要并在一起）。

## 10. 哪些步骤可以做成通用流程

对照第 1 级（555 呼吸灯）和这一级（ESP32-S3），只写观察。

### 10.1 两块板完全相同的步骤（脚本一个字没改）

16 个脚本原样复用，`cmp` 比对过：

| 步骤 | 脚本 |
|---|---|
| 探测环境 | `00-probe.js` |
| 按关键词搜元件库 | `01b-search-one.js` |
| 读工程身份、试写文件 | `03-context.js` |
| 按表放器件并读回引脚 | `04-place.js`、`04b-remove-all.js` |
| 按表连线（引出线 + 网络名） | `06-wire.js` |
| ERC | `07-erc.js` |
| 读某个器件每只脚的网络 | `08-pin-nets.js`、`08b-pin-nets-pcb.js` |
| 原理图侧导出 | `09-export-sch.js` |
| 原理图导入 PCB | `10-pcb-import.js` |
| 按表摆器件、画板框 | `12-pcb-place.js` |
| DRC + 截图 | `14-pcb-drc.js` |
| 铺接地铜 | `15-pcb-pour.js` |
| 导出生产文件 | `16-export-manufacturing.js` |
| 3D 截图 | `17-3d-preview.js` |

还有几个不是脚本、但做法完全一样的动作：建完工程关窗口、搬文件夹、再 `open --path`；CSV 转 UTF-8；解压 Gerber 核对板框和钻孔；最后关会话。

观察：**「三张表 + 一串固定脚本」这个骨架是成立的。** 换一块板，脚本不动，只换 `parts.json`（放什么、放哪）、`nets.json`（谁接谁）、`pcb-layout.json`（板上摆哪）三张表。

### 10.2 只是参数不同的步骤

| 步骤 | 变的是什么 |
|---|---|
| 建工程（`02-create-project.js`） | 工程名、描述。这次已改成从参数传入 |
| 选型 | 搜索关键词列表 |
| 放器件、连线、PCB 布局 | 三张表的内容 |
| 画板框、铺铜 | 板子的长宽 |
| 自动布线（`13-pcb-autoroute.js`） | 要不要先跳过 GND、是推倒重布还是保留已有的线。这次已加成参数 |
| 逐脚对账（`check-gate1-pin-nets.py`） | 位号。这个脚本本身和具体板子无关 |
| 电源线加粗（`13b-pcb-widen-power.js`） | 哪几个网络算电源、加到多粗 |
| 导出、截图 | 输出目录 |

第 1 级没有、这次新写、但看起来以后每块板都用得上的：`12b-pcb-clear-routes.js`（推倒重来）、`13b-pcb-widen-power.js`、`check-gate1-pin-nets.py`。

这次形成的一个固定顺序，第 1 级没有，我认为可以当默认做法：**先布信号线（跳过 GND）→ 加粗电源线并回退报错的段 → 两面铺地 → 只对 GND 补布 → 重建铜皮 → DRC。**

### 10.3 每块板都要重新想的步骤

1. **电路本身。** 用什么器件、谁接谁、阻容取多大。这是 `nets.json` 的内容，没有脚本能代替。
2. **去哪核、核什么。** 这次核的是模组引脚、启动脚、USB 脚、天线、稳压。换一颗主芯片，要核的清单就变了。能通用的只有做法：下载官方 PDF、转成文本、摘原文、存进 `evidence/official/`。
3. **关卡二的解析。** 「库符号对官方引脚表」这个关卡每块板都该有，但每份手册的表格长得不一样，解析那几行要重写，而且会踩折行这类坑（坑 10）。
4. **原理图上器件摆哪。** 要先试放、读回符号大小和引脚朝向再排。目前是我手排的坐标。
5. **PCB 布局。** 这次第一轮失败就败在这里。哪些器件要靠边（接口、天线）、哪里要留通道、板子多大，都和具体器件有关。这是整条流程里最吃判断的一步，也是最可能需要多轮的一步。
6. **这块板特有的检查。** 这次是天线禁布（`18-antenna-keepout-check.js`）；第 1 级是电池极性。别的板可能是散热、大电流、高压间距。
7. **读图、写给人看的说明。** 每一步「她该看哪里」要对着这块板的图来写。

### 10.4 做成 Agent 时值得注意的几点

- **会失败、要重试的步骤只有两处**：建工程（多出一套板子）和自动布线（布不通）。其余步骤两块板都是一次过。重试逻辑集中做在这两处就够了。
- **每一步都有一个能机器判断的「过没过」**：ERC 条数、对账差异数、飞线根数、DRC 条数、天线区里的铜的数量、Gerber 板框尺寸。Agent 可以拿这些数当闸门，不用看图。
- **判断不了的只有两类**：电路设计对不对（要人或另一个模型来审），以及元件库之外的事实（要去核官方资料，而且可能核不到）。
- **「没核实」要一直带到最后。** 两块板的 README 都靠显式地标「没核实」来防止把猜的当成真的。做成 Agent 时这个标记应该是数据里的一个字段，而不是靠写作习惯。
- **第 1 级的坑清单确实省了事。** 这次提前绕开了 LED 引脚不在网格上、标题栏压器件、CSV 编码、批量搜索报错。坑清单应该是 Agent 开工前必读的输入。

## 11. 文件清单，和脚本的来历

| 路径 | 是什么 |
|---|---|
| `project/ESP32-S3最小系统板.eprj3` | 工程入口文件（原理图在 `project/sch/Schematic1/P1.esch2`，PCB 在 `project/pcb/PCB1.epcb2`） |
| `outputs/schematic.png` | 原理图 |
| `outputs/pcb-2d.png` | PCB 走线图 |
| `outputs/pcb-3d.png` | 3D 渲染图 |
| `outputs/manufacturing/` | 生产文件：`gerber.zip`、`bom.xlsx`、`bom.csv`、`pick-and-place.xlsx`、`pick-and-place.csv`、`board-3d.step`、`pcb-netlist.enet` |
| `outputs/netlist/` | 网表：`netlist-jlceda.json`、`netlist-protel2.net`、`pin-to-net.json`（整板每只脚 → 网络） |
| `board.json` | 板级配置（迁移时新加）：一句话、工程名、板框尺寸、布线策略、板级检查清单、没核实的地方 |
| `parts.json` `nets.json` `pcb-layout.json` | 三张表（原来在 `scripts/` 里，迁移时挪到本目录） |
| `checks/` | 这块板特有的两个检查：`antenna-keepout-check.js`（天线禁布）、`gate2-u2-official-pins.py`（关卡二） |
| `substitutes/` | 替代料逐脚比对的三个例子（迁移时新加，见仓库根 README） |
| `../../tools/eda/` | 编辑器脚本，全仓库只留这一份（原来在本目录的 `scripts/` 里） |
| `evidence/` | 通用入口重跑的结果（`REPORT.md` `report.json` `steps.jsonl` `last-run.txt`）、两道关卡的逐脚结果、天线检查的读数；`evidence/official/` 是官方资料的原文摘录 |

当时 `scripts/` 里每个文件的来历（现在的位置：通用的在 `../../tools/eda/`，`check-gate1-pin-nets.py` 并进了 `../../tools/pincmp.py`，`18-antenna-keepout-check.js` 和 `check-gate2-symbol-vs-official.py` 在本目录的 `checks/`；`02b`、`04b` 并进了 `02-create-project.js`、`04-place.js`）：

| 来历 | 文件 |
|---|---|
| 从第 1 级原样复制，一个字没改（16 个） | `00-probe.js` `01b-search-one.js` `03-context.js` `04-place.js` `04b-remove-all.js` `06-wire.js` `07-erc.js` `08-pin-nets.js` `08b-pin-nets-pcb.js` `09-export-sch.js` `10-pcb-import.js` `12-pcb-place.js` `14-pcb-drc.js` `15-pcb-pour.js` `16-export-manufacturing.js` `17-3d-preview.js` |
| 从第 1 级复制后改过（3 个） | `02-create-project.js`：工程名改成参数；加了「等默认板子出现再决定要不要补建」。`02b-cleanup-duplicate-board.js`：写死的编号改成参数。`13-pcb-autoroute.js`：加了 `ignoreNets`、`RoutingNets`、`existingPrimitiveMode` 三个可选参数，日志只留最后几行 |
| 这一级新写的（3 个编辑器脚本 + 2 个对账脚本） | `12b-pcb-clear-routes.js`（删掉所有走线、过孔、铺铜，推倒重来）、`13b-pcb-widen-power.js`（电源线加粗）、`18-antenna-keepout-check.js`（天线禁布核对）、`check-gate1-pin-nets.py`（关卡一）、`check-gate2-symbol-vs-official.py`（关卡二） |
| 第 1 级有、这次没带过来（3 个） | `01-search-parts.js`（它用的批量搜索接口报错）、`05-snapshot-sch.js`、`11-pcb-bboxes.js`（这次没用到） |
| 三张表 | `parts.json` `nets.json` `pcb-layout.json`：格式沿用第 1 级，内容是这块板的 |

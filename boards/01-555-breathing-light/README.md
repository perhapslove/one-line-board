---
author: Claude 子 agent（Claude Code 派出的子会话）
date: 2026-12-04
layer: AI 草稿·未过目
status: 流程走完（原理图 → ERC → PCB → DRC → 生产文件 → 3D 全部在命令行完成）；电路没仿真、没打样、没人复核
client: 嘉立创EDA 专业版 4.1.123（大陆版，lceda-pro），半离线模式，全程没登录
skill: 官方 easyeda-cli Skill 的 SKILL.md（https://github.com/easyeda/easyeda-cli-skill）
official_doc: https://prodocs.lceda.cn/storage/texts/api/guide/cli-for-ai.md（本次下载读过；命令以本机 --help 和 doc 的输出为准）
---

# 嘉立创 EDA 命令行练习题：锂电池供电、Type-C 充电的 555 呼吸灯板

## 迁移说明（2026-12-04 晚）

**目录结构已迁到通用工具，下面是 12-04 第一次手工走通时的记录。**

- 这块板现在只留自己的东西：`board.json`（板级配置）、三张表（`parts.json` `nets.json` `pcb-layout.json`）、`project/`、`outputs/`、`evidence/`。编辑器脚本全仓库只留一份，在 `tools/eda/`。
- 重跑整块板只要一条命令（在仓库根目录）：`python3 tools/olb.py run boards/01-555-breathing-light --fresh`。
- **`project/` 和 `outputs/` 里现在放的是 2026-12-04 18:37 用通用入口从建工程开始重跑（`--fresh`）的结果。** 12-04 下午第一次手工产出的那一版在 git 历史里（提交 `ab071e1`）。重跑的逐步结果在 `evidence/REPORT.md`，屏幕输出在 `evidence/last-run.txt`。
- 下文命令里的脚本路径已经改成现在的位置。脚本在迁移时有改动（参数见各脚本开头的说明），所以下文的命令是历史记录，不保证照抄还能跑；现在也不需要逐条手敲。
- 下文提到的 `evidence/` 下数字开头的 `.json`（每步命令的原始返回）当时没有放进公开仓库。这次重跑的原始返回在本机的 `_raw/`，里面有本机路径，同样不进仓库。

回归对比（判据没有改）：

| 闸门 | 第一次手工（下文） | 通用入口重跑 |
|---|---|---|
| ERC | 0 条（第二轮） | 0 条（一次过） |
| 逐脚对账（88 只脚） | 差异 0 | 差异 0 |
| 自动布线 | 布通，0 根没连上 | 布通，0 根没连上（第 1 次） |
| DRC | 0 条 | 0 条（对着重新打开的磁盘工程跑） |
| 生产文件 | Gerber（15 个文件、3 个钻孔文件）、BOM、坐标、STEP、PCB 网表 | 同样齐；板框 45.72 × 27.94 mm；BOM 18 行 29 颗；坐标 29 行 |

不一样的地方：走线这次是 285 段、11 个过孔（第一次 266 段、8 个）。自动布线每次的结果都不一样，今天同一份布局用通用入口布了 8 次（含开发时的试跑），线段数从 248 到 285 不等，每次都布通。所以下文里的走线数、过孔数、图元编号对不上现在 `project/` 里的文件，属正常。

重跑时遇到一件新的事：铺完铜马上读飞线，8 次里有 2 次读到「还有 1 根地线没连上」，把工程存盘、关掉、重新打开再读是 0，DRC 也是 0。我另外做了反向验证（真删掉一段走线再重开，飞线和 DRC 都报得出来）。通用入口现在的做法是：拿不准时重开工程再读，最后那道 DRC 一律对着重开的工程跑。细节写在仓库根 `SKILL.md` 的坑清单里。

旧脚本和现在的对应关系：`02-create-project.js`（工程名写死）→ 工程名在 `board.json`，脚本读参数；`02b-cleanup-duplicate-board.js` → 并进 `02-create-project.js`；`04b-remove-all.js` → `04-place.js` 的 `replace` 参数；`05-snapshot-sch.js` → `09-export-sch.js`；`01-search-parts.js`（批量搜索接口报错）→ 删了，用 `01b-search-one.js`；`13-pcb-autoroute.js` → 用 02 那一版（多了跳过 GND、只布某些网络、保留已有线几个参数）。

## 第一次手工走通的记录

练习提示词原文：

> 请先安装并使用嘉立创EDA CLI Skill，做一块锂电池供电的 555 呼吸灯板，要能 Type-C 充电。

## 0. 一句话结论

从空白工程到「一包能上传给板厂的文件」，全部用命令行做完了，没有一步需要人在界面上点，也没有要求登录。电气规则检查 0 条、设计规则检查 0 条、29 颗器件全部布通。

**能不能下单**：文件是齐的（制版文件、钻孔、物料清单、贴片坐标），技术上可以上传下单。**但我不建议直接下单**：这块板的电路只在纸面上对过连接关系，没有仿真，没有实物，也没有懂电路的人看过。下单前请先过一遍第 7 节的核对清单。

## 1. 进度表

| 步骤 | 状态 | 证据在哪 |
|---|---|---|
| 1 探测接口 | 完成 | 版本 4.1.123，半离线模式，没登录；`evidence/01-open.json` `02-probe.json` |
| 2 选型（查元件库） | 完成 | 18 种料、29 颗器件，料号全部来自编辑器系统库的搜索结果；`evidence/03*.json` |
| 3 原理图 | 完成 | `outputs/schematic.png`；工程在 `project/` |
| 4 电气规则检查 ERC | 完成，0 条 | 第一轮 6 条警告（两颗 LED 不在网格上），挪正后 0 条；`evidence/10-erc-round1.json` `10-erc-round2.json` |
| 5 PCB 布局布线 | 完成 | 板子 45.72 × 27.94 mm，双面板；自动布线 22 秒、布通率 100%、0 根没连上的线；顶层底层各铺一块接地铜皮；`evidence/16-pcb-place.json` `17-autoroute.json` `19-pcb-pour.json` |
| 6 设计规则检查 DRC | 完成，0 条 | 规则集「JLCPCB Capability(Two Layers Board)」；铺铜前后各跑一次都是 0 条；`evidence/18-pcb-drc-round1.json` `18-pcb-drc-round2-after-pour.json` |
| 7 导出生产文件 | 完成 | `outputs/manufacturing/`：Gerber 压缩包（内含 3 个钻孔文件）、BOM、坐标文件、STEP；`evidence/20-export-manufacturing.json` |
| 8 3D / 截图 | 完成 | `outputs/pcb-3d.png`（3D 渲染）、`outputs/pcb-2d.png`（走线图） |
| 9 专项验证：读出 555 每个脚的网络 | 通了，三条路都通 | 见第 4 节 |

## 2. 每一步做了什么

下面的 `$S` 是会话号（开一个编辑器窗口就得到一个）。脚本现在在仓库的 `tools/eda/` 里（下面写成相对本目录的 `../../tools/eda/…`），每个 `.js` 文件开头都有一句中文说明它是干什么的。当时所有命令的返回结果都存在 `evidence/` 里（没有放进公开仓库，见上面的迁移说明）。

### 2.1 探测接口

**干什么**：确认电脑上装了客户端、命令行能用、现在是什么模式。

```bash
bash <Skill 目录>/scripts/detect-easyeda-cli.sh --doctor
lceda-pro --help
lceda-pro mode query        # 返回 HALF_OFFLINE（半离线：文件存本机，元件库可以联网查）
lceda-pro open              # 弹出一个编辑器窗口，返回会话号
lceda-pro invoke --session $S --code-file ../../tools/eda/00-probe.js
```

**结果**：大陆版 4.1.123，命令行可用，半离线模式，没有登录任何账号。

### 2.2 选型

**干什么**：决定用哪些具体的芯片和零件。每颗料都要有一个立创商城编号（C 开头），以后买料、贴片都靠它。

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/01b-search-one.js \
  --args '{"queries":[{"wd":"TP4056-42-ESOP8","limit":4},{"wd":"DW01A","limit":6}, ...]}'
```

**结果**：选了 18 种料（清单见第 3 节和 `outputs/manufacturing/bom.csv`）。料号、封装、引脚名都是从编辑器的系统元件库里查出来的，没有凭记忆写。

**她该看哪里**：`outputs/manufacturing/bom.xlsx`，用表格软件打开，一行一种料。

### 2.3 原理图

**干什么**：原理图是「哪只脚接哪只脚」的图，只讲连接关系，不讲零件摆在板子哪里。

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/02-create-project.js      # 建工程
lceda-pro invoke --session $S --code-file ../../tools/eda/04-place.js --args "$(cat parts.json)"   # 放 29 颗器件
lceda-pro invoke --session $S --code-file ../../tools/eda/06-wire.js  --args '{ids, nets, stub:20}'        # 连线
```

连线的做法：每只脚引出一小段线，线上写一个名字（比如 `VBAT`）。**名字相同的线就是连在一起的**，不用真的把线画过去。这样画出来的图不如拉线好看，但不容易连错。连接关系的原始表在 `nets.json`，可以直接读。

**她该看哪里**：打开 `outputs/schematic.png`。上面一排是充电（左边 Type-C 口 J1，中间大方块是充电芯片 U1）；中间一排是电池保护（U2、Q1）和电源开关 SW1；下面一排是 555（U3）和呼吸灯（Q2、Q3、LED1）。找一下 U3 右边的 R8、R9、C4，呼吸的快慢就是这三颗定的。

### 2.4 电气规则检查（ERC）

**干什么**：让软件检查原理图有没有明显的错，比如有脚悬空没接、两个输出顶在一起。

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/07-erc.js
```

**结果**：第一轮 6 条警告，都是同一个原因：红色 LED 那个符号的引脚不在网格点上。把两颗 LED 各挪了 4 个单位后重跑，0 条。

有三只脚是故意不接的，已经在图上打了叉（标成「非连接」）：U2 的 TD 脚、U3 的输出脚 OUT、开关 SW1 的第 3 脚。

### 2.5 PCB 布局布线

**干什么**：PCB 是真正要做出来的那块板。布局 = 决定每颗零件摆在哪；布线 = 用铜线把该连的脚连起来。

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/10-pcb-import.js --args '{"doImport":true}'   # 把原理图导入 PCB
lceda-pro invoke --session $S --code-file ../../tools/eda/12-pcb-place.js  --args "$(jq -c '. + {drawOutline:true}' pcb-layout.json)"  # 摆零件、画板框
lceda-pro invoke --session $S --timeout 900000 --code-file ../../tools/eda/13-pcb-autoroute.js --args '{"optimization":1}'   # 自动布线
lceda-pro invoke --session $S --code-file ../../tools/eda/15-pcb-pour.js   --args '{"board":[0,0,1800,1100]}'   # 铺接地铜皮
```

**结果**：板子 45.72 × 27.94 mm，双面板。零件位置是我定的（表在 `pcb-layout.json`），线是软件自动布的：22 秒，布通率 100%，266 段线、8 个过孔，线宽全部是 10 mil（0.254 mm）。顶层和底层各铺了一整块接地铜皮。

**她该看哪里**：`outputs/pcb-2d.png`。红色是顶层的铜，蓝色是底层的铜，黄色是印在板上的白字和零件外框，紫色框是板子边缘。左边是 Type-C 口，右上角是电池插座，底边是电源开关，右下角是呼吸灯 LED1。

### 2.6 设计规则检查（DRC）

**干什么**：检查这块板工厂做不做得出来（线会不会太细、离得太近、孔太小），以及 PCB 上的连接和原理图是不是一致。

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/14-pcb-drc.js --args '{"shot":".../outputs/pcb-2d.png"}'
```

**结果**（铺铜之后那一次的原始返回，节选）：

```json
{"rule":"JLCPCB Capability(Two Layers Board)","passed":true,"state":"passed","total":0,"failedItems":0,
 "groups":[{"name":"Clearance Error","count":0},{"name":"Clearance Error in the same footprint","count":0},
 {"name":"Physical Error","count":0},{"name":"Differential Pair Error","count":0},{"name":"Connection Error","count":0},
 {"name":"Netlist Error","count":0},{"name":"Panel Interference","count":0},{"name":"Creepage Error","count":0}],"ratlines":0}
```

用的规则集是新建工程自带的「嘉立创双层板工艺能力」，我没有改过任何规则。

### 2.7 导出生产文件

**干什么**：把设计变成工厂要的几种文件。

```bash
lceda-pro invoke --session $S --timeout 600000 --code-file ../../tools/eda/16-export-manufacturing.js --args '{"dir":".../outputs/manufacturing/"}'
```

| 文件 | 是什么 | 给谁用 |
|---|---|---|
| `outputs/manufacturing/gerber.zip` | 制版文件。里面每层铜、白字、阻焊各一个文件，外加 3 个钻孔文件（`.DRL`）和板框 | 做板子的工厂 |
| `outputs/manufacturing/bom.xlsx` / `bom.csv` | 物料清单：用了哪些料、各几颗、立创编号 | 买料、贴片 |
| `outputs/manufacturing/pick-and-place.xlsx` / `.csv` | 坐标文件：每颗料贴在板子哪个位置、转多少度 | 贴片机 |
| `outputs/manufacturing/board-3d.step` | 3D 模型（21 MB），可以拿去设计外壳 | 结构设计 |
| `outputs/manufacturing/pcb-netlist.enet` | PCB 一侧的网表（JSON） | 核对用 |

我解压核对过 Gerber 包：15 个文件，板框是 45.72 × 27.94 mm，钻孔文件里有 8 个过孔、Type-C 外壳的 4 个长孔、电池座的 2 个孔、开关的 2 个定位孔。

原理图一侧也能导出 BOM（`../../tools/eda/09-export-sch.js`），我比对过，和 PCB 一侧导出的逐字相同，所以只留了一份。

**没有调用任何下单接口**。命令行里有 `getPcbOrderUrl` 这类接口，官方文档写明它会生成真实的订单数据，所以一个都没碰。

### 2.8 3D

```bash
lceda-pro invoke --session $S --timeout 180000 --code-file ../../tools/eda/17-3d-preview.js --args '{"dst":".../outputs/pcb-3d.png","waitMs":15000}'
```

**她该看哪里**：`outputs/pcb-3d.png`，这就是板子焊好以后大概的样子。

## 3. 这块板的电路为什么这样设计

先说清楚：**下面的设计是我做的选择，按公式估算过，但没有仿真，也没有实物验证。** 引脚定义来自元件库里的符号；阈值、公式这些参数是我凭对芯片手册的记忆写的，**这次没有打开手册逐条核对**，标了「没核实」的地方请当成待查。

### 3.1 电是怎么走的

```
Type-C 口 ──5V──> 充电芯片 TP4056 ──> 电池正极 ──> 开关 ──> 555 和呼吸灯
                                        电池负极 ──> 保护电路 ──> 地
```

### 3.2 每个主要器件是干什么的

| 位号 | 料（立创编号） | 干什么 | 备注 |
|---|---|---|---|
| J1 | Type-C 母座 6 脚（C668623） | 插充电线。只有电源脚，不传数据 | 6 脚的比 16 脚的好焊 |
| R1、R2 | 5.1kΩ（C27834） | 接在 Type-C 的 CC1、CC2 两只脚到地之间。有了它，用两头都是 Type-C 的线也能充上电 | Type-C 的规定做法 |
| U1 | TP4056（C16581） | 锂电池充电芯片：把 5V 变成适合给一节锂电池充电的电流和电压，充满自动停 | 引脚定义来自库 |
| R3 | 5.1kΩ（C27834） | 接在 TP4056 的 PROG 脚，决定充电电流。按手册公式 1200 ÷ 5100 ≈ 0.24 A | **我的选择**：故意选小电流，小电池也安全，代价是充得慢。公式没核实 |
| LED2 + R4 | 红灯（C2295）+ 1kΩ | 正在充电时亮 | |
| LED3 + R5 | 绿灯（C2297）+ 1kΩ | 充满时亮 | |
| C1、C2 | 10µF（C15850） | 稳住充电芯片输入和电池两端的电压 | |
| J2 | 2 脚电池插座 PH2.0（C20504437） | 插锂电池 | **极性要核对**，见第 7 节 |
| U2 | DW01A（C351410） | 电池保护芯片：盯着电池电压，过充、过放、短路时发出「关断」信号 | 阈值没核实 |
| Q1 | FS8205A（C908265） | 两个开关管，听 U2 指挥，在电池负极这一侧把电路断开 | 经典搭配 |
| R6、C3、R7 | 100Ω、100nF、1kΩ | DW01A 的标准外围 | |
| SW1 | 拨动开关 MSK12C02（C431540） | 灯的总开关。只断开 555 这部分，充电不受影响 | 我假设中间脚是公共端，没核实 |
| U3 | TLC555IDR（C6987） | 555 定时器，产生一个慢慢升、慢慢降的电压 | **关键选择**，见 3.3 |
| R8、R9、C4 | 10kΩ、100kΩ、22µF | 决定呼吸一次多长时间。按 555 的公式 0.693 × (10k + 2 × 100k) × 22µF ≈ 3.2 秒 | 实际可能更快，见 3.4 |
| C5、C6、C7 | 100nF、100nF、10µF | 555 的稳压和滤波电容 | |
| Q2、Q3 | 三极管 MMBT3904 × 2（C20526） | 把 555 那个慢慢变化的电压，变成 LED 上慢慢变化的电流 | **我的设计**，见 3.3 |
| R10 | 100Ω（C17408） | 限制 LED 最大电流，估算最亮时约 12 到 15 mA | |
| LED1 | 红灯（C2295） | 呼吸灯本体 | 必须用红色或黄绿色，见 3.4 |

### 3.3 两个关键选择

**为什么不用最常见的 NE555**：普通 NE555 要 4.5V 以上才能工作，一节锂电池只有 3.0 到 4.2V，带不动。所以换成低电压版本 TLC555（记忆中最低 2V 就能工作）。两个电压数字都没核实，但「NE555 用单节锂电不够」这个方向我比较有把握。

**555 怎么做出「呼吸」**：555 本身只会输出高、低两种电平，灯只会一闪一闪。呼吸的效果来自它外接的那颗电容 C4：555 工作时，C4 上的电压会在电源电压的 1/3 和 2/3 之间慢慢来回爬。我没有用 555 的输出脚，而是用两个三极管（Q2、Q3）「偷看」C4 上的电压，让 LED 的电流跟着它走：电压爬高灯变亮，电压回落灯变暗。

估算（电池 3.7V 时）：C4 电压在 1.23V 到 2.47V 之间变化，减去两个三极管各吃掉的约 0.65V，R10 上的电压在 0 到 1.17V 之间，LED 电流在 0 到约 12 mA 之间。也就是能从全灭呼吸到比较亮。

### 3.4 我没把握的地方

1. **呼吸的波形和深度只是手算的**，没有仿真。三极管吃掉的电压会随温度和个体变化，实际可能是「不完全灭」或者「灭的时间偏长」。
2. **呼吸周期可能不是 3.2 秒**。C4 这种贴片电容加上电压后实际容量会缩水，我估计周期会缩到 2 到 2.5 秒。想调慢就把 R9 换大。
3. **Q2 会从 C4 上「偷」一点电流**。我估算最坏约 1.5 µA，而给 C4 充电的电流约 9 到 11 µA，应该不会让 555 停振，但余量算不上宽裕。
4. **LED1 不能换成白色或蓝色**。白、蓝灯自己要 3V 左右才亮，这个电路留给它的电压不够。
5. **边充电边开灯**：灯的耗电会让充电芯片判断「充满」稍微不准。灯电流不大，估计影响小，没验证。
6. **第一次插电池，灯可能不亮**。DW01A 这类保护芯片常常要先插一次充电线才「激活」。这是凭经验说的，没核实。
7. **库存没查**。元件库的搜索结果里没有库存数量。18 种料里，库里标「基础库」的 9 种（5 种电阻、10µF 和 22µF 电容、三极管、绿灯），标「扩展库」的 9 种（3 颗芯片、保护开关管、Type-C 座、电池座、开关、红灯、100nF 电容）。贴片时扩展库的料一般要另收费，这一条没核实。
8. **电源线没有加粗**，全板都是 10 mil。这块板电流最大约 0.25 A，够用，但不是讲究的做法。

## 4. 专项验证：能不能用命令行读出「某个器件每个引脚接在哪个网络上」

**能，而且有三条路。** 三条路读 555（位号 U3）得到的结果完全一致。

### 路一：原理图网表接口（推荐）

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/08-pin-nets.js --args '{"designator":"U3"}'
```

脚本的核心就一句：`JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'))`，返回里 `components[*].pinInfoMap[引脚号]` 带着 `name`、`number`、`net` 三个字段。

原始输出：

```json
{"ok":true,"value":{"designator":"U3","device":"TLC555IDR","lcsc":"C6987","footprint":"SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL","pins":[{"pin":"1","name":"GND","net":"GND"},{"pin":"2","name":"TRIG","net":"TH"},{"pin":"3","name":"OUT","net":""},{"pin":"4","name":"RESET","net":"VSW"},{"pin":"5","name":"CONT","net":"CTRL"},{"pin":"6","name":"THRES","net":"TH"},{"pin":"7","name":"DISCH","net":"DIS"},{"pin":"8","name":"VDD","net":"VSW"}]},"logs":[],"durationMs":20}
```

第 3 脚的 `net` 是空字符串，因为它是故意不接的。

### 路二：PCB 一侧读焊盘

```bash
lceda-pro invoke --session $S --code-file ../../tools/eda/08b-pin-nets-pcb.js --args '{"designator":"U3"}'
```

```json
{"ok":true,"value":{"designator":"U3","pads":[{"pad":"1","net":"GND"},{"pad":"2","net":"TH"},{"pad":"3","net":""},{"pad":"4","net":"VSW"},{"pad":"5","net":"CTRL"},{"pad":"6","net":"TH"},{"pad":"7","net":"DIS"},{"pad":"8","net":"VSW"}]},"logs":[],"durationMs":164}
```

这条路只有引脚号，没有引脚名（GND、TRIG 这些）。

### 路三：不开客户端，直接读工程文件

`.eprj3` 工程是一个文件夹，里面是纯文本。PCB 文件里每个焊盘有一条 `PAD_NET` 记录：

```bash
CID=$(grep '"type":"ATTR"' project/pcb/PCB1.epcb2 | grep '"key":"Designator"' | grep '"value":"U3"' | sed -E 's/.*"parentId":"([^"]+)".*/\1/' | head -1)
grep '"type":"PAD_NET"' project/pcb/PCB1.epcb2 | grep "$CID" | sed -E 's/.*"id":"(\[[^]]*\])".*"padNet":"([^"]*)".*/\1 -> \2/' | sed 's/\\"/"/g'
```

```
["PAD_NET","5f6ea0ae96a5922c","1","e30"] -> GND
["PAD_NET","5f6ea0ae96a5922c","2","e29"] -> TH
["PAD_NET","5f6ea0ae96a5922c","3","e28"] -> 
["PAD_NET","5f6ea0ae96a5922c","4","e27"] -> VSW
["PAD_NET","5f6ea0ae96a5922c","5","e23"] -> CTRL
["PAD_NET","5f6ea0ae96a5922c","6","e24"] -> TH
["PAD_NET","5f6ea0ae96a5922c","7","e25"] -> DIS
["PAD_NET","5f6ea0ae96a5922c","8","e26"] -> VSW
```

这条路只读不写。官方文档提醒过：编辑器开着的时候不要去改这些文件。

### 整板对账

把路一读回来的 88 只脚，和我的设计意图表 `nets.json` 逐脚比对：

```
pins in netlist: 88 | intended: 88 | mismatches: [] | extra: []
```

整板「每只脚 → 网络」的结果存在 `outputs/netlist/pin-to-net.json`。

### 对参赛项目有用的三点

- 路一要先打开原理图图页，并等画面刷新完（`waitForAllDocsConsistent`）再读，否则可能读到旧数据。这是接口文档的说法，我每次都是这样做的，没有试过不等会怎样。
- 网络名会被自动转成大写（接口文档的说法；我用的名字本来就是大写，没有反过来验证）。
- 路一同时给出引脚名、器件型号、立创编号、封装，一次调用拿全。

## 5. 踩到的坑

1. **探测脚本找不到大陆版 Mac 应用**（开工前主会话已遇到）：Skill 自带的探测脚本按 `*lceda*pro*` 找应用，而大陆版 Mac 应用叫「嘉立创EDA(专业版).app」，名字里没有这串英文。在 PATH 上放一个叫 `lceda-pro` 的软链（`~/.local/bin/lceda-pro`）之后才通过。没有运行安装包里的 `setup-cli.sh`。
2. **照官方文档建工程，会多出一套板子**。文档说新建工程是空的，要自己建原理图、PCB、板子。实际上 4.1.123 新建工程时已经自带一套（Board1 + 原理图 + PCB + 一个面板），再照文档建就重复了。我删掉了自己多建的那套，把原理图改回叫 Schematic1。当时的脚本保留了多建一套的写法；迁移后 `tools/eda/02-create-project.js` 已改成先等自带的那套出现、等不到才补建、补建后发现成了两套就删掉自己建的。
3. **批量搜索接口报错**。`batchSearchDevices`（文档推荐的选型接口）直接报错：`unexpected batch-search response shape: "result.lists" is not an array`。换成 `search`（模糊搜索）就能用。原因没查。
4. **模糊搜索会混进「假编号」**。搜 TP4056，第一条是 `C9900002169`。接口文档管这种 C99 开头的叫「社区伪编号」。我的做法是用完整型号搜，再挑有厂家名的那条。
5. **工程默认存在「文档 / LCEDA-Pro / projects」下面**，建的时候不能指定位置。我是建完以后关掉窗口，把文件夹搬到这里的 `project/`，再用 `lceda-pro open --path` 打开。之后读写、导出都正常。
6. **原理图右下角一大块是标题栏**。第一次放器件时，最下面一排压在了标题栏上，只好全删了整体上移重放。A4 图纸右下角大约 700 × 200 个单位的区域不要放东西。
7. **有的符号引脚不在网格上**。红色 LED（C2295）的符号，引脚比锚点偏了 14 个单位，放上去 ERC 就报 6 条「不在网格上」。要先放、读回引脚坐标、再微调位置。
8. **CSV 其实是 UTF-16 编码**。导出的 BOM 和坐标文件 `.csv` 直接打开可能乱码。我已经转成了 UTF-8（`bom.csv`、`pick-and-place.csv`），`.xlsx` 版本不受影响。
9. **Gerber 压缩包里有一个中文文件名是 GBK 编码**（一份「如何进行 PCB 下单」的说明，里面只有一个帮助链接），Mac 自带的 `unzip` 解它会报 `write error (disk full?)`。磁盘没满，其余 14 个文件都正常解出。
10. **半离线模式下 `getLibrariesPaths` 不能用**，报「非全离线客户端环境无法调用本接口」。不影响流程。
11. **3D 预览的两个辅助接口报错**（`getEngineInfo` 报「读取 3D 预览引擎信息失败」，`getCamera` 报「指定的主题消息在对应的画布内没有相关订阅」），截图本身成功了。所以这张 3D 图是默认视角，这次没能用命令调角度。

## 6. 没做成的事

- **没有仿真**。客户端有仿真接口，这次没试。
- **白字（丝印）有压叠**。几个位号（U2、Q1、R9、C4、C5、Q3）被零件或别的字盖住了，看 `outputs/pcb-3d.png` 就能发现。不影响电气，只是不好认。没修。
- **没有加安装孔**，也没有在板上印电池正负极标记和板名。
- **原理图是「标名字」的画法**，不是用线连起来的，可读性一般。
- **没查库存和价格**。
- **手册没核对**。第 3 节里标了「没核实」的参数都是。
- **窗口关了，但客户端进程还在**（Dock 里可能还有图标）。Skill 规定不许我执行 `stop`，需要的话请手动退出。
- 原题提到「请先安装 Skill」，这一步是主会话做的，不在我这次的范围里。

## 7. 需要她本人做的事

**只能本人做的**：登录嘉立创账号、下单、付款、决定要不要发布工程。这次全程没有登录，也没有生成任何订单。

**下单前建议核对**（按重要程度排）：

1. **电池插座 J2 的正负极**。现在是第 1 脚接正极、第 2 脚接负极。不同厂家的电池线序不一样，插反有烧坏芯片的风险。拿到电池后对着 `outputs/pcb-2d.png` 右上角看一眼（焊盘上写着 VBAT 和 BATN，VBAT 是正）。
2. **找一个懂电路的人看一眼 `outputs/schematic.png`**，重点看 555 和两个三极管那部分（3.3 节），这是我自己设计、没验证的部分。
3. **Type-C 口伸出板边多少**。3D 图里接口看起来伸出板子左边一截，我没有对照手册确认这个量对不对。
4. **开关 SW1 的引脚**。我用的是第 1、2 脚，按「中间脚是公共端」的常规假设。
5. **想用多大的电池**。现在充电电流约 0.24 A，适合 250 mAh 以上的电池。电池很大的话充得慢，可以把 R3 换小（比如 2kΩ 对应约 0.6 A）。
6. 在界面里打开工程亲眼看一遍：`lceda-pro open --path "./project/锂电555呼吸灯练习.eprj3"`，或者在客户端里用「打开工程」选这个文件。

## 8. 文件清单

都在 `./` 下面：

| 路径 | 是什么 |
|---|---|
| `project/锂电555呼吸灯练习.eprj3` | 工程入口文件（原理图在 `project/sch/Schematic1/P1.esch2`，PCB 在 `project/pcb/PCB1.epcb2`） |
| `outputs/schematic.png` | 原理图 |
| `outputs/pcb-2d.png` | PCB 走线图 |
| `outputs/pcb-3d.png` | 3D 渲染图 |
| `outputs/manufacturing/` | 生产文件：`gerber.zip`、`bom.xlsx`、`bom.csv`、`pick-and-place.xlsx`、`pick-and-place.csv`、`board-3d.step`、`pcb-netlist.enet` |
| `outputs/netlist/` | 网表：`netlist-jlceda.json`、`netlist-protel2.net`、`pin-to-net.json` |
| `board.json` | 板级配置（迁移时新加）：一句话、工程名、板框尺寸、布线策略、没核实的地方 |
| `parts.json` `nets.json` `pcb-layout.json` | 三张表：器件表、连接表、布局表（原来在 `scripts/` 里，迁移时挪到本目录） |
| `../../tools/eda/` | 编辑器脚本，全仓库只留这一份（原来在本目录的 `scripts/` 里） |
| `evidence/` | 通用入口重跑的结果：`REPORT.md`（逐步结果）、`report.json`、`steps.jsonl`、`last-run.txt`（屏幕输出）、`gate1-whole-board.txt`（逐脚对账）。第一次手工跑时每一步命令的原始返回没有放进公开仓库 |

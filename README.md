# one-line-board · 一句成板

说一句话，得到一块能下单的电路板。每一步都要过得了检查，过不了就停下来说清楚卡在哪。

#嘉立创EDA AI生态热身赛

## 这是什么

一个基于嘉立创 EDA 专业版命令行（CLI）和 `.eprj3` 工程文件的 Agent Skill（AI Agent 赛道）。

- [`SKILL.md`](SKILL.md)：教 agent 怎么从一句话出发，问清规格、选型、核官方资料、写三张表、调工具、按检查结果改表重跑。
- [`tools/`](tools/)：通用工具。一个入口 `tools/olb.py`，给它一个板子目录，它按固定的 17 步从建工程跑到生产文件，每一步一道机器判的闸门。
- [`boards/`](boards/)：已经走通的板子（三块，状态见下表）。每块板只放自己的东西：一句话、三张表、板级配置、特有的检查、过程记录、产出。

做法是一级一级往上走：从最简单的板开始，每一类板都真的从一句话走到生产文件，其中一部分真的打样、焊接、上电。走不通的地方原样记下来。

分工：电路怎么设计、器件摆哪，是 agent 写进表里的判断；每一步过没过，由工具从编辑器读回来的数字说了算。

## 板子阶梯（计划，会随着实际情况调整）

| 级 | 板子 | 这一级要学会什么 | 状态 |
|---|---|---|---|
| 1 | 锂电池供电的 555 呼吸灯板，Type-C 充电（官方练习题） | 充电、电池保护、最基本的模拟电路 | 工程和生产文件已出，ERC、DRC 各 0 条；已用通用工具重跑一遍，结果一致；**没仿真、没打样**。见 [`boards/01-555-breathing-light/`](boards/01-555-breathing-light/README.md) |
| 2 | ESP32-S3 最小系统板 | 单片机模组、下载口、供电 | 工程和生产文件已出，ERC、DRC 各 0 条；模组 41 脚和乐鑫官方引脚表逐脚对过（40 脚同名，第 41 脚官方叫 EPAD、库里叫 GND）；已用通用工具重跑两遍（第二遍换了极速布线引擎），结果一致；**没仿真、没打样**。见 [`boards/02-esp32s3-minimal/`](boards/02-esp32s3-minimal/README.md) |
| 3 | 传感器采集板：在第 2 级上加温湿度传感器（AHT20）和六轴运动传感器（LSM6DS3TR-C），都走 I2C | I2C 总线、传感器、在已有板上改版 | 工程和生产文件已出，17 步闸门全过：30 颗器件，ERC、DRC 各 0 条，逐脚对账 170 只脚差异 0，两颗传感器的库符号对官方引脚表全部一致（6 脚、14 脚），I2C 地址 0x38 / 0x6A 不冲突。**不是一次走通的**：原来的布线引擎换了三版布局都没布通，先照实标了「没走通」；之后换成客户端文档推荐的极速布线引擎才通。**没仿真、没打样**。见 [`boards/03-esp32s3-sensors/`](boards/03-esp32s3-sensors/README.md) |
| 4 | 音频板：麦克风、功放、喇叭 | I2S 音频 | 没开始 |
| 5 | 摄像头板 | 排线座、并口摄像头 | 没开始 |
| 6 | 舵机或电机驱动板 | 功率器件、散热 | 没开始 |
| 7 | 会看会说的小设备板 | 把前几级合在一起 | 没开始 |

## 每一步的检查

- 器件引脚逐脚核对（判定方法来自公开考题 [SamePinout](https://huggingface.co/datasets/shimmerhuang/same-pinout)）
- 电气规则检查（ERC）
- 设计规则检查（DRC）
- 这块板特有的检查（比如天线下面不能有铜）
- 生产文件核对（文件齐不齐、板框尺寸、器件数）

板厂工艺检查目前只做到 DRC 用的规则集是「嘉立创双层板工艺能力」，没有另外对接板厂的检查。

## 安装

需要：

| 要什么 | 版本 | 说明 |
|---|---|---|
| 嘉立创 EDA 专业版桌面客户端 | 4.1.118 以上（实测 4.1.123，大陆版，macOS） | 网页版没有命令行。用**半离线模式**，不需要登录 |
| 客户端自带的命令行 | `lceda-pro`（大陆版）或 `easyeda-pro`（国际版）在 PATH 上 | 名字不一样时用环境变量 `OLB_CLI` 指定 |
| 官方 CLI Skill | [easyeda/easyeda-cli-skill](https://github.com/easyeda/easyeda-cli-skill) | agent 驱动客户端的规矩以它为准 |
| Python | 3.9 以上（整套流程实测 3.14.6；自测和离线比对在 3.9.6 上也跑过） | 只用标准库，不用装任何包 |
| `pdftotext`、`pandoc` | 可选 | 只在把官方手册转成文本、摘录原文时用 |

步骤：

```bash
# 1. 装嘉立创 EDA 专业版桌面客户端，打开一次，切到半离线模式
# 2. 装官方 CLI Skill（放进你的 agent 的 skills 目录），跑它的探测脚本
bash <官方 Skill 目录>/scripts/detect-easyeda-cli.sh --doctor
lceda-pro mode query          # 应该返回 HALF_OFFLINE

# 3. 取本仓库，把它也放进 agent 的 skills 目录（Claude Code 是 ~/.claude/skills/）
git clone https://github.com/perhapslove/one-line-board.git
ln -s "$PWD/one-line-board" ~/.claude/skills/one-line-board

# 4. 不开客户端的自测
cd one-line-board
python3 tools/selftest.py
```

Mac 上的大陆版有一个坑：应用叫「嘉立创EDA(专业版).app」，官方探测脚本按英文名找不到它。在 PATH 上放一个叫 `lceda-pro` 的软链，指向应用包里的 `Contents/MacOS/LCEDA-Pro` 就行。

## 运行

都在仓库根目录下运行。

```bash
python3 tools/selftest.py                                   # 自测：三张表和配置是否自洽（不开客户端）
python3 tools/olb.py steps                                  # 列出 17 步
python3 tools/olb.py run boards/01-555-breathing-light --fresh    # 从建工程开始把一块板整个重做
python3 tools/olb.py run boards/02-esp32s3-minimal --from pcb-place   # 从某一步接着跑到底
python3 tools/olb.py run boards/02-esp32s3-minimal --only drc     # 只跑一步
python3 tools/olb.py search "AP2112K-3.3TRG1"               # 到编辑器元件库里搜料
python3 tools/olb.py libpins C51118 C967633                 # 读元件库里几颗料的符号引脚表（不用工程）
python3 tools/olb.py pins boards/02-esp32s3-minimal U1      # 读工程里一颗器件：型号、封装、每只脚接到哪
python3 tools/olb.py compare boards/02-esp32s3-minimal U1 --lcsc C47773   # 给一颗候选替代料，逐脚比对
python3 tools/olb.py samepinout <questions-v0.jsonl>        # 用 SamePinout 考题回归逐脚比对的判定
```

`run` 的 17 步：探测客户端 → 建工程 → 放器件 → 连线 → ERC → 关卡一逐脚对账 → 板级检查（原理图阶段）→ 导入 PCB → 布局和板框 → 自动布线 → 电源线加粗 → 铺铜 → 补布地线 → DRC → 板级检查（PCB 阶段）→ 导出生产文件 → 截图。

- 每一步结束写一行机器可读的结果（步骤名、过没过、关键数字、证据文件）到板子目录的 `evidence/steps.jsonl`，最后汇成 `evidence/report.json` 和给人看的 `evidence/REPORT.md`；屏幕输出另存一份 `evidence/last-run.txt`。
- 任何一道闸门不过，入口就停下，用大白话说卡在哪、改哪张表、从哪一步重跑，退出码非零。
- 命令的原始返回存在板子目录的 `_raw/`，里面可能有本机路径，不进版本库。
- 入口只关自己开的编辑器窗口。它不登录、不下单、不发布工程。
- `--fresh` 会把板子目录里已有的 `project/` 挪到 `_raw/` 里留一份，再从头建。

一块新板要准备的四个文件（格式见 [`SKILL.md`](SKILL.md) 第 4 节）：`board.json`（板级配置）、`parts.json`（放什么）、`nets.json`（谁接谁）、`pcb-layout.json`（板上摆哪）。

## 测试案例和预期结果

下面的预期结果都是 2026-12-04 在 macOS、大陆版 4.1.123、半离线模式下实际跑出来的。

### 案例 0：自测（不开客户端，几秒）

```bash
python3 tools/selftest.py
```

预期最后一行是 `自测结果：全部通过`，退出码 0：

```
[逐脚比对核心] 过
[01-555-breathing-light] 过  错 0  提醒 0  器件 29 颗、引脚 88 只、网络 23 个、有意不接 3 只、板子 45.72 x 27.94 mm、板级检查 0 项
[02-esp32s3-minimal] 过  错 0  提醒 0  器件 22 颗、引脚 138 只、网络 46 个、有意不接 7 只、板子 33.53 x 52.07 mm、板级检查 2 项
  替代料比对案例 3 个：过
[03-esp32s3-sensors] 过  错 0  提醒 0  器件 30 颗、引脚 170 只、网络 47 个、有意不接 12 只、板子 33.53 x 66.04 mm、板级检查 6 项
  替代料比对案例 3 个：过
自测结果：全部通过
```

### 案例 1：01 号板，555 呼吸灯（约 2 分钟）

```bash
python3 tools/olb.py run boards/01-555-breathing-light --fresh
```

预期 17 步全过，退出码 0。关键数字：

| 闸门 | 预期 |
|---|---|
| 放器件 / 连线 | 29 颗；88 只脚，其中 85 段引出线、3 只标了不接 |
| ERC | 0 条 |
| 关卡一：逐脚对账 | 88 只脚，差异 0；29 颗料的立创编号全部对上 |
| 自动布线 | 0 根没连上（约 22 秒；线段数每次不同，实测 248 到 285 之间） |
| DRC | 0 条，飞线 0 根，规则集 JLCPCB Capability(Two Layers Board) |
| 生产文件 | 7 个文件；Gerber 包 15 个文件、其中 3 个钻孔文件；板框 45.72 × 27.94 mm；BOM 18 行 29 颗；坐标文件 29 行 |

实际跑出来的记录：[`boards/01-555-breathing-light/evidence/REPORT.md`](boards/01-555-breathing-light/evidence/REPORT.md)。

### 案例 2：02 号板，ESP32-S3 最小系统板（约 1 分半）

```bash
python3 tools/olb.py run boards/02-esp32s3-minimal --fresh
```

预期 17 步全过，退出码 0。关键数字：

| 闸门 | 预期 |
|---|---|
| 放器件 / 连线 | 22 颗；138 只脚，其中 131 段引出线、7 只标了不接 |
| ERC | 0 条 |
| 关卡一：逐脚对账 | 138 只脚，差异 0 |
| 关卡二：模组符号对乐鑫官方引脚表 | 41 只脚，一致 40、不一致 1（第 41 脚官方叫 EPAD、库里叫 GND，已登记） |
| 自动布线（先跳过 GND） | 极速引擎，第 1 次就 0 根没连上，约 2 秒，369 段线、25 个过孔（同一份输入实测两次相同） |
| 电源线加粗 | 3V3、VBUS 加到 20 mil，10 小段因为间距退回 10 mil，剩下的间距错误 0 |
| 铺铜 + 补布地线 | 铺铜后剩 2 处接地没连上，补布后 0（补布后 476 段线、31 个过孔） |
| DRC | 0 条，飞线 0 根 |
| 天线禁布 | 天线区里的铜 0 处，天线在板框外面 |
| 生产文件 | 7 个文件；Gerber 包 15 个文件、其中 3 个钻孔文件；板框 33.528 × 52.070 mm；BOM 15 行 22 颗；坐标文件 22 行 |

实际跑出来的记录：[`boards/02-esp32s3-minimal/evidence/REPORT.md`](boards/02-esp32s3-minimal/evidence/REPORT.md)。

### 案例 2b：03 号板，ESP32-S3 传感器板（约 1 分半）

```bash
python3 tools/olb.py run boards/03-esp32s3-sensors --fresh
```

预期 17 步全过，退出码 0（2026-12-04 20:50 实测）。关键数字：

| 闸门 | 预期 |
|---|---|
| 放器件 / 连线 | 30 颗；170 只脚，其中 158 段引出线、12 只标了不接 |
| ERC | 0 条 |
| 关卡一：逐脚对账 | 170 只脚，差异 0 |
| 关卡二 | AHT20 6 只脚一致 6 / 不一致 0；LSM6DS3TR-C 14 只脚一致 14 / 不一致 0；模组一致 40 / 不一致 1（已登记） |
| I2C 总线检查 | 上拉 2 / 2 条合格；地址 0x38、0x6a；问题 0 个 |
| 布局 | 板子 33.53 × 66.04 mm；禁止区域建出 7 块 |
| 自动布线（先跳过 GND） | 极速引擎，第 1 次就 0 根没连上，约 2 秒，464 段线、40 个过孔 |
| 电源线加粗 | 23 小段退回 10 mil，剩下的间距错误 0 |
| 铺铜 + 补布地线 | 铺铜后剩 10 处，补布后 0（623 段线、53 个过孔） |
| DRC | 0 条，飞线 0 根 |
| 天线禁布 / 传感器摆放 | 天线区里的铜 0 处；温湿度传感器离稳压芯片 26.38 mm、去耦电容最远 3.46 mm、传感器底下的铜 0 处 |
| 生产文件 | 7 个文件；Gerber 包 15 个文件、其中 3 个钻孔文件；板框 33.528 × 66.040 mm；BOM 19 行 30 颗；坐标文件 30 行 |

这块板用原来的布线引擎（`board.json` 里把 `routing.engine` 改回 `completion`）是布不通的：同一份布局试了 5 次，每次剩 2 到 5 根。经过见 [`boards/03-esp32s3-sensors/README.md`](boards/03-esp32s3-sensors/README.md)。

它的替代料比对案例：

```bash
python3 tools/olb.py compare boards/03-esp32s3-sensors U4 --lcsc C126672  --expect same        # LSM6DSLTR：引脚排列相同
python3 tools/olb.py compare boards/03-esp32s3-sensors U4 --lcsc C2655100 --expect different   # LSM6DSOTR：第 10、11 脚不同
python3 tools/olb.py compare boards/03-esp32s3-sensors U4 --lcsc C1850418 --expect different   # ICM-42688-P：11 只脚不同
```

### 案例 3：读工程 + 替代料逐脚比对（每条约 10 秒）

在 02 号板的工程上，把稳压芯片 U1（AP2112K-3.3TRG1）和元件库里另外三颗 5 脚稳压芯片逐脚比。

```bash
python3 tools/olb.py pins boards/02-esp32s3-minimal U1
python3 tools/olb.py compare boards/02-esp32s3-minimal U1 --lcsc C47773 --expect same
python3 tools/olb.py compare boards/02-esp32s3-minimal U1 --lcsc C15651 --expect different
python3 tools/olb.py compare boards/02-esp32s3-minimal U1 --lcsc C82942 --expect different
```

`pins` 的预期输出：

```
U1：AP2112K-3.3TRG1（DIODES(美台)，立创编号 C51118），封装 SOT-25-5_L2.9-W1.6-P0.95-LS2.8-BL
来源：编辑器命令行现读（SCH_Netlist.getNetlist）
引脚号  引脚名    接到的网络
1       VIN       VBUS
2       GND       GND
3       EN        VBUS
4       NC        （没接）
5       VOUT      3V3
```

三次 `compare` 的预期（退出码都是 0；结论和 `--expect` 不符时退出码非零）：

| 候选料 | 结论 | 不一致的脚，以及它在工程里接到哪 | 存下的结果 |
|---|---|---|---|
| RT9013-33GB（立锜，C47773） | 引脚排列相同 | 无 | [`U1-vs-C47773.md`](boards/02-esp32s3-minimal/substitutes/U1-vs-C47773.md) |
| RT9193-33GB（立锜，C15651） | 引脚排列不同 | 第 4 脚：原料 NC，候选料 BP；这只脚在工程里没接 | [`U1-vs-C15651.md`](boards/02-esp32s3-minimal/substitutes/U1-vs-C15651.md) |
| ME6211C33M5G-N（南京微盟，C82942） | 引脚排列不同 | 第 2 脚：GND 对 VSS，接 GND；第 3 脚：EN 对 CE，接 VBUS | [`U1-vs-C82942.md`](boards/02-esp32s3-minimal/substitutes/U1-vs-C82942.md) |

第三个例子是故意放的：GND / VSS、EN / CE 很可能只是两家叫法不同，但只比名字的规则会把它判成「不同」。工具不替人下「其实一样」的结论，这要看两边的手册。

不开客户端也能复核：`python3 tools/selftest.py` 会用存下的候选料引脚表（`substitutes/lib-*.json`）和已导出的工程网表把这三个案例重算一遍。

### 案例 4：用 SamePinout 考题回归判定规则（不开客户端，几秒）

```bash
curl -L -o questions-v0.jsonl https://huggingface.co/datasets/shimmerhuang/same-pinout/resolve/main/data/questions-v0.jsonl
python3 tools/olb.py samepinout questions-v0.jsonl
```

预期：`SamePinout 回归：204 道题，判定和标准答案一致 204 道，不一致 0 道`。

这一条验证的是「工具里的逐脚比对函数和考题的判定规则是同一个规则」，是程序对程序。它不是模型拿这个 Skill 去答题的成绩。

### 闸门拦不拦得住

拿 01 号板的表故意改错两处，在仓库外的临时目录里跑过：

- 把连接表里 U3 第 2 脚期望的引脚名从 `TRIG` 改成 `TRIGGER`：停在 `wire`，报「引脚名对不上：连接表里写的是 TRIGGER，库符号上是 TRIG」，一根线都没画，退出码 1。
- 把器件表里红色 LED 的 x 坐标从 876 改成 880：`place` 提示有 2 只脚不在网格上，停在 `erc`，报 3 条「不在网格上」，退出码 1。

## 目标验收表

立项时写的目标，逐条对照现在的实际情况。

| 立项目标 | 现状 | 依据，以及差在哪 |
|---|---|---|
| 做一个基于嘉立创 EDA CLI 和 .eprj3 工程文件的 Agent Skill | 做到了 | `SKILL.md` + `tools/`；工程是 `.eprj3` 文件夹工程，全程用客户端命令行驱动 |
| 1. 读工程：通过 CLI 读取工程里指定器件的型号、封装和各引脚的连接 | 做到了 | `olb.py pins`（案例 3）。数据来自编辑器的网表接口。加 `--offline` 时读的是之前用 CLI 导出的网表文件；没有做「不经 CLI、直接解析 .eprj3 里的源文件」这条路 |
| 2. 逐脚核对：给一颗候选替代料，逐脚比对引脚号与引脚名，列出不一致的脚，以及这些脚在当前工程里接到哪里 | 做到了 | `olb.py compare`（案例 3，三个例子）。候选料一侧读的是元件库符号的引脚，不是厂家手册 |
| 3. 给出结论和依据：只判「引脚排列相同 / 不同」，不同的列出要改的地方；不替用户断言「可以直接替换」 | 做到了 | 输出只有这两种结论，带逐脚表；每份结果末尾写明不判断电气参数、封装和功能 |
| 4. 可复核：结论来自工程文件和引脚表的程序比对 | 做到了 | 比对是 `tools/pincmp.py` 里的纯函数；候选料引脚表和结果存在 `substitutes/`，自测能离线重算 |
| 验收：至少 3 个可运行的测试案例 | 做到了 | 案例 0 到 4；其中要开客户端的是案例 1、2、3 |
| 验收：用 SamePinout 考题做回归验收 | 部分 | 做了的：判定函数对 204 道题的标准答案，204 道全部一致（案例 4）。没做的：让 agent / 模型带着这个 Skill 去答这套题、记成绩 |
| 验收：在同一组案例上实测多家模型厂商 | 没做 | 到目前为止只有一家模型（Claude，经 Claude Code）驱动过这套工具 |
| 仓库首页那句话：说一句话，得到一块能下单的板 | 部分 | 做到的：三张表到生产文件这一段是一条命令、17 道闸门，三块板都整块重跑通过。「一句话到三张表」这一段靠 agent 照 `SKILL.md` 做；12-04 晚上第一次拿它从头做第三块板（传感器板）：原理图那一半一次过；PCB 自动布线先是三版布局都没布通、照实交回，之后做了一个事先定好判据的实验，换成极速布线引擎才走到生产文件。没做到的：三块板都没仿真、没打样，「能下单」只指文件齐、检查过，不指电路验证过 |

## 已知限制

环境：

- 只在 macOS、大陆版 `lceda-pro` 4.1.123、半离线模式下跑过。Windows、Linux、国际版、在线模式都没试。
- 接口大多标着 beta，客户端升级后可能要改脚本。

流程：

- **自动布线有两种引擎，差别很大。** 常规引擎（`routing.engine` 不写或写 `completion`）每次结果不一样：02 号板同一份布局布 4 次，剩 1、1、0、0 根；03 号板换三版布局布 11 次，每次剩 2 到 9 根，没有一次通。极速引擎（`ultra-fast`，客户端文档对命令行推荐的）在 02、03 两块板上都是第 1 次就布通，约 2 秒，同一份输入结果相同。02、03 现在用极速引擎；01 号板没改、没重跑，用的还是常规引擎。
- 极速引擎是 12-04 晚上才接进来的，只在两块板上用过。已知它不躲器件上不镀铜的孔（要在 `pcb.keepouts` 里自己配禁布区，两块板的 Type-C 座都配了）；补布地线时不认铺出来的铜皮，会把接地用线再连一遍；它布线用的规则和 DRC 规则集是否一致没有逐项核对，以布完后 DRC 0 条为准。
- 有界实验里备选的另外两条路（改四层板、减少引出的引脚）没有试；工具目前只支持双面板。
- 布局靠 agent 或人在 `pcb-layout.json` 里写坐标，没有自动布局。这是最可能要返工的一步。
- 铺铜之后，会话里读到的飞线偶尔是旧的（01 号板 8 次里 2 次）。入口的对策是拿不准时重开工程再读，最后那道 DRC 一律对着重开的磁盘工程跑。
- 只支持：一张原理图页、双面板、矩形板框、两面整板铺一个网络（一般是 GND）。可以按表建矩形的禁止区域（禁铺铜、禁布线）；铺铜和极速引擎认这些区域，是在 03 号板上读回来确认的。
- 原理图是「每只脚引一小段线、写上网络名」的画法，连接是对的，不好看。
- 白字（丝印）压叠没有处理；3D 截图的视角调不了。
- 已经连过线的工程不能单独重跑连线这一步，要从放器件重跑。

检查能防什么、防不了什么：

- 关卡一防「以为接了其实没接上 / 接错了」，防不了设计意图本身是错的。
- 关卡二（库符号对官方引脚表）每块板要自己写解析官方表格的那几行，目前做了 02 号板的模组和 03 号板的两颗传感器。官方表在 PDF 里是图片时（03 号板的 AHT20），「官方」一侧是 agent 看图抄的，不是程序解析的。
- 替代料比对只比引脚号和引脚名。名字相同不代表能换（电气参数、封装尺寸、功能都没比）；名字不同也可能只是叫法不同。多子部件的符号只读第一个部件。
- DRC 用的是新建工程自带的规则集，没有改过规则。
- 没有仿真，没有查库存和价格，没有对接下单。

## 仓库结构

```
SKILL.md                    给 agent 的工作手册
tools/
  olb.py                    统一入口
  pincmp.py                 逐脚比对的纯函数（关卡一、两张引脚表互比、SamePinout 回归）
  selftest.py               不开客户端的自测
  eda/                      在编辑器里跑的脚本，全仓库只有这一份
boards/<序号>-<名字>/
  board.json                板级配置
  parts.json nets.json pcb-layout.json    三张表
  checks/                   这块板特有的检查（可选）
  substitutes/              替代料比对的例子（可选）
  README.md                 写给人看的过程记录
  project/                  .eprj3 工程
  outputs/                  原理图、2D、3D 截图，网表，生产文件
  evidence/                 整理过的证据：运行报告、关卡结果、官方资料摘录
  _raw/                     命令的原始返回（不进版本库）
```

## 现在的状态

2026-12-04 立项。当天两块板从一句话手工走到生产文件，晚上把流程抽成通用工具，并用两块板各重跑一遍做回归，ERC、DRC、逐脚对账差异数和手工那次一样，都是 0。

同一天晚上拿第三块板（传感器采集板）从一句话开始照 `SKILL.md` 走：选型、核官方资料、改表、原理图、两道关卡都一次过了；PCB 自动布线换了三版布局都没布通，先把这块板标成「没走通」。随后按事先说死的判据（信号线全部布通、DRC 0 条、板级检查全过）做了一个有界实验，第一条路「换成客户端文档推荐的极速布线引擎」成了：03 号板 17 步全过，02 号板换引擎后回归也是 17 步全过。下一步是第 4 级（音频板）。

## 许可

MIT，见 [LICENSE](LICENSE)。`boards/*/evidence/official/` 里是器件厂商官方资料的原文摘录，版权归各厂商，只为核对出处而引用。

板子都是 AI 生成、没有经过实物验证的设计，照着打样的风险自负；每块板的 README 里写了没核实的地方。

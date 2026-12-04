---
author: Claude 子 agent（Claude Code 派出的子会话，无人值守运行；模型 claude-opus-5-5）
date: 2026-12-04
layer: AI 草稿·未过目
status: 走通。`python3 tools/olb.py run boards/05-esp32s3-camera --fresh` 17 步闸门全过（同一份输入从建工程整块跑了 3 遍，数字相同）：39 颗器件，ERC 0 条，DRC 0 条，逐脚对账 202 只脚差异 0；排线座 24 脚对两份官方摄像头排线脚定义一致 24、不一致 0；三颗新器件的库符号对官方引脚表全部一致；8 项板级检查全过。最大的没核实：没取到任何一家摄像头模组的机械图，「排线插进去，模组第 1 脚落在座子第 1 脚上」没核实（插反会把 1.3 V 直接碰到模组的地，记录里给了通电前的万用表测法）。电路没仿真、没打样、没人复核
client: 嘉立创EDA 专业版 4.1.123（大陆版，lceda-pro），半离线模式，全程没登录
skill: 本仓库 SKILL.md + 官方 easyeda-cli Skill
previous: 板子阶梯第 2 级 = ../02-esp32s3-minimal/README.md（本文写「第 2 级」指的就是它）；第 4 级 = ../04-esp32s3-audio/README.md
---

# 板子阶梯第 5 级：ESP32-S3 + 24 脚排线座接 DVP 并口摄像头

题目（一句话）：

> 在第 2 级那块 ESP32-S3 最小系统板的基础上，加一个摄像头接口：24 脚排线座，接常见的 DVP 并口摄像头（例如 OV2640 一类），板上给摄像头供好它要的几路电。

## 0. 一句话结论

**走通了**：17 步闸门全过，生产文件（Gerber、BOM、坐标、3D）是闸门全过的版本。

- 模组**不换**，仍是第 2 级的 ESP32-S3-WROOM-1-N8R2：它本来就带 2 MB PSRAM（存图像要用），而且是 Quad PSRAM，不占 IO35～IO37。摄像头的 16 只脚一只都没用 IO26～IO37，以后换成 8 MB Octal PSRAM 的 N8R8，这张引脚表不用改。
- 摄像头接法**照抄乐鑫自己的开发板 ESP32-S3-EYE**：14 根并口和 SCCB 线接哪只 GPIO，和它的原理图、它的示例代码 `who_camera.h` 两处都一样；另给 PWDN、RESET 各一只脚（IO14、IO21）。
- 排线座 24 只脚接什么，对了**两份官方**的摄像头排线脚定义：OmniVision 自己的「OV2640 FLEX 24」和乐鑫 ESP32-S3-EYE 的 J4。两份彼此一致 24/24，板子对它们一致 24、不一致 0。
- 三路电：DOVDD（数字 IO）2.8 V、AVDD（模拟）2.8 V 经 4.7 Ω + 4.7 µF 滤波、DVDD（数字核心）**1.3 V**。这里和乐鑫的板子**不一样**：乐鑫给 DVDD 1.5 V，OmniVision 的手册写 1.24～1.36 V、应用笔记写 1.3 V，我按 OmniVision 的。两颗稳压芯片从 USB 的 5 V 取电，不压 3.3 V 那颗只有 600 mA 的稳压芯片。
- PCB 布线第 1 次就布通，DRC 0 条；排线座贴左边板边、开口朝外；三路电的去耦电容离排线座电源脚 4.15～4.42 mm；XCLK 走线 14.66 mm、PCLK 24.37 mm（判据 25 mm 以内，PCLK 余量很小）。

**能不能下单**：文件齐、闸门全过。**我不建议现在就下单**，先做第 10 节那两件事：确认手上的摄像头模组排线第 1 脚在哪一面、DVDD 用 1.3 V 还是 1.5 V。

**我对「打样焊好后能工作」的把握：大约四成**（推断，理由在第 9 节）。最大的一块不确定是排线插进去方向对不对，这一条一块板没打出来之前，桌上就能用万用表查清楚（第 10 节）。

## 1. 进度表

通用入口的 17 步，逐步结果在 `evidence/REPORT.md`（自动生成）。下面是最后一次 `--fresh`（2026-12-04 23:44）的结果；前两次整块跑的数字和它相同。

| # | 步骤 | 状态 | 关键数字 / 证据 |
|---|---|---|---|
| 1 | 探测客户端 | 过 | 大陆版 4.1.123，半离线，没登录 |
| 2 | 建工程 | 过 | 一次建成，正好一套板子；`project/ESP32-S3摄像头板.eprj3` |
| 3 | 放器件 | 过 | 39 颗全部放上，没有引脚不在网格上 |
| 4 | 连线 | 过 | 202 只脚：179 段引出线、23 只标了不接 |
| 5 | 电气规则检查 ERC | 过，0 条 | |
| 6 | 关卡一：逐脚对账 | 过 | 202 只脚差异 0；39 颗料的立创编号全部对上；`evidence/gate1-whole-board.txt` |
| 7 | 板级检查（原理图阶段） | 过，6 项 | 四道关卡二（模组、排线座、两颗稳压芯片）+ 排线座逐脚核对 + 摄像头接法检查 |
| 8 | 原理图导入 PCB | 过 | 39 颗、50 个网络 |
| 9 | PCB 布局和板框 | 过 | 第 2 版布局，41.15 × 72.39 mm，4 块禁止区域（沿用第 2 级） |
| 10 | 自动布线（先跳过 GND） | 过 | 极速引擎，第 1 次就 0 根没连上，3 秒，646 段线、66 个过孔 |
| 11 | 电源线加粗 | 过 | 3V3、VBUS 加到 20 mil，31 小段退回 10 mil，2 段引擎故意走细的线没动，剩下的间距错误 0 |
| 12 | 铺铜 | 过 | 两面铺地；铺完还有 9 处接地没连上 |
| 13 | 补布地线 | 过 | 补布后 0 处（845 段线、84 个过孔） |
| 14 | 设计规则检查 DRC | 过，0 条 | 规则集 JLCPCB Capability(Two Layers Board)；对着重新打开的磁盘工程跑的 |
| 15 | 板级检查（PCB 阶段） | 过，2 项 | 天线区里的铜 0 处；摄像头摆放 0 个问题；`evidence/check-camera-layout.json` |
| 16 | 导出生产文件 | 过 | Gerber 包 15 个文件（3 个钻孔文件），板框 41.148 × 72.390 mm；BOM 23 行 39 颗；坐标文件 39 行；STEP 23.3 MB |
| 17 | 截图 | 过 | `outputs/schematic.png` `outputs/pcb-2d.png` `outputs/pcb-3d.png` |

## 2. 每一步做了什么

命令都在仓库根目录下运行。

### 2.1 开工：读手册、自测、探测

```bash
python3 tools/selftest.py                 # 01–04 全过
bash <官方 Skill 目录>/scripts/detect-easyeda-cli.sh --text   # lceda-pro 4.1.123，在 PATH 上
lceda-pro mode query                      # HALF_OFFLINE
lceda-pro session list                    # 空
```

客户端开工时是停着的，第一条要开编辑器的命令（`olb.py search`）会自己把它启动起来。

### 2.2 选型

先定模组和引脚，再定排线座和电源（上一级的提醒第 1 条）。

```bash
python3 tools/olb.py search "AFC01-S24FCA-00" "FH12-24S-0.5SH(55)" "503480-2400" "52559-2452" "FPC-05F-24PH20" "AFC07-S24ECA-00" --limit 8
python3 tools/olb.py search "ME6211C28M5G-N" "ME6211C15M5G-N" "ME6211C12M5G-N" "RT9013-28GB" ...
python3 tools/olb.py search "ME6211C13M5G-N" "XC6206P132MR" "SGM2036-1.3YN5G/TR" "TLV70013DDCR" ...   # 找 1.3 V
python3 tools/olb.py search "TLV75801PDBVR" "SGM2019-ADJYN5G/TR" "TPS73101DBVR" ...                 # 找可调的
python3 tools/olb.py libpins C202112 C262669 C262643 C2856805 C122434 C127348     # 排线座的库符号
python3 tools/olb.py libpins C53099 C2877852                                     # 稳压芯片的库符号
python3 tools/olb.py libfp C262669 C53099 C2856805                               # 封装
```

库存是立创商城海外站公开接口查的（`https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=<立创编号>`，请求里只有料号），2026-12-04 的数字：

| 料 | 立创编号 | 库存 | 1 片价（美元） | 备注 |
|---|---|---|---|---|
| 钜硕 AFC01-S24FCA-00 排线座 | C262669 | 52130 | 0.12 | **选了**。翻盖、下接、高 2.0 mm |
| 钜硕 AFC07-S24ECA-00 排线座 | C262643 | 42430 | 0.13 | 上接，做替代料比对的例子（第 6 节） |
| 讯普 FPC-05F-24PH20 | C2856805 | 65310 | 0.11 | 商城挂的手册 PDF 是坏的，打不开 |
| 广濑 FH12-24S-0.5SH(55) | C202112 | 859 | 0.73 | 广濑官网 403 |
| Molex 503480-2400 | C122434 | 0 | | 双面触点（立创商城转存的 Molex 图纸注 9：「THIS PRODUCT IS DUAL-CONTACT (TOP- AND BOTTOM-CONTACTS) TYPE CONNECTOR」），排线正反都插得进去，更容易插反；Molex 官网连不上，这份图纸没存摘录 |
| Molex 52559-2452 | C127348 | 106 | 1.86 | |
| 南京微盟 ME6211C28M5G-N（2.8 V） | C53099 | 16210 | 0.07 | **选了**，和乐鑫 S3-EYE 同一颗 |
| TI TLV75801PDBVR（可调） | C2877852 | 39685 | 0.12 | **选了**，设到 1.3 V |
| ME6211C15M5G-N（1.5 V） | C53100 | 18670 | | 乐鑫 S3-EYE 用的 DVDD 那颗，没选（见 4.3） |
| XC6206P132MR / SGM2036-1.3 / TLV70013（1.3 V 固定） | C424700 / C700363 / C2868517 | 都是 0 | | 库里有、商城没货 |
| ESP32-S3-WROOM-1-N8R2 模组 | C2913204 | 2432 | 4.72 | 沿用第 2 级 |

阻容都是厚声 0805 电阻、三星 0805 电容，库存都在 4 万以上。**沿用第 2 级的 C5（1 µF，C28323）这天库存是 0**，这次没换，写进了没核实。

### 2.3 核官方资料

取资料的经过照实记：

- OmniVision 官网上 OV2640 的产品页是 404，没找到官网下载入口。OV2640 数据手册用的是**乐鑫服务器上挂的 OmniVision 原件**（`dl.espressif.com/dl/schematics/Camera_OV2640.pdf`，PDF 标题 OV2640_DS (2.2).fm）。
- OmniVision 的「OV2640 Camera Module Hardware Application Notes」是**模组厂 Arducam 的服务器上**公开挂着的。这份原件每页印着 Company Confidential，摘录里只抄了核这块板必需的几句和一张脚定义图，别的没引。
- 乐鑫的原理图、芯片手册、示例代码都是从乐鑫官网和乐鑫的 GitHub 直接取的。原理图的文字层排得很散，转成文字后位置全乱，**是转成图看着抄的**。
- 钜硕的承认书、南京微盟的手册是**立创商城给这颗料挂的厂家原件**（`item.szlcsc.com` 对命令行返回 405，改用商城海外站接口里给的 `pdfUrl` 取到）。南京微盟官网的产品页列了 ME6211，页面上没有下载链接。
- TI 的手册从 ti.com 直接下载。Molex、广濑官网从这台机器连不上或 403，没有绕。
- 每份资料的地址、版本、SHA-256 写在 `evidence/official/` 各摘录的文件头里；PDF 原件和转出的全文在本机的 `_raw/official/`，没有放进仓库。

### 2.4 改三张表、写检查

把第 2 级的四个文件复制过来改。改了哪些地方单列在第 7 节。六项新的板级检查（四道关卡二、排线座逐脚核对、摄像头接法、摄像头摆放）是在第一次开客户端跑之前写好、提交了的（提交 `c2c6cad`）。

写完先不开客户端试了一遍：拿连接表模拟一份网表，排线座核对和接法检查都是 0 个问题；再故意改坏四处（排线座第 10、11 脚对调、PCLK 挪到启动脚 IO0、分压电阻 11 kΩ 换成 10 kΩ、拿掉一颗 SCCB 上拉），四处都报了出来：

```
问题：第 10 脚：官方 DVDD（DVDD），应接 CAM_DVDD，板上接的是 CAM_DOVDD
问题：第 11 脚：官方 DOVDD（DOVDD），应接 CAM_DOVDD，板上接的是 CAM_DVDD
问题：CAM_PCLK 接到了模组的 IO0，它是启动脚，不能用
问题：DVDD 最坏 1.345～1.406 V，超出 1.24～1.36 V
问题：CAM_SIOD 应该正好一颗 2.2～10 kΩ 上拉到 3V3，实际 []
```

### 2.5 原理图、ERC、两道关卡

```bash
python3 tools/olb.py run boards/05-esp32s3-camera --fresh --to checks-sch
```

**第一次跑就全过了。** 只挪了一次符号位置：排线座的符号压在了 Type-C 座下面，1.3 V 稳压芯片和两颗分压电阻压在模组的符号上。挪到图纸上的空地后从放器件重跑，仍然全过。

有 23 只脚是故意不接的，图上打了叉：第 2 级原有的 7 只；左排针上 12 只现在归摄像头用的脚（见 4.4）；排线座第 1、23、24 脚（两份官方资料里是闪光灯控制脚和 10 位数据的最低两位，乐鑫板子上也是不接）；ME6211 的 NC 脚。

**她该看哪里**：`outputs/schematic.png`。左边中间那个细长的方块是排线座 J2，24 只脚从上往下一字排开，每只脚上写着 CAM_ 开头的网络名；中间大方块是模组，左边一列的 CAM_SIOD、CAM_VSYNC…… 和排线座上的名字一一对应，同名就是连在一起的。最下面一排是 2.8 V 稳压芯片 U3 和它的电容、AVDD 的滤波电阻 R9 和电容 C10；右边中间是 1.3 V 稳压芯片 U4，它右上角两颗竖着的电阻 R10、R11 决定输出多少伏，右下三颗电容是它的。

### 2.6 PCB：布局、布线，改了一轮

**第 1 版布局**：放上去读回排线座的外形范围，前沿伸出了左边板边 70 mil。原因是我按图纸外壳深 5.35 mm 估的，读回来封装的外形还要多出一截。整个往右挪 65 mil，走廊里的电容跟着挪（这一版没有布线就改了）。

**第 2 版布局**：布线 3 秒布通，加粗、铺铜、补布地线、DRC 全过，板级检查全过。之后又从建工程整块重跑了两遍，结果一模一样（646 段线、66 个过孔，补布后 845 段、84 个过孔，DRC 0）。

**板子长什么样**：41.15 × 72.39 mm，比第 2 级（33.5 × 52.1 mm）宽 7.6 mm、长 20.3 mm。

- 为什么要放大：排线座要贴着板边、开口朝外，可第 2 级的左右两条边被两排排针占满了、上边是天线、下边是 Type-C。我把板子往上加高 800 mil（20.3 mm），把模组整个往上挪，天线仍然伸出板子上边；在左排针的上端之上空出一段左边板边给排线座；再往左加宽 300 mil（7.6 mm），给排线座和模组之间留一条走廊、给两颗稳压芯片留一条地方。
- 原有器件的坐标一个都没改（除了模组和它旁边那颗电容整体上移），所以板框的左边界是负数（-300 mil），这是故意的。
- 排线座 J2 横着靠在左边板边的上半段，24 只脚竖着排，**第 1 脚在上**。这样排线座的脚的顺序和模组左边那一列脚的顺序基本一样，线能横着直接拉过去。
- 三路电的去耦电容（C9、C10、C12）和 AVDD 的滤波电阻 R9 放在排线座和模组之间的走廊里，离排线座的焊盘留出约 90 mil，给出线和过孔。
- 两颗稳压芯片和它们的电容、分压电阻排在左排针的左边那一条里。SCCB 的两颗上拉放在排线座上面，RESET、PWDN 的上下拉放在左排针上端和模组左下角之间。
- 器件位置是我定的（`pcb-layout.json`），线是软件自动布的。

**她该看哪里**：`outputs/pcb-2d.png`。红色是顶层的铜，蓝色是底层的铜，黄色是印在板上的白字和零件外框。左上角那个竖着的长条黄框就是排线座 J2，它左边的长边贴着板边，那一边就是插排线的口；它右边那一排密密的小焊盘就是 24 只脚，往右连到模组左边那一列焊盘。`outputs/pcb-3d.png` 里左上角那个灰白色的长条就是排线座，靠板边那一侧深色的是翻盖。

### 2.7 设计规则检查（DRC）

```
[14/17] drc  设计规则检查 DRC …
      过  {"rule": "JLCPCB Capability(Two Layers Board)", "passed": true, "state": "passed", "total": 0, "ratlines": 0, "groupsWithErrors": {}, "onReopenedProject": true}
```

规则集是新建工程自带的「嘉立创双层板工艺能力」，没有改过任何规则。布线引擎的间距照第 4 级对齐了 DRC 的两项（`board.json` 的 `routing.engineConfig.rules`）。

### 2.8 导出生产文件

| 文件 | 是什么 | 给谁用 |
|---|---|---|
| `outputs/manufacturing/gerber.zip` | 制版文件：15 个文件，其中 3 个钻孔文件；板框 41.148 × 72.390 mm | 做板子的工厂 |
| `outputs/manufacturing/bom.xlsx` / `bom.csv` | 物料清单：23 行、39 颗 | 买料、贴片 |
| `outputs/manufacturing/pick-and-place.xlsx` / `.csv` | 坐标文件：39 行 | 贴片机 |
| `outputs/manufacturing/board-3d.step` | 3D 模型（23 MB） | 设计外壳 |
| `outputs/manufacturing/pcb-netlist.enet` | PCB 一侧的网表 | 核对用 |

**没有调用任何下单接口。**

### 2.9 3D

`outputs/pcb-3d.png`。视角调不了（同前几级）。

## 3. 对着官方资料核过的参数

下面每一条都是这次**实际打开**的资料里抄出来的原文。模组、3.3 V 稳压芯片、USB、启动脚这些没变的部分沿用第 2 级已核的结论，这次没有重核。

| 编号 | 资料 | 地址 | 版本 | 摘录 |
|---|---|---|---|---|
| M | OmniVision OV2640 数据手册 | https://dl.espressif.com/dl/schematics/Camera_OV2640.pdf | Version 2.2, 2007-02-23 | `evidence/official/omnivision-ov2640-datasheet-v2.2-excerpts.txt` |
| N | OmniVision OV2640 Camera Module Hardware Application Notes | https://cdn.shopify.com/s/files/1/0803/9211/files/OV2640-Hardware-Application-Notes.pdf | Rev 1.04, 2007-12-12 | `evidence/official/omnivision-ov2640-module-hw-appnote-r1.04-excerpts.txt`（第 5 页的图看图抄录） |
| P | 乐鑫 ESP32-S3-EYE 主板原理图、esp-who `who_camera.h`、esp32-camera README、S3-EYE 入门指南 | https://dl.espressif.com/dl/schematics/SCH_ESP32-S3-EYE-MB_20211201_V2.2.pdf 等，见摘录文件头 | 原理图 v2.2 | `evidence/official/espressif-esp32-s3-eye-camera-excerpts.txt`（原理图部分看图抄录） |
| Q | 乐鑫 ESP32-S3 芯片手册 | https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf | v2.2 | `evidence/official/espressif-esp32-s3-datasheet-v2.2-excerpts.txt` |
| R | 钜硕 AFC01-S24FCA-00 承认书 | https://datasheet.lcsc.com/datasheet/pdf/97e3ba016a78286ffa6cfbc591e2beb6.pdf?productCode=C262669 | 图纸 Rev A 2024-05-18 | `evidence/official/jushuo-afc01-s24fca-excerpts.txt`（图纸看图抄录） |
| R' | 钜硕 AFC07-S24ECA-00 图纸 | https://atta.szlcsc.com/upload/public/pdf/source/20190726/C11082_A2E7B12387019CE4314BB5199EE0FDF4.pdf | Rev A 2011-09-16 | `evidence/official/jushuo-afc07-s24eca-excerpts.txt`（替代料比对用） |
| S | 南京微盟 ME6211 系列手册 | https://datasheet.lcsc.com/datasheet/pdf/9d2921049f60470683cf40648b87ef79.pdf?productCode=C53099 | Ver07 | `evidence/official/microne-me6211-ver07-excerpts.txt` |
| T | TI TLV758P 手册 | https://www.ti.com/lit/ds/symlink/tlv758p.pdf | SBVS351D（2023-10） | `evidence/official/ti-tlv758p-sbvs351d-excerpts.txt` |
| A | 乐鑫模组手册（第 2 级已核） | 见第 2 级 | v1.8 | 第 2 级存下的摘录（Table 3-1 脚注 b：Octal PSRAM 的型号 IO35～IO37 被占） |

### 3.1 摄像头要几路电、各多少伏（资料 M、N）

- 手册 Table 6：「VDD-A Supply voltage 2.5 / 2.8 / 3.0 V」「VDD-D Supply voltage 1.24 / 1.3 / 1.36 V」「VDD-IO Supply voltage 1.71 / 2.8 / 3.3 V」。
- 应用笔记第 3 页：「AVDD is 2.8V sensor analog power.」「DVDD is 1.3V sensor digital power.」「DOVDD is 1.8V to 3.0V sensor digital IO power.」
- 电流（手册 Table 6 最大值）：AVDD 40 mA，DVDD 40 mA（YUV）/ 60 mA（压缩），DOVDD 15 mA。
- 应用笔记 2.2：「If DOVDD uses the same voltage as AVDD, then only 2 regulators are required. R/C filter is used to separate AVDD from DOVDD.」第 5 页的图（看图抄录）：2.8 V 稳压出 DOVDD，经 R1 = 5 Ω 到 AVDD；DOVDD、AVDD、DVDD 上各一颗 4.7 µF。
- **落到板上**：U3（ME6211C28）出 2.8 V 给 DOVDD；R9 = 4.7 Ω + C10 = 4.7 µF 滤出 AVDD；U4（TLV75801P）出 1.3 V 给 DVDD。DOVDD 上 C8 4.7 µF + C9 100 nF，DVDD 上 C11 4.7 µF + C12 100 nF（100 nF 是照乐鑫板子加的）。接法检查按元件容差算出的最坏范围：DOVDD 2.744～2.856 V，AVDD 2.547～2.856 V，DVDD 1.272～1.328 V，都在手册范围里。

### 3.2 上电先后（资料 N；资料 M 里没有）

- 手册 v2.2 里我没找到上电顺序的要求，只有「Settling time for hardware reset < 1 ms」。
- 应用笔记 3.2.1：「DOVDD, DVDD and AVDD powers are applied. The 3 powers could be applied simultaneously. If applied separately, the power on sequence should be DOVDD first, DVDD second and AVDD last.」「after 3ms of last power applied, pull high Reset.」「After 3ms, initialize OV2640 by SCCB initialization.」
- **落到板上**：两颗稳压芯片都从 VBUS 取电、使能脚接输入，插上 USB 就一起起来，算「同时上电」。AVDD 经 4.7 Ω、4.7 µF 的滤波，比 DOVDD 晚一点点（这一点对应「AVDD last」）。DOVDD 和 DVDD 谁先谁后，两颗芯片的启动快慢不一样，**没测**。RESET 接了 IO21：程序可以在上电后先拉低、等 3 ms 以上再拉高、再等 3 ms 去配置摄像头，这就是应用笔记那个顺序。

### 3.3 排线的脚定义（资料 N、P）

两份官方资料，都是看图抄录的（摘录里逐脚列着）：

| 脚 | OmniVision「OV2640 FLEX 24」 | 乐鑫 S3-EYE J4 | 这块板接 |
|---|---|---|---|
| 1 | STRB | NC1 | 不接 |
| 2 | AGND | AGND | GND |
| 3 | SIO_D | SDA | CAM_SIOD → IO4 |
| 4 | AVDD | AVDD | CAM_AVDD |
| 5 | SIO_C | SCL | CAM_SIOC → IO5 |
| 6 | RESETB | RESET | CAM_RESET → IO21 |
| 7 | VSYNC | VSYNC | CAM_VSYNC → IO6 |
| 8 | PWDN | PWDN | CAM_PWDN → IO14 |
| 9 | HREF | HREF | CAM_HREF → IO7 |
| 10 | DVDD | DVDD | CAM_DVDD（1.3 V） |
| 11 | DOVDD | DOVDD | CAM_DOVDD（2.8 V） |
| 12 | Y9 | Y9 | CAM_Y9 → IO16 |
| 13 | XCLK | XCLK | CAM_XCLK → IO15 |
| 14 | Y8 | Y8 | CAM_Y8 → IO17 |
| 15 | DGND | DGND | GND |
| 16 | Y7 | Y7 | CAM_Y7 → IO18 |
| 17 | PCLK | PCLK | CAM_PCLK → IO13 |
| 18 | Y6 | Y6 | CAM_Y6 → IO12 |
| 19 | Y2 | Y2 | CAM_Y2 → IO11 |
| 20 | Y5 | Y5 | CAM_Y5 → IO10 |
| 21 | Y3 | Y3 | CAM_Y3 → IO9 |
| 22 | Y4 | Y4 | CAM_Y4 → IO8 |
| 23 | Y1 | NC2 | 不接 |
| 24 | Y0 | NC3 | 不接 |

- 应用笔记 2.1：「For 8-bit YCbCr, 8-bit RGB raw or 8-bit RGB 565 output, only D[9:2] are used.」所以 Y1、Y0 不接。
- 「Y2～Y9」就是 esp32-camera 配置里的 `pin_d0`～`pin_d7`（乐鑫 `who_camera.h` 里 `CAMERA_PIN_D0 11` 对应原理图上 IO11 → DVP_Y2）。
- 应用笔记第 5 页图下注：「The AGND and DGND should be separate inside module and connected together on phone PCB very close to camera module connector.」**落到板上**：第 2、15 脚都接 GND，在排线座上就汇到同一片地。

### 3.4 信号线的电平、上下拉（资料 M、N、P、Q）

- 手册 Table 3：PWDN「Power-down mode enable, active high … If this pin is not used, connect to DGND using an external pull-down resistor.」RESETB「Reset mode, active low … connect to DOVDD using an external pull-up resistor.」
- 应用笔记 2.1：「The SIO_C and SIO_D bus should have external pull up resistors, the typical value of the pull up resistors is about 4.7K.」
- 乐鑫 S3-EYE：RESET 经 10K 上拉到 DOVDD_2V8，PWDN 经 10K 下拉；SCCB 两根经 2.2K 上拉到 3.3 V（和板上的六轴传感器共用）。
- 手册 Table 5：「All Input/Output Voltages … -0.3V to VDD-IO+1V」；ESP32-S3 手册 Table 5-4：「VIH 0.75 × VDD」。
- **落到板上**：R14 10 kΩ 把 RESET 拉到 DOVDD，R15 10 kΩ 把 PWDN 拉到地，R12、R13 4.7 kΩ 把 SCCB 拉到 3V3。没上电、程序还没管这两只脚时，摄像头是「不复位、正常工作」。ESP32 送给摄像头的 3.3 V 低于 DOVDD + 1 V = 3.74 V；摄像头送回来的高电平按 DOVDD 2.744 V 算，比 ESP32 的 VIH 2.475 V 高 0.27 V（手册只给了 1.8 V IO 时的输出高电平，2.8 V 时按「接近 DOVDD」假设，写进了没核实）。
- 手册 Table 8：「Frequency (XVCLK) 6 / 24 MHz」。esp32-camera 默认 XCLK 是 20 MHz，在范围里（这是程序的设置）。

### 3.5 GPIO 和 PSRAM（资料 Q、A、P）

- ESP32-S3 手册 Table 2-14：GPIO26～GPIO32 接芯片里的闪存和 PSRAM；Octal 模式时 GPIO33～GPIO37 也被占。手册原话：「Notice: Do not use the pins connected to in-package flash/PSRAM for any other purposes.」模组手册脚注 b：Octal PSRAM 的模组，IO35、IO36、IO37 不能用。
- 手册 4.2.1.4：「The camera module is designed to receive parallel video data signals, and its bus supports an 8-bit ~ 16-bit DVP image sensor, with clock frequency of up to 40 MHz.」手册 2.3.5：摄像头接口没有固定脚，经 GPIO 交换矩阵接到任意 GPIO；Priority 2 的脚「can be freely used without restrictions」，启动脚、USB、JTAG、串口 0 是 Priority 3「should be used with caution」。
- esp32-camera README：「Except when using CIF or lower resolution with JPEG, the driver requires PSRAM to be installed and activated.」
- **落到板上**：模组 N8R2 带 2 MB Quad PSRAM。摄像头 16 只脚用的是 IO4～IO18、IO8～IO14、IO21，全是 Priority 2，没碰启动脚、USB、JTAG、串口、IO26～IO37，也没碰第 2 级的用户灯 IO48。

### 3.6 排线座（资料 R、R'）

- 品名「FPC连接器 0.5mm间距翻盖下接H2.0」；图纸「CONTACTS TYPE F:Lower」。
- 顶视图：端子在后、翻盖锁扣在前；「Circuit 1」在左端；24 路的外壳长 DIM C = 16.40 mm、深 5.35 mm。
- 推荐焊盘图：焊盘 0.30 × 1.30 mm、间距 0.50 mm；两只固定脚焊盘 2.00 × 1.60 mm 在前面两侧；第 1 路中心到固定脚焊盘外侧 2.70 mm；信号焊盘外端到固定脚焊盘外端 4.13 mm。
- **元件库的封装对上了**（这是第 4 级吃过亏的地方，这次先核了）：信号焊盘 0.300 × 1.300 mm、间距 0.500 mm，固定脚 1.60 × 2.00 mm，第 1 脚在左，2.70 mm 一致，4.10 对 4.13 mm（差 0.03）。见 5.2。
- **没核到的**：排线这一侧。钜硕上接型号 AFC07 的图纸上那张「推荐排线尺寸」和下接 AFC01 的一模一样，看不出排线的导体在哪一面。第一次我从这张图推了「导体朝下插、第 1 路正好对上」，看到 AFC07 后发现这个推法站不住，已订正（摘录文件末尾写了订正经过）。

### 3.7 两颗稳压芯片（资料 S、T）

- ME6211（资料 S）：引脚分配 ME6211CXX、SOT-23-5「1 VIN、2 VSS、3 CE、4 NC、5 VOUT」；典型电路 CE 接 VIN、CIN、CL 各 1 µF；ME6211C28 一表：输出电压 X0.98～X1.02，最大输出电流 450 mA，压差 110 mV（100 mA 时）；CE 高电平 ≥ 1.0 V；输入电压绝对最大 6.5 V；SOT-23 允许最大功率 250 mW。
- TLV758P（资料 T）：DBV 封装「1 IN、2 GND、3 EN、4 FB、5 OUT」（这只取自 Figure 4-2 的图，Table 4-1 的号码是另一种封装的）；VFB = 0.55 V；「VOUT = VFB × (1 + R1 / R2)」；「R1 + R2 ≤ VOUT / (IFB × 100)」，IFB = 10 nA；输出精度 ±1%（–40～85 °C）；输入 1.5～6.0 V；CIN ≥ 1 µF；COUT 1～220 µF；DBV 的 RθJA 176.9 °C/W。
- **落到板上**：U3 输入接 VBUS、CE 接 VBUS，输入 C6 4.7 µF、输出 C8 4.7 µF。U4 输入接 VBUS、EN 接 VBUS，R10 = 15 kΩ、R11 = 11 kΩ，VOUT = 0.55 × (1 + 15/11) = 1.300 V，按 VFB ±1%、电阻 ±1% 的最坏情况 1.272～1.328 V；R10 + R11 = 26 kΩ，远小于上限 1.3 MΩ；输入 C7 4.7 µF、输出 C11 4.7 µF。
- 发热（VBUS 按 USB 2.0 上限 5.25 V 算）：U3 约 138 mW（上限 250 mW）；U4 约 239 mW，环境 50 °C 时结温约 92 °C（上限 125 °C）。

### 3.8 没核到的

- 任何一家 OV2640 24 脚模组的机械图：排线第 1 脚在哪一侧、金手指在哪一面、插好后镜头朝上还是朝下。**这是这块板最大的没核实**，见第 10 节的桌面测法。
- 乐鑫 S3-EYE 用的排线座是哪个料号、上接还是下接（原理图上没写）。
- 模组排线第 10 脚 DVDD 是直接接传感器，还是先进模组上的稳压（传感器有一组「Power for internal regulator」的 EVDD 脚），各家不一样。
- 乐鑫给 DVDD 1.5 V 的原因。
- OV2640 在 DOVDD 2.8 V 时的输出高电平。
- 两颗稳压芯片实际谁先起来。
- 立锜 RT9013 的手册（richtek.com 上的地址 404），所以 U3 的替代料比对只停在「名字不同」。
- 沿自第 2 级仍然没核到的：Type-C 座、轻触按键的厂家图纸，LED 的压降。

## 4. 这块板的电路为什么这样设计

先说清楚：**电路是我做的选择。** 关键参数对过官方资料（第 3 节），连接关系逐脚读回对过（第 5 节）。没有仿真，没有实物，没有懂摄像头电路的人看过。

### 4.1 新加的部分是怎么接的

```
VBUS（USB 5 V）─┬─ U3 ME6211C28（常开）── CAM_DOVDD 2.8 V ─┬─ C8 4.7µF、C9 100nF ─ 排线第 11 脚 DOVDD
                │                                          ├─ R9 4.7Ω ── CAM_AVDD ─┬─ C10 4.7µF ─ 排线第 4 脚 AVDD
                │                                          └─ R14 10k ── CAM_RESET（上拉）
                └─ U4 TLV75801P（常开）── CAM_DVDD 1.3 V ──┬─ C11 4.7µF、C12 100nF ─ 排线第 10 脚 DVDD
                        FB ←── R10 15k / R11 11k 分压 ──────┘

模组 IO4  ── CAM_SIOD ──┬─ 排线第 3 脚（SCCB 数据）     R12 4.7k 上拉到 3V3；也引到左排针第 3 脚
模组 IO5  ── CAM_SIOC ──┴─ 排线第 5 脚（SCCB 时钟）     R13 4.7k 上拉到 3V3；也引到左排针第 4 脚
模组 IO15 ── CAM_XCLK ──── 排线第 13 脚（ESP32 给摄像头的主时钟）
模组 IO13 ── CAM_PCLK ──── 排线第 17 脚（摄像头给 ESP32 的像素时钟）
模组 IO6 / IO7 ─────────── 排线第 7 / 9 脚（VSYNC 帧同步 / HREF 行同步）
模组 IO11 IO9 IO8 IO10 IO12 IO18 IO17 IO16 ── 排线 Y2～Y9（8 根数据）
模组 IO14 ── CAM_PWDN ──── 排线第 8 脚，R15 10k 下拉；也引到左排针第 19 脚
模组 IO21 ── CAM_RESET ─── 排线第 6 脚，R14 10k 上拉到 DOVDD；也引到右排针第 18 脚
排线第 2、15 脚和两只固定脚 ── GND
```

### 4.2 新加的每个器件是干什么的

| 位号 | 料（立创编号） | 干什么 |
|---|---|---|
| J2 | 钜硕 AFC01-S24FCA-00（C262669） | 24 脚、0.5 mm 间距的排线座，翻盖、下接。摄像头的软排线插在这里 |
| U3 | 南京微盟 ME6211C28M5G-N（C53099） | 把 5 V 降成 2.8 V，给摄像头的 IO（DOVDD），再滤一下给模拟部分（AVDD） |
| C6、C8 | 4.7 µF（C1779） | U3 的输入、输出电容 |
| C9 | 100 nF（C1711） | DOVDD 上的小电容，靠着排线座第 11 脚 |
| R9、C10 | 4.7 Ω（C25316）、4.7 µF | AVDD 的 R/C 滤波：把数字部分的噪声挡在模拟电源外面 |
| U4 | TI TLV75801PDBVR（C2877852） | 可调稳压芯片，设到 1.3 V 给摄像头的数字核心（DVDD） |
| R10、R11 | 15 kΩ（C17475）、11 kΩ（C17429） | 决定 U4 输出多少伏的分压电阻 |
| C7、C11 | 4.7 µF | U4 的输入、输出电容 |
| C12 | 100 nF | DVDD 上的小电容，靠着排线座第 10 脚 |
| R12、R13 | 4.7 kΩ（C17673） | SCCB 两根线的上拉 |
| R14 | 10 kΩ（C17414） | RESET 上拉：程序不管它时摄像头不复位 |
| R15 | 10 kΩ | PWDN 下拉：程序不管它时摄像头正常工作 |

加上第 2 级原有的 22 颗，一共 39 颗、23 种料。

### 4.3 我做的几个选择和理由

1. **模组不换。** N8R2 有 2 MB PSRAM，满足 esp32-camera「CIF 以上要 PSRAM」；它是 Quad PSRAM，不占 IO35～IO37；料号、封装、关卡二都是第 2 级核过的。代价：2 MB 对高分辨率 RGB、多帧缓冲、跑人脸识别可能不够。乐鑫 S3-EYE 用的是 8 MB Octal 的模组；我选的引脚一只都不在 IO26～IO37 里，以后要换 N8R8 直接换，排线座和引脚表不用动（接法检查会替你核）。
2. **GPIO 照抄乐鑫 S3-EYE。** 乐鑫自己卖的板子、自己的示例代码都是这张表，打样回来可以直接用 esp-who 里 ESP_S3_EYE 那份配置（只要补上 PWDN = 14、RESET = 21）。这张表的顺序和排线的顺序基本一致，PCB 上的线能横着直接拉过去，这也是 XCLK 能短到 15 mm 的原因。
3. **PWDN、RESET 各给了一只 GPIO，又各加了上下拉。** 乐鑫的板子只用上下拉、不接 GPIO（代码里是 -1）。我接 GPIO 是为了让程序能照 OmniVision 应用笔记的顺序「上电 → 3 ms → 放开复位 → 3 ms → 配置」做一次硬件复位；留着上下拉是为了程序不管这两只脚时，摄像头也处在「正常工作」。
4. **DVDD 用 1.3 V，不照乐鑫的 1.5 V。** 两边都是官方资料，说法不一样：OmniVision 的手册写 1.24～1.36 V、应用笔记写 1.3 V；乐鑫的板子给 1.5 V，原因我没查到（推断是为了也能插 OV3660、OV5640 这类 DVDD 要 1.5 V 的模组）。这块板题目说的是 OV2640，我按做芯片的那一家的数。代价：库里 1.3 V 的固定输出稳压芯片商城都没货，只好用一颗可调的加两颗电阻，多了两颗料。**这一条要她拍板**（第 10 节）。
5. **AVDD 加了 R/C 滤波。** 这是 OmniVision 应用笔记的做法（5 Ω + 4.7 µF）；乐鑫板子上那个位置是 0 Ω，等于没滤。库里有货、最接近 5 Ω 的是 4.7 Ω。代价：40 mA 时电阻上掉 0.19 V，AVDD 最坏 2.55 V，离手册下限 2.5 V 只差 0.05 V。
6. **两颗摄像头稳压芯片从 VBUS（5 V）取电，不从 3V3 取。** 3V3 那颗 AP2112 最多 600 mA，模组手册要求给模组的电源不小于 500 mA，摄像头最坏再加约 115 mA 就超了；OmniVision 的参考图也是从总电源（VBAT）取电。代价：从 5 V 降到 1.3 V，稳压芯片更热（第 3.7 节算了，还在范围里）；只从排针的 3V3 脚供电、不插 USB 时，摄像头没电。
7. **排线座选钜硕 AFC01（翻盖、下接）。** 库存多、便宜、厂家图纸能取到、元件库封装和图纸对得上。没选 Molex 503480：它上下都有触点，排线翻个面也插得进去，更容易插反。
8. **左排针上 12 只脚断开。** 并口的 12 根线（8 根数据、两个同步、两个时钟）现在归摄像头用，如果还引到排针，每根线上就多一段三四厘米长的支线，二三十兆的时钟会在上面来回反射。SCCB 两根、PWDN、RESET 还引在排针上（慢信号，方便接逻辑分析仪或在同一条总线上再挂别的器件）。代价：排针上能用的脚少了 12 只。
9. **板子放大了。** 理由见 2.6。代价：板子从 33.5 × 52.1 mm 变成 41.1 × 72.4 mm，左排针不在板边了（插面包板仍然可以，两排针的间距没变）。

### 4.4 两排排针的排列（和第 2 级相比）

从天线那一头往 USB 那一头数（1 → 20）。**加粗**的是这一级变了的。

| 脚 | 左排 H1 | 右排 H2 |
|---|---|---|
| 1 | 3V3 | GND |
| 2 | EN | IO1 |
| 3 | **IO4 = CAM_SIOD（SCCB 数据）** | IO2 |
| 4 | **IO5 = CAM_SIOC（SCCB 时钟）** | TXD0 |
| 5 | **不接（IO6 归摄像头 VSYNC）** | RXD0 |
| 6 | **不接（IO7 → HREF）** | IO42 |
| 7 | **不接（IO15 → XCLK）** | IO41 |
| 8 | **不接（IO16 → Y9）** | IO40 |
| 9 | **不接（IO17 → Y8）** | IO39 |
| 10 | **不接（IO18 → Y7）** | IO38 |
| 11 | **不接（IO8 → Y4）** | IO37 |
| 12 | IO3 ⚠ | IO36 |
| 13 | IO46 ⚠ | IO35 |
| 14 | **不接（IO9 → Y3）** | IO0 ⚠（下载键） |
| 15 | **不接（IO10 → Y5）** | IO45 ⚠ |
| 16 | **不接（IO11 → Y2）** | IO48（用户灯） |
| 17 | **不接（IO12 → Y6）** | IO47 |
| 18 | **不接（IO13 → PCLK）** | **IO21 = CAM_RESET** |
| 19 | **IO14 = CAM_PWDN** | GND |
| 20 | 5V（USB 直通） | GND |

⚠ = 启动相关的脚，见第 2 级 README 3.3。**不要从排针往 CAM_SIOD、CAM_SIOC、CAM_PWDN、CAM_RESET 上接别的输出。**

## 5. 两道关卡、排线座逐脚核对和这块板特有的检查

### 5.1 关卡一：整板每只脚接到的网络，和设计意图逐脚对账

**结果：202 只脚，一致 202，不一致 0。** 放上去的 39 颗料的立创编号也和器件表逐颗对上了。

```
对账引脚数: 202 | 设计意图表: 202 | 网表读回: 202 | 差异数: 0
```

### 5.2 关卡二：新器件的库符号（和封装）对官方资料

| 器件 | 官方表 | 脚数 | 一致 | 不一致 | 逐脚结果 |
|---|---|---|---|---|---|
| J2 排线座 AFC01 | 钜硕图纸：回路 1～24 + 两只固定脚 | 26 | 26 | 0 | `evidence/gate2-j2-symbol-vs-official.txt` |
| J2 的封装 | 钜硕推荐焊盘图 | 7 项尺寸和方向 | 7 | 0 | 同上（「封装：」开头的几行） |
| U3 ME6211C28 | 南京微盟手册 ME6211CXX SOT-23-5 | 5 | 5 | 0 | `evidence/gate2-u3-symbol-vs-official.txt` |
| U4 TLV75801P | TI 手册 Figure 4-2（DBV） | 5 | 5 | 0 | `evidence/gate2-u4-symbol-vs-official.txt` |
| U2 模组（沿用第 2 级） | 乐鑫手册 Table 3-1 | 41 | 40 | 1 | `evidence/gate2-u2-symbol-vs-official.txt`（第 41 脚 EPAD / GND，第 2 级已登记） |

照实说两处「约定」：排线座的两只固定脚在图纸上没有编号，脚本把它们记作第 25、26 脚（和元件库一致），并把这句话打印出来；排线座的「脚名」就是数字，名字比对对它意义不大，这一项真正核的是封装（焊盘大小、间距、第 1 脚在哪一端、开口在哪一侧，容差 0.10 mm 是我定的）。三颗都是程序从摘录里解析的，不是人抄的——但排线座图纸本身是我看图抄进摘录的。

### 5.3 排线座逐脚核对（这块板最要紧的一项）

`checks/camera-connector-check.py`：排线座 J2 每一脚读回接的网络，对 OmniVision「OV2640 FLEX 24」和乐鑫 S3-EYE J4 两份官方脚定义。

**结果：24 只脚，一致 24，不一致 0；两份官方脚定义彼此一致 24/24。** 全表见 3.3 和 `evidence/check-camera-connector.txt`。

两份资料叫法不一样的地方（SIO_D / SDA、SIO_C / SCL、RESETB / RESET、STRB / NC1、Y1 / NC2、Y0 / NC3）是按一张归一表对上的，这张表是我定的，脚本把它打印出来了。

这道检查还算了「排线翻面插（第 k 脚碰到第 25-k 脚）会怎样」：

```
板上第  4 脚 CAM_AVDD  → 碰到模组第 21 脚 Y3
板上第 10 脚 CAM_DVDD  → 碰到模组第 15 脚 DGND
板上第 11 脚 CAM_DOVDD → 碰到模组第 14 脚 Y8
板上第 15 脚 GND       → 碰到模组第 10 脚 DVDD
插反时会把电源直接碰到模组的地。插好排线、先不通电，用万用表电阻档量：CAM_DVDD（板上第 10 脚）对 GND。接近 0 Ω 就是插反了，别通电
```

### 5.4 摄像头接法检查（原理图阶段）

`checks/camera-wiring-check.py`，14 条判据和出处写在脚本开头。结果：问题 0 个。读回的事实（`evidence/check-camera-wiring.txt`）：

```
用到的 GPIO：SIOD=IO4，SIOC=IO5，VSYNC=IO6，HREF=IO7，XCLK=IO15，PCLK=IO13，Y2=IO11，Y3=IO9，Y4=IO8，Y5=IO10，Y6=IO12，Y7=IO18，Y8=IO17，Y9=IO16，PWDN=IO14，RESET=IO21
和乐鑫 ESP32-S3-EYE（who_camera.h）比：14 根里一样 14 根
并口 12 根网络都只接模组和排线座两只脚（没有去排针的支线）
DOVDD = 2.8 V ±2% → 2.744～2.856 V；AVDD 最坏 2.547～2.856 V；DVDD 1.300 V，最坏 1.272～1.328 V
U3 功耗 138 mW（≤ 250 mW）；U4 功耗 239 mW，50 °C 环境下结温约 92 °C（≤ 125 °C）
给 esp32-camera 的引脚配置：{"pin_pwdn": 14, "pin_reset": 21, "pin_xclk": 15, "pin_sccb_sda": 4, "pin_sccb_scl": 5, "pin_vsync": 6,
  "pin_href": 7, "pin_pclk": 13, "pin_d0": 11, "pin_d1": 9, "pin_d2": 8, "pin_d3": 10, "pin_d4": 12, "pin_d5": 18, "pin_d6": 17, "pin_d7": 16}
```

### 5.5 摄像头摆放检查（PCB 阶段）

`checks/camera-layout-check.js`，判据在第一次跑之前写进 `board.json`，没有改过。

| 查什么 | 判据（出处） | 读回 | 过没过 |
|---|---|---|---|
| 开口朝哪 | 和最近的板边法线夹角 ≤ 10°（我定的） | 朝左边板边，0° | 过 |
| 前沿离板边 | 往里 ≤ 20 mil、往外最多伸出 40 mil（我定的） | -0.02 mil（和板框线的外沿齐平；板框线宽 10 mil，所以比板框线中心伸出约 5 mil） | 过 |
| 开口前面有没有别的器件 | 0 颗 | 0 颗 | 过 |
| AVDD / DVDD / DOVDD 脚到最近的电容 | ≤ 5 mm（我定的；官方只说 close） | C10 4.15、C12 4.16、C9 4.42 mm | 过 |
| XCLK、PCLK 走线总长 | ≤ 25 mm（我定的） | 14.66、24.37 mm | 过（PCLK 余量只有 0.6 mm） |
| XCLK、PCLK 有没有支线 | 每根只有两只焊盘 | 都是模组一只、排线座一只；各 2 个过孔 | 过 |

这个检查自己读得对不对（第 3 级学到的：「数出来小才算过」的检查，要在应该大的地方也量一下）：

- 同一个量长度的函数，量 USB_DP 是 22.85 mm、CAM_SIOD 是 47.57 mm，不是 0。
- 把工程复制一份到临时目录（不动板子目录里的工程），在副本里把排线座往里挪 65 mil 再跑：报「排线座前沿离 left 板边 64.98 mil，超过 20 mil（没靠边）」。
- 副本里把排线座转 180 度（开口朝里）再跑：报开口对着右边板边、隔着 1270 mil，开口前面有模组和 C4，两颗去耦电容离电源脚 7.35、10.94 mm，都不过。

### 5.6 天线禁布（沿用第 2 级的脚本）

天线区里的铜 0 处，天线在板框外面（起点比板框高 2.69 mil，和第 2 级一样是贴着板边）。

## 6. 替代料比对

```bash
python3 tools/olb.py compare boards/05-esp32s3-camera J2 --lcsc C262643 --expect same --save
python3 tools/olb.py compare boards/05-esp32s3-camera U3 --lcsc C2972227 --expect different --save
```

| 候选料 | 结论 | 不一致的脚，以及它在工程里接到哪 | 存下的结果 |
|---|---|---|---|
| 钜硕 AFC07-S24ECA-00（C262643），排线座 | 引脚排列相同 | 无；封装名不同 | `substitutes/J2-vs-C262643.md` |
| 立锜 RT9013-28GB（C2972227），2.8 V 稳压 | 引脚排列不同 | 第 2 脚 VSS 对 GND（接 GND）；第 3 脚 CE 对 EN（接 VBUS） | `substitutes/U3-vs-C2972227.md` |

怎么读这两个结果：

- **排线座那个是「名字全一样也不能换」的例子。** 同一家、同样 0.5 mm、24 路、高 2.0 mm，工具判「相同」。可它是**上接**（图纸 CONTACTS TYPE「E:Upper」），原料是下接。上接要排线导体面朝上插，同一根排线翻了个面，第 1 路就从左端到了右端，模组的第 1 脚落在座子的第 24 脚上——等于把摄像头的 24 只脚全部镜像，DVDD 碰地。工具只比引脚号和名字，不比触点在上面还是下面，这要看图纸。
- 稳压芯片那个，两只不同的脚看上去只是叫法不同（地、使能），但只比名字的规则分不出来；立锜的手册这次没取到（官网地址 404），所以没法替你说能换。
- 两个案例登记在 `substitutes/cases.json`，`python3 tools/selftest.py` 会不开客户端重算一遍。

## 7. 在已有板子上改版，改了哪些地方

起点是第 2 级的四个文件。没有动第 2、3、4 级的目录。

| 文件 | 没动的 | 改了的 | 加了的 |
|---|---|---|---|
| `parts.json` | 原有 22 颗：位号、料、图纸坐标全部相同 | 无 | 17 颗：排线座 J2、两颗稳压芯片 U3、U4 和它们的 8 颗电容、AVDD 滤波电阻 R9、分压电阻 R10、R11、上下拉 R12～R15 |
| `nets.json` | 原有 138 只脚里的 106 只 | 32 只：模组 16 只 GPIO 换成 CAM_ 开头的网络名；排针上 12 只改成不接、4 只（H1.3、H1.4、H1.19、H2.18）换成 CAM_ 网络名 | 新器件的 64 只脚；一行指向 `board.json` 的 `unverified` |
| `pcb-layout.json` | 原有 22 颗里 20 颗的位置 | 模组 U2 和电容 C4 上移 800 mil | 17 颗新器件 |
| `board.json` | 接地靠铺铜、电源线加粗 20 mil、最多试 3 次、极速引擎、Type-C 定位孔的 4 块禁止区域、模组的两项检查（指向第 2 级的脚本） | 一句话、工程名；板框 [0, 0, 1320, 2050] 改成 [-300, 0, 1320, 2850] | 引擎间距对齐 DRC（照第 4 级）；6 项新的板级检查；「没核实」清单 22 条 |

原理图这一半，改版很顺：第一次就过了 ERC 和全部关卡，只挪了一次符号位置。PCB 改了一轮（排线座伸出板边），布线第一次就通。

## 8. 踩到的坑

1. **两份官方资料对同一件事说法不一样。** DVDD：乐鑫板子 1.5 V，OmniVision 手册 1.24～1.36 V。这种时候两边都抄下来、写明我按哪一边、为什么，交给人拍板。
2. **我从一张图纸推出了一个结论，后来发现推不出来。** 钜硕下接座子的图纸上有一张「推荐排线尺寸」，我据此推了「排线导体朝下插、第 1 路正好对上」，写进了摘录。后来看到同一家上接座子的图纸，那张排线图一模一样——上下两种用同一张图，说明这张图根本看不出导体在哪一面。已订正，订正经过留在摘录里。
3. **元件库里的 1.3 V 稳压芯片，商城全没货。** 三颗固定 1.3 V 的料库存都是 0，换成可调的。
4. **一颗稳压芯片供电，加了负载会超。** 3V3 那颗 AP2112 只有 600 mA，模组手册要 500 mA，摄像头最坏再加 115 mA。第 2 级没有这个问题，加东西时才冒出来。改成摄像头从 5 V 取电。
5. **排线座要靠板边，但板边全被占了。** 左右是排针、上面是天线、下面是 Type-C。只好放大板子。
6. **封装的外形比图纸上的外壳大。** 按外壳深 5.35 mm 摆，读回来前沿伸出板边 70 mil。先跑到布局这一步读回外形，再定位置。
7. **板框的外形范围含线宽。** 读回的板框是 [-305, -5, 1325, 2855]，比设定的 [-300, 0, 1320, 2850] 每边大 5 mil（板框线宽 10 mil 的一半）。「贴板边」的读数要知道是对着哪条线算的。
8. **官网取资料：** Molex 连不上、广濑 403、OmniVision 的产品页 404、立锜的手册地址 404、讯普的手册 PDF 是坏的、立创商城的 item.szlcsc.com 对命令行返回 405（商城海外站接口给的 pdfUrl 能取到）、南京微盟官网产品页没有下载链接。能直接下的只有乐鑫和 TI。
9. **OmniVision 的应用笔记印着 Company Confidential，却挂在模组厂的公开服务器上。** 只摘了最少的几句。
10. **原理图上新器件压住了老器件**，挪了一次。

## 9. 我对这块板打样后能工作的把握

### 9.1 大约四成（推断，不是测出来的）

比第 4 级的五成低。「能工作」指：能上电、能下载程序、程序里能从摄像头读到图像。

撑着它的东西：

- 排线座 24 只脚对两份官方脚定义逐脚一致；GPIO 和乐鑫自己卖的板子一模一样；三路电的电压按元件容差算的最坏值都在 OmniVision 手册范围里。
- 排线座的封装对上了厂家推荐焊盘图（第 4 级就是封装出的问题）。
- ERC、DRC 都是 0；布线第一次就通，同一份输入跑三遍结果相同。
- 模组、USB、3.3 V 稳压、按键和第 2 级相同。

拉低它的东西（按我担心的程度排）：

1. **排线插进去方向对不对，没核实。** 座子一侧核清楚了，模组一侧没有任何机械图。如果你买到的模组排线和这个座子对不上（第 1 脚落在第 24 脚上），板子要改（换上接的座子，或者改板）。好在这一条板子到手、通电之前就能用万用表查（第 10 节），不至于烧了才知道。
2. **DVDD 1.3 V 和乐鑫的 1.5 V 不一样。** 如果你的模组其实是按 1.5 V 设计的（比如排线上的 DVDD 先进了模组自己的稳压），1.3 V 可能偏低。改 R10、R11 就能改电压，不用改板，但要重新贴片。
3. **0.5 mm 间距的排线座只能贴片厂焊。** 手焊 24 只间距半毫米的脚，很难不连锡。
4. **PCLK 走线 24.37 mm，离我定的 25 mm 只差 0.6 mm。** 二十兆左右的时钟这个长度一般没事，但并口 12 根线没做等长、没人看过走线。
5. **AVDD 最坏 2.55 V，离下限只差 0.05 V**（4.7 Ω 滤波电阻上的压降）。
6. **2 MB PSRAM 跑高分辨率可能不够。**
7. **第 2 级带过来的风险一条没少**：Type-C 座没对过厂家图纸、按键内部连法没核实、没有防静电器件。

### 9.2 没做的

- 没有仿真，没有实物。
- 并口没做等长，PCLK、XCLK 只量了长度。
- 极速引擎多连的地线没有清理。
- 白字（丝印）压叠没有处理；排针旁边没有印引脚名（接线对着 4.4 的表）。
- 没查价格以外的采购信息；库存只查了 2.2 表里那几颗。

## 10. 需要她本人做的事

**只能本人做的**：登录嘉立创账号、下单、付款、决定要不要发布工程。这次全程没有登录，也没有生成任何订单。

**下单前需要她定的**：

1. **买哪一款摄像头模组，并核它的排线方向。** 我推荐先买一款 OV2640 的 24 脚模组（ESP32-CAM 一类常用的那种），拿到实物或卖家的图纸后核三件事：排线金手指在哪一面、第 1 脚在哪一侧、按「金手指朝下插进下接座子」时镜头朝哪边。核不了的话，还有一个桌面办法（板子做回来、通电之前）：
   - 先不插排线，用万用表电阻档量板上 C11 两端（CAM_DVDD 对 GND）：应该是二十几 kΩ（R10 + R11 = 26 kΩ 跨在这两点上；电容会让读数先小后大）。
   - 插好排线再量一次：**接近 0 Ω 就是插反了**（板上第 10 脚 DVDD 碰到了模组第 15 脚 DGND），别通电。
2. **DVDD 用 1.3 V（OmniVision 的数，现在的设计）还是 1.5 V（乐鑫板子的数）。** 我推荐 1.3 V：题目是 OV2640，做芯片的那一家写的是 1.3 V。如果你想同一块板也能插 OV3660、OV5640，或者你的模组卖家写了 1.5 V，就要改 R10、R11（值我没算没核）。
3. **板子从 33.5 × 52.1 mm 变成 41.1 × 72.4 mm**，认不认。
4. **第 2 级的 C5（1 µF，C28323）立创商城今天库存 0**，下单时要换一颗同规格有货的，或者等补货。

**请懂的人看的**：

1. 排线座周围的走线：走廊里三颗电容让不少线换到了底层，过孔有点密；PCLK 绕了一段。
2. AVDD 的 4.7 Ω 滤波电阻要不要换成磁珠，或者干脆按乐鑫的做法用 0 Ω。
3. 第 2 级 README 第 8 节的下单前清单仍然适用。

**板子回来以后**（建议，都是推断）：

- 先按第 2 级的办法确认能上电、能下载。
- 不插摄像头，量 DOVDD（C8）、AVDD（C10）、DVDD（C11）三处对地电压：约 2.8、2.8、1.3 V。
- 做完上面第 1 条的万用表检查再插摄像头。程序用 esp32-camera，引脚照 5.4 那一串配置；XCLK 先用 20 MHz、JPEG、小分辨率（比如 320 × 240）试，能出图再往上加。

## 11. 和前几级相比，这一级新学到的

1. **DVP 并口是什么。** 第 3 级的 I2C 是两根线一位一位地传，第 4 级的 I2S 是三根线一直不停地传声音。摄像头每秒要传几百万个像素，一根一根传太慢，DVP 就是「8 根数据线并排，一拍传一整个字节」。另外还有三根管节奏的线：PCLK 每跳一下，8 根线上就是一个新的字节；HREF 高的时候表示「这一行正在传」；VSYNC 跳一下表示「新的一帧开始了」。ESP32 跟着这三根线把数据收进内存。配置摄像头（分辨率、格式、亮度）走另外两根线 SCCB，它和 I2C 几乎一样。
2. **为什么摄像头要好几路电。** 摄像头芯片里其实是三种东西：感光的那一片和放大、转换电路（模拟部分，怕噪声，要 2.8 V，AVDD）；处理图像、压缩的数字电路（要省电、跑得快，用很低的 1.3 V，DVDD）；和外面说话的那些脚（要和对面的芯片电平合得上，DOVDD，这块板用 2.8 V）。三种电路要的电压不一样、怕的东西也不一样，所以分开供。模拟那一路还要从数字那一路「滤」出来，免得数字电路开关的毛刺混进图像里，变成画面上的噪点。
3. **PSRAM 是干什么的。** ESP32-S3 芯片里自带的内存只有几百 KB，一张 640 × 480 的彩色图就要 600 KB，放不下。PSRAM 是封装在模组里的一块额外内存（这块板 2 MB），专门用来放图像这种大块数据。它要占芯片的几只脚来传数据：Quad（4 线）的占的是模组没引出来的脚；Octal（8 线）的更快、容量更大，但要多占 IO35～IO37 三只脚。所以选摄像头引脚之前要先看模组是哪一种。
4. **排线座上接、下接，为什么会让引脚顺序反过来。** 摄像头的软排线只有一面露着金属（金手指）。下接的座子触点在下面，排线要金手指朝下插；上接的座子触点在上面，要金手指朝上插。同一根排线，从「朝下」翻成「朝上」，就像把一张写着 1～24 的纸条翻个面：原来左边是 1，翻过来左边变成了 24。座子上的 1 号脚位置不变，碰到的却是排线的 24 号。所以座子换了上下接，或者排线的第 1 脚定义和你想的不一样，24 根线就全部左右颠倒了。这块板如果插反，1.3 V 会直接碰到摄像头的地。
5. **XCLK 是谁给谁的时钟。** 摄像头自己没有「心跳」，要外面给它一个时钟才能干活，这就是 XCLK：**ESP32 给摄像头**，这块板是 20 MHz 左右（OV2640 要 6～24 MHz）。摄像头拿到这个心跳以后，再按自己的节奏吐像素，同时送回一根 PCLK：**摄像头给 ESP32**，告诉它「每一拍数据什么时候是好的」。所以 XCLK 和 PCLK 方向相反，都是这块板上最快的两根线，所以要短、不要分叉。
6. **两份官方资料可能不一致。** 芯片厂和开发板厂说的不一样时，不是挑一个听着顺的，而是两边都抄下来，写清楚按谁、为什么。
7. **加东西前先算电源够不够。** 原来那颗 3.3 V 稳压芯片在第 2 级够用，加了摄像头就可能不够。每加一样东西，都把它最大要多少电流加进去算一遍。
8. **「引脚名全一样」不等于「能换」。** 排线座的替代料比对就是例子（第 6 节）。

## 12. 工具和 SKILL.md 这次改了什么

**工具（`tools/`）：这次没有改。** 这一级用到的都是现成的：`search`、`libpins`、`libfp`、`compare`、按表建禁止区域、板级检查接口（python 和 eda 两种）、`routing.engineConfig`。板框左边界是负数（为了不动原有器件的坐标），工具照常处理，导出的 Gerber 板框尺寸核对也过了。`python3 tools/selftest.py` 01～05 全过。

想过、没有做的：`libfp` 只报焊盘，不报封装的外形范围，所以「排线座前沿到焊盘有多远」要等布局读回来才知道（这次因此多改了一轮）。

**`SKILL.md`**（见提交记录）：选型时看排线座、接插件的触点在上面还是下面；两份官方资料矛盾时怎么记；固定电压的料没货时用可调的、按元件容差算最坏值；加负载先算电源余量；排线座这类器件靠板边时先跑到布局读回外形；板级检查的「反向验证」可以在临时目录的工程副本上做；坑清单加了这一级的。

## 13. 给下一级（舵机或电机驱动板）的提醒

1. **先算电流和发热，再选料、再画线。** 这一级一颗只要 115 mA 的摄像头就让原来的 3.3 V 稳压芯片不够用了。电机启动和堵转的电流是正常电流的好几倍：电机的电不要从 3V3、也不要从 USB 的 VBUS 取，单独一路电源进来；驱动芯片按手册的热阻和最坏电流算结温（像这一级 3.7 节那样把式子写进检查脚本）。大电流的线用 `routing.engineConfig.classes` 直接按粗线布，线宽按电流和铜厚定、写明出处；工具不会在散热焊盘里打过孔，要散热过孔的话要提前想办法。
2. **大电流的地和信号的地要分开想。** 电机回来的电流很大、跳得很快，不要让它从 ESP32 和传感器的地底下穿过去；续流、反电动势、电源上的大电容照驱动芯片手册的参考电路放，能写成网表检查的都写（像这一级的 `camera-wiring-check.py`）。接插件（电机线、电源线）同样先核正负、核第 1 脚、核上下接，插反的后果写进检查里。

## 14. 文件清单

| 路径 | 是什么 |
|---|---|
| `board.json` | 板级配置：一句话、工程名、板框、禁止区域、布线策略、8 项板级检查、没核实的地方 |
| `parts.json` `nets.json` `pcb-layout.json` | 三张表 |
| `checks/gate2-camera-parts.py` | 关卡二：排线座（含封装对图纸）、两颗稳压芯片的库符号对官方引脚表 |
| `checks/camera-connector-check.py` | 排线座逐脚核对：J2 每一脚对两份官方摄像头排线脚定义；插反会怎样 |
| `checks/camera-wiring-check.py` | 摄像头接法：GPIO、三路电、电容、上下拉、电平、电流和发热 |
| `checks/camera-layout-check.js` | PCB 阶段：排线座靠板边、开口朝外、去耦电容距离、PCLK/XCLK 长度和支线 |
| `substitutes/` | 排线座、2.8 V 稳压芯片各一个替代料比对案例 |
| `project/ESP32-S3摄像头板.eprj3` | 工程入口文件 |
| `outputs/schematic.png` `pcb-2d.png` `pcb-3d.png` | 原理图、PCB 走线图、3D 渲染图 |
| `outputs/manufacturing/` | 生产文件：`gerber.zip`、`bom.xlsx`、`bom.csv`、`pick-and-place.xlsx`、`pick-and-place.csv`、`board-3d.step`、`pcb-netlist.enet` |
| `outputs/netlist/` | 原理图网表 |
| `evidence/REPORT.md` `report.json` `steps.jsonl` `last-run.txt` | 通用入口自动生成的逐步结果 |
| `evidence/gate1-whole-board.txt` `gate2-*.txt` `check-camera-*.txt` `check-*.json` | 两道关卡和板级检查的结果 |
| `evidence/libfp-J2-C262669.json` | 排线座封装的焊盘表（`olb.py libfp C262669 --json` 存下的），关卡二核封装用 |
| `evidence/official/` | 八份官方资料的原文摘录 |

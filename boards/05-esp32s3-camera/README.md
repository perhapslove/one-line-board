---
author: Claude 子 agent（Claude Code 派出的子会话，无人值守运行；模型 claude-opus-5-5）
date: 2026-12-04
layer: AI 草稿·未过目
status: 进行中（骨架，边做边填）
client: 嘉立创EDA 专业版 4.1.123（大陆版，lceda-pro），半离线模式
skill: 本仓库 SKILL.md + 官方 easyeda-cli Skill
previous: 板子阶梯第 2 级 = ../02-esp32s3-minimal/README.md（本文写「第 2 级」指的就是它）；第 4 级 = ../04-esp32s3-audio/README.md
---

# 板子阶梯第 5 级：ESP32-S3 + 24 脚排线座接 DVP 并口摄像头

题目（一句话）：

> 在第 2 级那块 ESP32-S3 最小系统板的基础上，加一个摄像头接口：24 脚排线座，接常见的 DVP 并口摄像头（例如 OV2640 一类），板上给摄像头供好它要的几路电。

## 0. 一句话结论

（做完再写）

## 1. 进度表

（做完再写）

## 2. 每一步做了什么

### 2.1 开工：读手册、自测、探测

```bash
python3 tools/selftest.py                 # 01–04 全过
bash <官方 Skill 目录>/scripts/detect-easyeda-cli.sh --text
lceda-pro mode query                      # HALF_OFFLINE
lceda-pro session list                    # 空，没有别人开的会话
```

### 2.2 选型

（进行中，先记下已定的）

- 模组：不换，仍是 ESP32-S3-WROOM-1-N8R2（带 2 MB Quad PSRAM）。
- 排线座：钜硕 AFC01-S24FCA-00（C262669，0.5 mm 间距 24 脚，翻盖、下接，高 2.0 mm）。
- 2.8 V 稳压：南京微盟 ME6211C28M5G-N（C53099），和乐鑫 ESP32-S3-EYE 用的同一颗。
- 1.3 V 稳压：TI TLV75801PDBVR（C2877852，可调输出，两颗电阻设到 1.3 V）。库里的 1.3 V 固定输出料（XC6206P132、SGM2036-1.3、TLV70013）商城库存都是 0。
- GPIO：照乐鑫 ESP32-S3-EYE 的分配（原理图和 esp-who 代码两处一致），另给 PWDN、RESET 各一只脚。

### 2.3 核官方资料

（进行中，先记下取到的）

- OmniVision OV2640 数据手册 v2.2（乐鑫服务器上的那份）、OmniVision「OV2640 Camera Module Hardware Application Notes」Rev 1.04（模组厂 Arducam 的服务器上公开挂着，文件自己标了 Company Confidential，只摘最少的几句）。
- 乐鑫 ESP32-S3-EYE 主板原理图 v2.2、esp-who 的 `who_camera.h`、esp32-camera 的 README、ESP32-S3 芯片手册 v2.2。
- 钜硕 AFC01 承认书（立创商城转存）、南京微盟 ME6211 手册 Ver07（立创商城转存，官网产品页没有下载链接）、TI TLV758P 手册 Rev D（ti.com 直接下载）。
- 没取到：Molex、Hirose 官网（连不上或 403）；任何一家 OV2640 24 脚模组的机械图（排线金手指在哪一面、第 1 脚在哪一侧）。

## 3. 对着官方资料核过的参数

## 4. 这块板的电路为什么这样设计

## 5. 两道检查关卡、排线座逐脚核对和这块板特有的检查

## 6. 替代料比对

## 7. 在已有板子上改版，改了哪些地方

## 8. 踩到的坑

## 9. 我对这块板打样后能工作的把握

## 10. 需要她本人做的事

## 11. 和前几级相比，这一级新学到的

## 12. 工具和 SKILL.md 这次改了什么

## 13. 给下一级（舵机或电机驱动板）的提醒

## 14. 文件清单

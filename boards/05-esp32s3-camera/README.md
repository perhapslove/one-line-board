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

（进行中）

### 2.3 核官方资料

（进行中）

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

---
name: douyin-ops-cycle
description: 抖音专业运营 Cycle（douyin-ops-cycle）。触发：抖音运营、抖音短视频、竖屏视频、完播率、3 秒钩子、抖音选题、抖音封面、创作者服务中心、DOU+、抖音数据复盘、AI 内容标识、抖音合规。输出：L0–L7 分层知识 + 十一阶段单条视频闭环。
metadata:
  author: xiaoqi427
status: draft
layer: "01-value-loops"
---

<!-- @author: xiaoqi427 -->

# 抖音专业运营 Cycle（douyin-ops-cycle）

面向抖音竖屏短视频的运营系统：一条视频 = 一个可追踪工作项。从账号定位、爆款扫描、选题、脚本、包装、制作、验片、合规、发布授权到复盘，默认走完十一阶段。Owner 只出现在两处：**发布授权（必须）** 与 **投流/超预算确认（必须）**。

## 定位

- 内环（单条视频）：`positioning → trend-scan → topic → script → packaging → produce → qa → compliance → publish-gate → publish → retro`。
- 与 B站模块的差异：横屏变竖屏；深度论证变 3 秒钩子 + 单点打透；主指标从「三连」变「3 秒完播 + 完播率 + 平均播放占比 + 互动」；投放（DOU+）单独设门。
- 与小红书模块的差异：小红书重收藏与搜索，抖音重推荐流与即时完播。

## 架构分层（L0–L7）

| 层 | 文件 | 解决什么问题 | 主要阶段 |
|---|---|---|---|
| L0 平台认知 | `references/00-platform.md` | 推荐池、完播与互动权重、账号/内容标签、平台文化、规格 | 全程，尤其 trend-scan |
| L1 账号战略 | `references/01-account.md` | 定位三问、赛道、人设、账号装修、冷启动、更新频率 | positioning |
| L2 选题内容 | `references/02-content.md` | 3 秒钩子、脚本结构、选题来源、完播设计、互动设计 | trend-scan、topic、script |
| L3 包装发布 | `references/03-packaging.md` | 竖版封面、标题、话题、描述、合集、定时发布 | packaging |
| L4 制作剪辑 | `references/04-production.md` | 拍摄、收音、灯光、提词、剪辑节奏、字幕、导出规格 | produce、qa |
| L5 发布运营 | `references/05-publish.md` | 发布流程、字段、AI 声明、审核申诉、置顶评论、合集 | publish-gate、publish |
| L6 数据复盘 | `references/06-data.md` | 作品数据、账号数据、流量分析、漏斗诊断 | retro |
| L7 合规商业化 | `references/07-compliance.md` | AI 标识、广告与星图、搬运、敏感类目、私域引流、DOU+ | compliance、publish-gate |

爆款拆解、成功逻辑模型组合与画题调用共享模块 `../../core/viral-lab/SKILL.md`：本地短视频或 Owner 导出的作品用 `scripts/teardown.py --batch <目录>` 批量拆并抽关键帧（前 3 秒密抽 + 场景切换点），再用 `viral_lab.py forge` 画题、`library add` 入题材库；trend-scan 的样本拆解可直接沿用。

## 发布前硬门槛（P0，2026-12-17 起）

1. **单点**：一条只讲透一个具体问题/一个结果；不做「大全/总纲/全行业盘点」。
2. **前 3 秒**：第 0 帧直接给最终结果/最强对比/账单/录屏/冲突；第一句 3 秒内说完结果或冲突，砍掉 logo 片头、寒暄、栏目介绍和抽象铺垫。
3. **前 15 秒**：10–15 秒内出现第一个具体结果、工具或步骤；否则重写开头。
4. **原生竖屏**：成片必须 1080×1920 原生竖屏构图（人物、画面、字幕按竖屏设计）；拒绝 16:9 小窗 + 黑边/模糊底/上下留白冒充竖屏。旧片横转竖只作留档/补发例外，不作为新片默认。
5. **封面与标题**：3:4 封面 1080×1440，手机信息流小尺寸 1 秒可读；标题 ≤18 字，前 10 字=对象+结果；封面、首帧、第一句同一承诺；不用旧品牌名、栏目编号、极限词。
6. **一手证据**：至少一个真录屏/真账单/真报错/前后对比；没有实测不在标题/封面写「实测」；企业自报数字只作出处，不进标题/封面/口播。
7. **自审后再制作**：先出封面草图 + 前 3 秒逐字稿 + 前 15 秒时间线并自查，未过不扩写、不制作；不把审片推给 Owner。发布前逐项过 `templates/checklist.md` 的 P0 段。
8. **只发一次**：禁止同日 v1/v2/v3 删了重发（删稿会清零冷启动）；要改先复盘，留给下一条做单变量验证。
9. **发后 24h/72h**：回填封面点击率、3 秒完播率、平均播放占比/平均播放时长、完播率、评论/转发/收藏/关注，用 `../../core/viral-lab/scripts/diagnose.py` 看漏斗并写复盘卡。3 秒完播率低先修前 3 秒（钩子/首帧/封面一致），不要先砍时长；3 秒过线而完播低再看平均播放时长定位中段。

## 阶段产物

| 阶段 | 产物 | 门禁 |
|---|---|---|
| positioning | 定位卡、账号装修清单 | format |
| trend-scan | 爆款扫描卡（5–10 条样本 + 共性规律） | format |
| topic | 选题卡（钩子、证据、目标指标） | format |
| script | 逐字稿、分镜、3 秒钩子版本 | format |
| packaging | 封面、标题、话题、描述、合集 | format |
| produce | 成片、字幕、封面帧、导出文件 | format |
| qa | 验片报告（画面、音量、字幕、节奏、规格） | format |
| compliance | 合规检查单（含 AI 标识） | compliance |
| publish-gate | 待发布包 | publish（Owner） |
| publish | 发布回执、置顶评论 | publish（Owner） |
| retro | 数据卡、复盘卡、下一轮结论 | — |

## 工作区契约

每个工作项一个目录：`content-studio/douyin/<item>/`，至少包含 `item.json`、`script.md`、`checklist.md`、`publish.json`；有封面与成片时放 `assets/` 与 `export/`。字段见 `templates/content-item.json` 与 `references/content-studio-contract.md`。

## 横转竖与发布流水线

新片一律按原生竖屏 1080×1920 设计与制作。旧横屏成片需要复用为竖屏属例外，按 `references/08-vertical-publish.md` 执行（深色排版框 `sph-vertical.py --safe-margin 96 --text-max-width 840` → `douyin-vertical.py --bg bg.png --safe-margin 96`，正片 888×500 放 x=96/y=710，只作留档/补发，不作为新片默认）、3:4 与 4:3 双封面、官方话题芯片、「内容由AI生成」声明、发布回执。

- `tools/douyin-vertical.py`：横转竖（支持 `--bg` 深色排版底图替代模糊底）、抽封面帧、3:4 与 4:3 封面，只调用本机 ffmpeg。
- `tools/douyin-publish.mjs`：复用已登录 Chrome/CDP 填标题/简介/话题/封面；不含最终发布点击。

## 红线

- 发布必须 Owner 明确授权：publish 门固定 `manual` + `human:owner`。
- DOU+、星图、抽奖、商业合作属于额外花费或对外承诺：promotion 门 `manual` + `human:owner`，未经批准不投放。
- 不保存账号、口令、Cookie、Token；登录态由 Owner 维护。
- 数据只来自公开只读信息或 Owner 导出，不伪造完播、互动、涨粉与收益。
- AI 生成画面、配音、数字人必须按平台要求标识；不冒充真人实拍与真实经历。
- 不搬运、不去水印、不盗用他人素材；影视二创按平台规则。

## 自检

- `python3 scripts/selftest.py`：结构、frontmatter、阶段、角色、门禁、模板、禁用串。
- 统一入口自检：`python3 ../scripts/selftest.py`（从本模块目录运行时）。

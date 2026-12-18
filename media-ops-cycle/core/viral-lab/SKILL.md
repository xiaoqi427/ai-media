---
name: media-viral-lab
description: 爆款拆解与画题内核（media-viral-lab）：视频拆解（含成片手艺层）→ 成功逻辑 → 模型库 → 模型组合 → 画题组装 → 题材库。触发：拆解视频、拉片、爆款拆解、成功逻辑、模型组合、画题、选题组装、题材库、选题库、题材缺口、视频死板。
metadata:
  author: xiaoqi427
status: draft
layer: "01-value-loops"
---

<!-- @author: xiaoqi427 -->

# 爆款拆解与画题内核（media-viral-lab）

五平台共用的「拆解 → 成功逻辑 → 模型 → 组合 → 画题 → 发布后诊断 → 题材库」增长内核。平台模块（`platforms/*`）决定发什么、怎么包装与合规；本模块负责把「为什么这条能成」拆成可命名、可组合、可验证的零件，并把每次画过的题与发布后的数据失败教训沉淀成越来越厚的题材库。

## 六步闭环

| 步 | 动作 | 输入 | 产出 | 脚本 / 模板 |
|---|---|---|---|---|
| 1 拆解 | 对 1 条爆款做七层拆解（题材/钩子/结构/情绪/包装/互动/成片手艺 craft），写时间轴、爆点、可复用与风险；可批量拆一批短视频，每条样本都抽关键帧看图 | 公开视频、本地视频或短视频目录 | 拆解底稿 + 关键帧 + 拆解记录 JSON | `scripts/teardown.py`、`templates/teardown-card.md`、`templates/teardown-record.json` |
| 2 成功逻辑 | 汇总拆解命中的模型 id；同一模型在 ≥3 位不同创作者样本里重复出现才升为 validated | 拆解记录目录 | 模型库更新 + 学习报告 | `scripts/viral_lab.py learn --records <dir> --write`、`references/02-models.md` |
| 3 模型组合 | 按平台与约束，从 hook × structure × emotion × topic × package × interaction × craft 各取一个模型组成配方 | 模型库 | 组合配方卡 | `scripts/viral_lab.py combine`、`templates/combine-sheet.md` |
| 4 画题组装 | 约束（平台/支柱/观众/痛点/承诺/证据）× 配方 → 选题卡（标题方向、钩子句、结构骨架、证据清单、风险、去重）：必须填一句话承诺、前 3 秒逐字稿与首帧画面、前 15 秒证据、封面方案、竖屏原生化、发布前硬门槛自查与 24h/72h 指标 | 组合 + 题材库 | 选题卡 + brief JSON | `scripts/viral_lab.py forge`、`templates/topic-brief.md`、`templates/publish-gate.md` |
| 5 发布后诊断 | 回填自有视频的多平台真实数据 + 内容自检字段 → 五层漏斗（分发→点击→停留→互动→关注）定位漏点 → 映射 validated 模型出处方；支持 3 秒完播率与平均播放时长，拆每 100 次播放的 3 秒前/后流失与 3 秒后条件完播 | 平台后台数据（真实） | 复盘诊断报告 MD/JSON + 下一条单变量实验 | `scripts/diagnose.py`、`templates/postmortem.json`、`models/benchmarks.json`、`references/06-postmortem.md` |
| 6 入库复盘 | 选题入库；把诊断结论回填为 lessons / performance；看覆盖缺口决定下一轮画什么 | 选题卡 + 诊断报告 | 题材库更新 / 缺口报告 | `scripts/viral_lab.py library ...`、`references/04-library.md` |

## 先模仿好，再原创（硬规则）

- 画题/写稿前必须锁定至少 1 条同平台、同型的 validated 样本作为「模仿锚点」，在选题卡里逐项写清映射：前 3 秒钩子、结构骨架、证据形式、包装、互动；先 1:1 复刻骨架，再换成自己的题与实测。
- 只模仿结构与手法，不复制文案、镜头、画面、声音；样本里不可模仿的部分（大号信任、重资产、热点窗口）要明确写出。
- 只堆模型名不算学会：每个模型必须落到具体句式、时间点或素材动作。
- 样本证明时长不是问题：16:36、15:21、7:26、5:52 的大爆款都在，关键是前 3 秒与每段内容是否值得看完。

## 发布前硬门槛（P0）

完整生产前先过 `templates/publish-gate.md`；任何一项不过先在本地返工，不交 Owner 审片、不发布（五平台共用，平台模块可加严不可放宽）：

1. 单点选题：一条只讲一个对象 + 一个痛点 + 一个结果，不做「大全/总纲」。
2. 前 3 秒给结果/冲突/账单/录屏；前 15 秒有第一份证据，最迟 10–15 秒给第一个具体结果/步骤；无 logo 片头、寒暄、抽象铺垫。
3. 封面 3:4 原生、标题 ≤18 字、手机信息流 3 秒读完；封面、首帧、第一句话同一承诺；不用旧品牌名与栏目编号。
4. 竖屏原生 1080×1920，拒绝 16:9 小窗 + 上下留黑/模糊底。
5. 至少一份一手证据；无实测不写实测。
6. 选题卡必须填齐：一句话承诺、前 3 秒逐字稿与首帧画面、前 15 秒证据时间点、封面方案、竖屏原生化检查、发布前硬门槛自查、发布后 24h/72h 指标。
7. 发布只发一次：禁止同一天 v1/v2/v3 删改重发；发布后 24 小时内不因数据慢删稿重传。
8. 24h/72h 复盘：抖音/视频号拆 3 秒完播 → 完播两段漏斗；**3 秒完播低是钩子/首帧/封面一致问题，与总时长无关，先修开头不要先砍时长**；3 秒达标但整条完播低，再看平均播放时长定位中段。

## 目录

| 路径 | 内容 |
|---|---|
| `references/01-teardown.md` | 拆解方法论：七层框架、取数方式、证据规则、质量标准 |
| `references/05-craft.md` | 成片手艺层：选角一致、稳定字幕、情绪化配音、声音层次、镜头节奏、反应拍与成片自检清单 |
| `references/06-postmortem.md` | 发布后复盘诊断：输入 schema、五层漏斗、阈值与评分、包装自检、处方映射、首次实战结论 |
| `references/02-models.md` | 成功逻辑：模型维度、模型卡、验证门槛（seed → candidate → validated） |
| `references/03-topic-forge.md` | 画题：约束、组合规则、选题卡写法、去重、评分 |
| `references/04-library.md` | 题材库：schema、状态机、检索、复盘回灌、覆盖缺口 |
| `models/success-models.json` | 成功逻辑模型库（七个维度，唯一事实源） |
| `models/benchmarks.json` | 复盘诊断的经验阈值（内部起点，不是平台官方标准） |
| `library/topics.json` | 题材库（全部画过 / 在做 / 已发 / 退役的题目） |
| `templates/` | 拆解卡、记录 JSON、模型卡、组合配方卡、选题卡、库条目样例、复盘数据样例 |
| `scripts/teardown.py` | 拆解取数：B站公开只读元数据/标签/热评/字幕；本地视频 ffprobe + 场景切点 + 响度 + 关键帧抽帧；`--batch` 批量拆短视频并写索引 |
| `scripts/viral_lab.py` | 模型库、校验、学习、组合、画题、题材库的读写 CLI |
| `scripts/diagnose.py` | 自有视频复盘诊断：多平台真实数据 → 漏斗漏点 → validated 模型处方（MD/JSON）；支持 `three_sec_rate` / `avg_view_time_sec`，输出 3 秒两段漏斗 |
| `scripts/selftest.py` | 模块自检（离线，不联网） |

## 命令速查

```text
# 1) 拆解取数（三选一：B站公开数据 / 本地单条 / 批量短视频）
python3 scripts/teardown.py --bvid BVxxxxxxxxxx --out <ws>/teardown-draft.md --record <ws>/td-xxx.json
python3 scripts/teardown.py --file <本地视频> --platform douyin --frames-dir <ws>/frames/clip --out <ws>/teardown-draft.md --record <ws>/td-xxx.json
python3 scripts/teardown.py --batch <短视频目录> --platform douyin --out-dir <ws>/teardown-batch
# 关键帧：前 3 秒 0/0.5/1/2/3s 密抽 + 中段 25/50/75% + 场景切换点（--max-frames 默认 12）；批量默认抽帧并写 index.md

# 2) 校验拆解记录 → 学习模型（加 --write 才落盘）
python3 scripts/viral_lab.py validate <ws>/td-xxx.json
python3 scripts/viral_lab.py learn --records <ws>/teardowns --write --out <ws>/learn-report.md

# 3) 组合与画题
python3 scripts/viral_lab.py models --dimension hook
python3 scripts/viral_lab.py combine --platform bilibili --count 5 --rng-seed 7 --out <ws>/combine.md
python3 scripts/viral_lab.py forge --platform bilibili --seed-topic "..." --pillar "..." --audience "..." --pain "..." --promise "..." --evidence "实测录屏" --count 3 --out <ws>/brief.md --record <ws>/brief.json

# 4) 题材库
python3 scripts/viral_lab.py library add --from-brief <ws>/brief.json --pick 1 --title "最终标题"
python3 scripts/viral_lab.py library list --platform bilibili
python3 scripts/viral_lab.py library search --query "述职"
python3 scripts/viral_lab.py library update tp-20261214-002 --status published --views 1200 --lesson "…"
python3 scripts/viral_lab.py library stats
python3 scripts/viral_lab.py library gaps --platform bilibili

# 5) 成片手艺模型（去死板）
python3 scripts/viral_lab.py models --dimension craft

# 6) 发布后复盘诊断（先填真实数据模板，再跑诊断；缺数据的平台不写进 platforms）
python3 scripts/diagnose.py <ws>/review-xxx.json --out <ws>/postmortem.md
python3 scripts/diagnose.py <ws>/review-xxx.json --json --out <ws>/postmortem.json
```

## 与平台模块的对接

- **B站**（十一阶段 `trend-scan → topic`）：`hot_scan.py` + `templates/hot-scan.md` 选样本；每条样本的 90 秒拆解卡落成 `teardown-record.json`；`learn` 更新模型；`combine` / `forge` 产出候选选题卡，再进 `topic_score.py` 评分。
- **抖音 / 小红书 / 微信**：同一套内核；平台差异（3 秒钩子、封面比例、平台合规）以各平台模块的 `references/` 为准，模型库用 `--platform` 过滤。
- 平台模块的既有阶段、门禁与红线不因本模块改变；选题卡仍需过各平台合规与发布授权。

## 红线

- **只读取数**：`teardown.py` 只访问公开只读接口，不登录、不带 Cookie、不绕过鉴权、不抓取私有数据。
- **不编造样本**：拆解记录必须有真实来源；无法核验就标 missing，不把想象当爆款。
- **不信个例**：`seed` 只是经验假设、`candidate` 是待验证线索；只有 ≥3 位不同创作者样本命中的 `validated` 模型才可当主推依据。
- **只学逻辑，不搬内容**：拆解只抽象结构与手法，不复制逐字稿、镜头、原创观点或受版权保护的素材；第三方平台视频只做只读拆解，不下载切片、不复用画面或声音进成片。
- **craft 层不能省**：段子/短剧/吐槽/B-roll/口播必须填 `craft`（至少 1 个模型），成片前过 `references/05-craft.md` 的零闪烁/选角一致/声音层次/镜头节奏/版权自检，否则极易出现“内容对但片子死板”。
- **发布仍由 Owner 授权**：本模块只产出选题卡与数据，不触碰任何发布动作。
- 模型库与题材库是普通 JSON，不写账号、口令、Cookie、Token 或未公开数据。

---
name: media-ops-cycle
description: 全平台内容运营 Cycle（media-ops-cycle）。触发：B站运营、抖音运营、小红书运营、微信运营、快手运营、视频号、公众号、五平台合并运营、跨平台内容日历、选题、爆款拆解、拉片、成功逻辑模型、模型组合、画题、题材库、脚本、封面包装、发布前检查、发布授权、数据复盘、账号体检、平台路由。输出：共享运营内核（含 core/viral-lab 拆解画题引擎）+ platforms/bilibili、platforms/douyin、platforms/xiaohongshu、platforms/weixin、platforms/kuaishou 五个自包含平台模块。
metadata:
  author: xiaoqi427
status: draft
layer: "01-value-loops"
---

<!-- @author: xiaoqi427 -->

# 全平台内容运营 Cycle（media-ops-cycle，五平台）

一个 Owner、五个平台、一个入口。共享的运营内核负责工作项、交接、合规与跨平台复用；每个平台模块自包含自己的知识层、阶段、模板、门禁、脚本与自检，可以单独运行，也可以由本入口统一路由。

## 平台路由

| 平台 | 模块入口 | 内容形态 | 阶段 |
|---|---|---|---|
| B站 | `platforms/bilibili/SKILL.md` | 横屏知识型视频（16:9） | 十一阶段内环 + 账号增长外环 |
| 抖音 | `platforms/douyin/SKILL.md` | 竖屏短视频（9:16），可带图文 | 十一阶段 |
| 小红书 | `platforms/xiaohongshu/SKILL.md` | 图文笔记 / 视频笔记（3:4 为主） | 九阶段 |
| 微信 | `platforms/weixin/SKILL.md` | 视频号竖屏短视频 + 公众号图文 | 十一阶段（双线） |
| 快手 | `platforms/kuaishou/SKILL.md` | 竖屏短视频（9:16） | 十一阶段 |

微信的深度方法模块在 `platforms/weixin/references/method-deep/`（00-method-map … 09-cases，6 大主题）；平台规则、发布与合规仍走 `platforms/weixin`。

路由规则：

- Owner 点名平台 → 直接进对应模块，按该模块的 SKILL.md 执行。
- 只说「发内容」未点名 → 先读 `core/platform-matrix.md`，给出平台建议与理由，等 Owner 选定再进模块。
- 一条内容多平台分发 → 先在共享内核定「一个核心观点」，再分别进各模块做包装与合规；不把一个平台的标题、封面、标签原样搬到另一个平台。

## 共享内核

| 文件 | 解决什么问题 |
|---|---|
| `core/workflow.md` | 统一工作项、状态机、角色交接、阶段映射、Tags First |
| `core/compliance.md` | 五平台共性合规导读；详细规则库与自动检查见 `core/compliance/` |
| `core/platform-matrix.md` | 五平台规格、指标、发布与商业化对比，跨平台复用判断 |
| `core/viral-lab/SKILL.md` | 爆款拆解 → 成功逻辑模型 → 模型组合 → 画题 → 题材库的跨平台共享引擎 |
| `core/viral-lab/templates/publish-gate.md` | 发布前硬门槛（P0）自查清单：单点、前 3 秒、原生竖屏、封面标题、一手证据、只发一次、24h/72h 3 秒漏斗 |
| `../ai-director/SKILL.md` | AI 导演与成片自审：Owner 只做最终绿灯；动作喜剧导演、配音表演指导、自动审片评分卡与 3 轮返工闭环 |

### 合规模块（持续进化）

共享合规的专门模块在 `core/compliance/`：

- `rulebook.json`：唯一事实源，规则带 ID、级别（block/warn/manual）、平台、场景、正反例、依据与复核日
- `lint.py`：本地只读检查器，按平台与场景扫描内容、评论、主页文案；`--write-rules` 生成 `RULES.md`
- `UPDATE-PROTOCOL.md`：进化协议（触发信号、7 步改规则流程、事故后 24 小时补规则、每周复核）
- `CHANGELOG.md`：版本演化记录；`selftest.py`：规则库与检查器自检

发布前、评论前必须跑 `lint.py --platform <平台> --scope <content|comment|profile>`：命中 block 必须改写，manual 项逐条确认；合规结论写入工作项 `gates.compliance`（注明规则库版本）。平台模块原有 checklist 继续保留，与本模块冲突时按更严一侧处理。

## 发布前硬门槛（P0，2026-12-17 起）

以下 8 条是五平台通用的发布前硬门槛（来自 2026-12-17 抖音/视频号低表现复盘与 Owner 决策）。任何一条不过先在本地返工，不交 Owner 审片、不发布；逐条打勾用 `core/viral-lab/templates/publish-gate.md`，平台模块可加严不可放宽。

1. **单点选题**：一条只讲一个具体对象 + 一个痛点 + 一个结果；禁止「大全/总纲/全行业盘点」式综述，想讲三个拆成三条。
2. **前 3 秒给结果**：0–3 秒直接上最终结果、冲突、账单、录屏或前后对比；禁止 logo 片头、寒暄、栏目介绍、抽象铺垫；前 15 秒兑现承诺并出现第一份证据，最迟 10–15 秒给第一个具体结果/工具/步骤。
3. **封面与标题手机可读**：3:4 原生封面（1080×1440）+ 结果对比/大数字/真实截图，手机信息流尺寸 3 秒读完；标题 ≤18 字，前 10 字放对象 + 结果；旧品牌名、栏目编号一律不用，品牌只用当前品牌名；封面、首帧、第一句话是同一个承诺。
4. **竖屏原生**：抖音/视频号只用 1080×1920 原生竖屏；拒绝 16:9 小窗 + 上下留黑/模糊底的「伪竖屏」。横转竖只能作过渡，必须按平台深色排版框规则保证文字与画面手机可读。
5. **证据先行**：至少一份一手证据（录屏、账单、报错、前后对比或公开可核验来源）；没有实测不写「实测」；企业自报数字只作出处，不进标题/封面/口播。
6. **自审后再交 Owner**：完整生产前先出封面草图 + 前 3 秒钩子逐字稿 + 前 15 秒时间轴，自过本清单、平台 selftest 与合规 lint；未过硬门槛不许进完整生产，不把审片责任推给 Owner。
7. **发布只发一次**：同一天禁止 v1/v2/v3 反复删改重发——删除会清空冷启动，重发从 0 开始；发布前一次定稿，发布后 24 小时内不因数据慢而删稿重传。
8. **24h / 72h 漏斗复盘**：24h 看封面点击率、3 秒完播率、平均播放占比、完播率；72h 看评论、转发、收藏、涨粉。视频号必须拆两段漏斗：每 100 次播放的「3 秒前流失 / 3 秒后流失 / 看完」与「3 秒后条件完播 = 完播率 ÷ 3 秒完播率」。**3 秒完播率低是钩子/首帧/封面一致问题，与总时长无关，先修开头不要先砍时长**；3 秒达标但整条完播低，再看平均播放时长定位中段。阈值只作内部参考线与账号基线，不当平台官方标准。

### 爆款拆解与画题模块（viral-lab，持续进化）

跨平台的「拆视频 → 学逻辑 → 组合模型 → 画题 → 发布后诊断 → 入库」引擎在 `core/viral-lab/`：

- `SKILL.md`：六步闭环与命令速查；`references/01-teardown.md`–`06-postmortem.md`：拆解、模型、画题、题材库、手艺层与发布后诊断；`templates/`：拆解卡/记录、模型卡、组合单、画题包、题材条目、复盘数据。
- `scripts/teardown.py`：视频拆解采集器——B 站公开数据（`--bvid`）、本地单条（`--file`）、批量短视频（`--batch <目录>`）；本地视频用 ffmpeg 抽关键帧（前 3 秒密抽 + 中段 + 场景切换点），产出拆解草稿与记录骨架。
- `scripts/viral_lab.py`：`validate` 校验拆解记录 → `learn --records <目录> --write` 从多条样本学习成功逻辑（同一模型命中 ≥3 位不同创作者升 validated）→ `combine` 生成模型组合单 → `forge` 按约束画题 → `library` 管理题材库（list/search/add/update/stats/gaps）。
- `scripts/diagnose.py`：自有视频复盘诊断——输入 `viral-postmortem.v1`（多平台真实数据 + 内容自检字段）→ 五层漏斗（分发→点击→停留→互动→关注）找漏点、打分并映射 validated 模型出处方；支持 `three_sec_rate`（3 秒完播率）与 `avg_view_time_sec`（平均播放时长），拆出每 100 次播放的 3 秒前流失、3 秒后流失、看完与 3 秒后条件完播；3 秒低先出处方修开头，不先砍时长。阈值见 `models/benchmarks.json`（内部经验起点，可被账号基线覆盖），方法见 `references/06-postmortem.md`。
- `models/success-models.json`：七维成功逻辑模型（hook / structure / emotion / topic / package / interaction / craft）；`library/topics.json`：题材库单一事实源。
- 使用节奏：拆解先回填模型层与洞察 → `validate` → `learn --write` → `combine` / `forge` 画题 → 选题 `library add` 入库 → 发布后 `diagnose.py` 诊断并按处方回填 `library update` 的 performance/lessons；题材库越多，`gaps` 越准、画题与复盘越稳。
- 平台模块的 trend-scan / topic 阶段可直接调用本模块。红线：拆解只读公开数据或本地文件、不伪造样本；诊断只用真实后台数据、缺项写数据缺口；学逻辑不抄内容；发布仍走 Owner 人工确认。

### AI 导演与成片自审模块（ai-director，持续进化）

成片在交给 Owner 前统一先过 `../ai-director/`：

- `SKILL.md`：AI 导演角色（剧本医生/分镜表演导演/声音指导/审片 Critic）、决策权（AI 自己定创意与返工，Owner 只做最终绿灯与发布确认）、五步流程。
- `references/01-director-role.md`–`04-review-and-gates.md`：导演协议、动作喜剧设计（动作 > 台词 > 字幕；每 10–15 秒一个可见笑点；通用素材不演戏）、配音表演指导（AI 占位只做 animatic，终审 blocker）、自动审片门槛与返工。
- `scripts/director_review.py`：只读审片——时间轴字幕续显空档、`signalstats` 亮度跳变、beat 可执行动作、笑点密度/类型、反应拍、配音来源、选角一致；输出五维评分卡与 PASS / NEEDS_WORK（退出码 0/1）。
- `templates/director-plan.json`、`templates/review-scorecard.md`：导演计划与交 Owner 的评分卡。
- 规则：搞笑片/口播/B-roll 成片先跑 `director_review.py`，0 blocker 且分数过线才交 Owner；最多 3 轮自动返工；AI 配音不得称真人；发布仍由 Owner 明确确认。

### 进化留痕（evolution/）

每次进化的方案与执行日志统一落在 `../evolution/`（Owner 2026-12-15 要求落地，供后续查阅/复用）：

- `../evolution/README.md`：协议——什么算一次进化、命名 `EVO-YYYYMMDD-NN-<slug>`、开工前写方案、执行中追加日志、收尾补验证证据与状态。
- `../evolution/TEMPLATE.md`：可复制模板；`../evolution/LOG.md`：总索引（最新在上）；`../evolution/records/EVO-*.md`：每条进化一份记录。
- 适用于本技能及其平台模块、共享内核与内容工作区里沉淀的方法/工具/流程；合规规则细粒度变更仍记在 `core/compliance/CHANGELOG.md`，台账链接过去不重复抄。
- 硬规则：改动前先建记录写「元数据 + 方案」；执行日志只追加不删改；未验证不写完成；记录不得含密钥、Cookie、Token 或绝对用户路径；每次收尾更新 `LOG.md` 并跑 `../evolution/selftest.py`。
- Owner 反馈后的每次返工/修正都算一次成长：新建记录并链接原记录（如读音/对位/素材风险修订 → EVO-20261215-04），不能只在聊天里改完不记；细节写进记录，结论同步 bot 记忆。

## 全局红线（五平台一致）

- 发布动作必须 Owner 人工确认：每个平台的 publish 门固定 `manual` + `human:owner`。
- 不保存账号、口令、Cookie、Token；登录态由 Owner 自己维护。
- 数据只来自公开只读接口或 Owner 导出，不伪造播放、互动、收益数据。
- AI 生成或 AI 合成内容必须按平台要求声明；不冒充真人实拍、真实经历。
- 商业推广、投流（DOU+、薯条等）、抽奖、引流必须事前报 Owner；超出预算先停。
- 只操作 Owner 自己的账号；评论、私信、社群等对外动作先读后报，未经授权不发送。

## 工作方式

1. 建工作项：按 `core/workflow.md` 写标签与字段，一条内容一个工作项。
2. 进平台模块：按模块的阶段推进，阶段产物落到该模块约定的内容工作区。
3. 过门禁：format / compliance 自动；发布前逐条过 P0 硬门槛（`core/viral-lab/templates/publish-gate.md`）；publish 等 Owner；投流与超预算等 Owner。
4. 复盘：按模块的数据口径回填；用 `core/viral-lab/scripts/diagnose.py` 把自有视频的多平台真实数据跑成漏斗诊断与处方（视频号/抖音含 3 秒完播两段漏斗），结论写回工作项、题材库与记忆。

## 平台模块的独立性

- 每个平台模块都有自己的 `SKILL.md`、`config/`、`references/`、`templates/`、`scripts/`、`tools/`，内部相对链接保持原样。
- 五个平台各有顶层入口：`bili-ops-cycle`、`douyin-ops-cycle`、`xhs-ops-cycle`、`weixin-ops-cycle`、`kuaishou-ops-cycle`；B站/小红书为兼容跳转，抖音、微信与快手为活动入口，均指向本技能对应模块。
- 新增平台时复制一个平台模块的结构，不改共享内核的既有约定。

## 自检

- 统一自检：`python3 scripts/selftest.py`，会依次运行根结构、合规模块、viral-lab 拆解画题模块、ai-director 导演审片模块与五个平台模块的自检。
- AI 导演自检：`python3 ../ai-director/scripts/selftest.py`。
- 进化台账自检：`python3 ../evolution/selftest.py`（在 `media-ops-cycle/` 下运行），检查记录命名、必需段落、索引覆盖与绝对路径门禁。
- 中立性门禁：`python3 skills/_shared/gates/cycle-neutrality/check.py --root skills/01-value-loops/media/media-ops-cycle`。
- 技能文件不含网址与绝对路径；自检会扫描并拦截。

---
name: xhs-ops-cycle
description: 小红书图文运营 Cycle。触发：小红书运营、小红书笔记、图文笔记、xhs-ops-cycle、发布辅助、AI 生成声明、笔记选题、笔记复盘、账号定位、私域与变现。输出：定位、选题、生产、包装、合规、人工发布门、数据回收、复盘、迭代九阶段闭环；内置 L0–L7 分层运营知识层。
metadata:
  author: xiaoqi427
status: draft
layer: "01-value-loops"
---

<!-- @author: xiaoqi427 -->

# 小红书图文运营 Cycle（xhs-ops-cycle）

面向小红书图文笔记的内容运营流水线：把「一条内容」当作一个可追踪的工作项，从账号定位走到复盘迭代。所有内容产出停在 `ready-for-publish`，由 Owner 人工发布后回填发布回执与数据。可选发布辅助：Owner 在专用浏览器 profile 登录一次后，技能驱动浏览器完成上传、填表、话题与 AI 声明，默认停在发布按钮。

## 任务与记忆标签（Tags First）

- 建任务/开工前先在描述首行写标签：`tags: project=<项目>; type=内容创作; flow=xhs-ops-cycle; route=doc-only; env=none`。
- 路由与分派先命中标签（project/type/flow/route/env），再读正文；缺标签按本技能默认值补齐并回写任务卡。
- 检索历史先按 `#tag` 命中记忆，未命中再关键词/全文；写回记忆必须带标签，无标签不入库。
- 完整口径：`ai-spec/skills/_shared/tagging.md`。

## 定位

- 本技能是小红书图文内容运营的独立 cycle：`positioning → topic → draft → packaging → compliance → publish-gate → data → retro → iterate`。
- 上游可参考 `personal-content-growth` 的选题与平台适配方法（`position`、`topic-plan`、`references/compliance-and-approval.md`），但本技能流程独立，不写改上游任何文件。
- 本技能只产内容工件与流程记录，不做平台数据采集、不代登录、不自动互动；发布默认由 Owner 完成，可选发布辅助见下文。
- 爆款拆解、成功逻辑模型组合与画题调用共享模块 `../../core/viral-lab/SKILL.md`（teardown / learn / combine / forge + 题材库）；图文或视频笔记样本由 Owner 导出或截图后走同一套六层模型。

## 知识层（分层加载）

内置 L0–L7 运营知识层，覆盖「AI + 运营」双驱的定位、内容、流量、私域、变现与增长全流程，结合平台规则与本技能实战沉淀补全。不要求通读：按任务只加载需要的层。

| 层 | 文件 | 覆盖 | 何时加载 |
|---|---|---|---|
| L0 | [references/00-platform.md](references/00-platform.md) | 平台逻辑、用户心智、流量链路、内容四关 | 所有任务开始前 |
| L1 | [references/01-positioning.md](references/01-positioning.md) | 赛道、人设、人群画像、竞品、差异化 | positioning；新号/账号转型 |
| L2 | [references/02-content.md](references/02-content.md) | 爆款结构、选题、标题封面、正文、AI 生产 | topic / draft / packaging |
| L3 | [references/03-traffic.md](references/03-traffic.md) | 自然流量、标签、冷启动、付费流量、跨平台 | packaging / publish-gate / data |
| L4 | [references/04-private-domain.md](references/04-private-domain.md) | 互动、私信、社群、RFM 分层、召回 | data / retro / iterate |
| L5 | [references/05-monetization.md](references/05-monetization.md) | 品牌合作、带货、知识付费、AI 匹配 | 商业化阶段 |
| L6 | [references/06-growth.md](references/06-growth.md) | 后台数据、周复盘、A/B、内容组合、长效 | data / retro / iterate |
| L7 | [references/07-compliance.md](references/07-compliance.md) | 极限词、广告、AI 声明、隐私、敏感领域 | compliance 必读；选题/合作/投放先读 |

加载规则：

- 任何任务先读 L0，再读当前阶段对应的 1 层，不一次加载全部。
- compliance 阶段必读 L7，并用 [templates/compliance-wordlist.md](templates/compliance-wordlist.md) 全文扫描。
- 端到端任务按 playbook 执行：新号 [playbooks/launch-30d.md](playbooks/launch-30d.md)、单篇爆款 [playbooks/viral-note.md](playbooks/viral-note.md)、私域 [playbooks/private-domain.md](playbooks/private-domain.md)、首次变现 [playbooks/first-money.md](playbooks/first-money.md)、账号诊断 [playbooks/account-audit.md](playbooks/account-audit.md)。
- 知识体系与分层映射见 [references/knowledge-map.md](references/knowledge-map.md)；平台经验与规则有时效，冲突时以平台最新规则和账号实测为准。

### 主题深读（chapters/）

需要逐节方法、案例结构和执行细节时，加载对应章；只做快速判断时不必读。

| 章 | 文件 | 对应层 |
|---|---|---|
| 1 平台价值与定位 | [chapters/01-value-and-positioning.md](chapters/01-value-and-positioning.md) | L0 + L1 |
| 2 人设与差异化 | [chapters/02-persona-and-differentiation.md](chapters/02-persona-and-differentiation.md) | L1 |
| 3 内容与 AI 生产 | [chapters/03-content-and-ai.md](chapters/03-content-and-ai.md) | L2 |
| 4 流量破圈 | [chapters/04-traffic.md](chapters/04-traffic.md) | L3 |
| 5 私域收割 | [chapters/05-private-domain.md](chapters/05-private-domain.md) | L4 |
| 6 生命周期 | [chapters/06-lifecycle.md](chapters/06-lifecycle.md) | L4 |
| 7 流量变现 | [chapters/07-monetization.md](chapters/07-monetization.md) | L5 |
| 8 长效增长 | [chapters/08-growth.md](chapters/08-growth.md) | L6 + L7 |

### 速查与模式

- 一页速查（阶段/标题封面/正文/发布十问/数据/红线）：[references/cheatsheet.md](references/cheatsheet.md)
- 可复用结构（标题五式、正文四段、评论区 SOP、RFM 等）：[references/patterns.md](references/patterns.md)
- 术语口径：[references/glossary.md](references/glossary.md)

## 红线（任何阶段不得违反）

- 不保存账号、口令、Cookie、Token 等任何凭据。
- 不代登录、不接触登录态；登录只由 Owner 在专用浏览器 profile 完成。
- 默认不点发布；只有 Owner 明确授权后才允许代点，并回填回执。
- 不自动点赞/评论/私信/关注；不爬取或绕过平台接口抓取数据，数据只来自 Owner 手工导出或回填。
- 不伪造个人经历、身份、案例结果与数据；事实与来源无法核验时标注 `missing` 并降级。
- AI 生成或合成的文字、图片必须声明「笔记含AI合成内容」；未声明不得进入发布门。
- 所有内容在拿到发布回执前只能是 `ready-for-publish`，不得说成已发布。

## 九阶段流水线

| # | 阶段 | 负责角色 | 输入 | 输出 | 门禁 | 失败降级 |
|---|---|---|---|---|---|---|
| 1 | positioning 定位/账号校验 | content-planner | 账号定位卡、目标读者、内容支柱 | 定位卡、账号校验记录 | format（auto/block） | 定位缺失 → 停在定位阶段，列缺口清单，不进入选题 |
| 2 | topic 选题 | content-planner | 定位卡、素材与证据、历史工作项 | 选题卡（价值点/读者/证据需求） | format（auto/block） | 与历史重复或证据不足 → 回炉换题，记录废弃原因 |
| 3 | draft 生产 | content-writer | 选题卡、素材与事实来源 | 笔记草稿（标题+正文+标签草案） | format（auto/block） | 事实无法核验 → 改写为可核验表述或标注 missing，不虚构 |
| 4 | packaging 包装 | packager | 草稿、视觉素材与授权说明 | 封面 1080×1440、信息卡、标题候选≥5、钩子候选≥2、质量评审 | quality（auto/block） | 评分不达标 → 回退 draft 重写钩子/结构；视觉不合格 → 重做包装 |
| 5 | compliance 合规检查 | compliance-checker | 全部包装件、检查单 | 合规检查单与结论 | compliance（auto/block） | 命中极限词/外链/版权风险 → 退回 draft 或 packaging 修正 |
| 6 | publish-gate 人工发布门 | owner | 合规通过的内容包、发布辅助预检结果 | 发布回执（时间、内容编号、截图相对路径）；可选：发布页预填与预检 | publish（manual/block） | Owner 未发布或未授权 → 保持 `ready-for-publish`，不进入数据阶段 |
| 7 | data 数据回收 | content-planner | 发布回执、Owner 手工导出的数据 | 数据卡（指标+采样窗口） | format（auto/block） | 数据缺失 → 标注 missing 与原因，不以估算冒充实测 |
| 8 | retro 复盘 | owner | 数据卡、选题卡、合规记录 | 复盘卡（结论/证据/下一轮假设） | format（auto/block） | 样本不足 → 只做定性复盘并标注置信度 |
| 9 | iterate 迭代 | content-planner | 复盘卡、选题池 | 迭代卡（动作/负责人/验证指标） | format（auto/block） | 无可执行动作 → 归档本轮，等待新素材 |

阶段定义以 `config/flow-template.json` 为单一真值；角色与交接契约见 `config/roles.yaml`，门禁策略见 `config/gates.yaml`。

## 内容质量门（quality）

包装阶段的 quality 门在合规之前执行，拦住“信息正确但没人想看”的内容。规则与评分表见 [references/content-quality.md](references/content-quality.md)。

- 七维评分：钩子、目标读者、差异化、具体度、视觉、可收藏件、CTA；七维均 ≥3、平均 ≥4.0，钩子与差异化必须 ≥4。
- 标题候选 ≥5 个，钩子候选 ≥2 个；封面主文案 ≤12 字，一张图只讲一件事。
- 正文至少 3 个可指认的动作/工件；至少 1 个可收藏件（清单/流程图/模板）。
- 不达标即 block，退回 draft 或 packaging；评分结果写入 `quality-review.md`。

## 角色

| 角色 | 可指派类型 | 职责摘要 |
|---|---|---|
| content-planner | role:bot / worker | 定位、选题、数据回收、迭代计划 |
| content-writer | role:bot / worker | 笔记草稿生产 |
| packager | role:bot / worker | 封面、信息卡、标题、标签包装 |
| compliance-checker | role:bot / worker | 合规检查与结论 |
| owner | human:owner | 人工发布、复盘裁决与放行 |

## 工作项约定

一条内容 = 一个 workitem，字段固定为 `id / title / platform / stage / status / owner_role / inputs / outputs / gates / handoffs / updated_at`，模板见 `templates/content-item.json`。

- `id` 形如 `xhs-<yyyymmdd>-<slug>`；`stage` 取九阶段 id；`status` 取 `draft / in-progress / ready-for-publish / published / measured / archived`。
- 工作项持久化在内容工作区 `content-studio/`，目录与文件契约见 [references/content-studio-contract.md](references/content-studio-contract.md)。本技能只定义契约，不创建该目录。
- 每次阶段流转更新 `stage`、`status`、`outputs`、`handoffs` 与 `updated_at`；交接记录写明 from/to/artifact/time。

## 平台规格

小红书图文的具体规格（3:4 视觉、标题 ≤20 字、正文 ≤1000 字、标签 ≤10、合规重点）见 [references/platform-spec.md](references/platform-spec.md)。

## 发布自动化（publish-assist，可选）

Owner 在专用浏览器 profile 登录一次后，可驱动浏览器完成发布页预填：上传图片、填标题与正文、插入话题、选择 AI 声明，导出状态并跑预检，**停在发布按钮**。步骤、代码片段与踩坑见 [references/publish-automation.md](references/publish-automation.md)。

- 配置：工作区 `content-studio/.xhs-ops-cycle/profile.json`，字段见 `templates/publish-profile.example.json`；只放入口与路径，不写凭据。
- 预检：`python3 scripts/publish_preflight.py --state <editor-state.json> --kit <publish-kit>`；PASS 才允许进入发布门。
- 发布：默认由 Owner 本人点击；Owner 明确授权后才代点并回填 `publish.json`。
- 平台自动关联活动或追加话题时，必须报告 Owner，由 Owner 决定保留或取消关联。

## 工具脚本（tools/）

只读盘点和人工确认后的页面操作，统一走本机 CDP（默认 9222 端口）。所有点击脚本默认 dry-run，只有显式传入 `--confirm` 才执行；删除还需 `--allow-delete`。使用说明、红线和选择器速查见 [tools/README.md](tools/README.md)。

- `node tools/cdp.mjs pages`：列出可操作页面。
- `node tools/xhs-note-cards.mjs --match creator.xiaohongshu.com/new/note-manager`：读取笔记卡（ID、标题、时间、数据、可见性）。
- `node tools/xhs-edit-dump.mjs --match creator.xiaohongshu.com/publish/update`：读取编辑页可见性与发布按钮状态。
- `node tools/cdp-ax-click.mjs --match creator.xiaohongshu.com/publish/update --name 发布`：只定位发布按钮；加 `--confirm` 才点击。
- `node tools/pw-cdp.mjs pages`：Playwright over CDP，复用已登录 Chrome；只读。
- `node tools/xhs-editor-patch.mjs --match 'creator.xiaohongshu.com/publish/update' --replace '旧=>新'`：编辑页正文补丁；默认 dry-run，`--confirm` 才写入，不点发布/更新。

工具只负责“看清楚”和“按已授权的动作执行”，不替代发布门；发布/保存仍须 Owner 对具体笔记明确授权。

## 模板

- `templates/note.md`：笔记草稿模板（标题、正文、信息卡对应、标签）。
- `templates/checklist.md`：发布前检查单（质量、格式、合规、人工发布确认）。
- `templates/quality-review.md`：质量门评分表（标题/钩子候选与七维评分）。
- `templates/content-item.json`：工作项模板。
- `templates/positioning-canvas.md`：定位画布（赛道/人群/竞品/差异/账号资产）。
- `templates/note-brief.md`：单篇笔记 brief（选题评分、承诺、结构、视觉、合规）。
- `templates/title-cover-pack.md`：标题候选打分表与封面/信息卡设计包。
- `templates/rfm-matrix.md`：RFM 分层、策略与召回记录。
- `templates/compliance-wordlist.md`：极限词、功效承诺、诱导导流词表与替换。
- `templates/ai-prompt-pack.md`：定位、选题、标题、正文、封面、复盘、合规提示词。

## 自检

```bash
python3 skills/01-value-loops/media/xhs-ops-cycle/scripts/selftest.py
python3 skills/_shared/gates/cycle-neutrality/check.py --root skills/01-value-loops/media/xhs-ops-cycle --json
```

## 看板注册（可选）

`config/flow-template.json` 携带 `board_match`（workTypes / patterns）与九阶段定义，可由 Owner 映射为 master-control-board 的 `phases` 后登记；本技能不修改看板配置，也不改动任何既有技能文件。

## 自我进化（每次实操后必做）

每次在真实账号或真实浏览器上完成一次操作后，结束前做一次沉淀：

1. 先判断有没有可复用资产：CDP 脚本、页面选择器、检查单、模板、踩坑。
2. 可复用代码放 `tools/`：默认只读，点击必须显式 `--confirm`，删除额外 `--allow-delete`。
3. 流程、选择器、平台变化写进 `references/` 对应文件。
4. 更新 `scripts/selftest.py`：新文件加入必需清单，关键红线加入断言。
5. `MEMORY.md` 只记一行可跨会话复用的结论；细节留在技能文件。
6. 没有可沉淀的就明说，不硬造。

沉淀优先级：减少下一次操作步骤 > 防止一次事故 > 解释一个平台现象。

## 边界与反模式

- 不把上游 `personal-content-growth` 的 canonical 内容机械复制成本平台稿；平台原生改写。
- 不用单篇爆款倒推账号定位；不把个别数据当普遍结论。
- 不把 `ready-for-publish` 说成已发布，不把 Owner 未确认的动作写成已完成。
- 不把浏览器自动化预填当成发布；未拿到回执前不进入数据阶段。
- 不把 Owner 登录态写进内容文件、证据或技能目录。
- 不在技能目录写运行状态；工作项与成品只落内容工作区。

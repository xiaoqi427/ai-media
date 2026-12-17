---
name: bili-ops-cycle
description: B站专业运营 Cycle（bili-ops-cycle）。触发：B站运营、bilibili 视频、B站视频制作、账号运营、账号体检、内容日历、人设定位、爆款方法论、爆款扫描、爆款拆解、选题评分、成片、花生AI、hs CLI、投稿发布、置顶评论、合集、粉丝运营、5 类弹幕、联合投稿、直播运营、创作中心、数据复盘、商业变现、B站运营大揭秘、bili-ops-cycle。输出：L0–L9 分层知识 + 十一阶段单条视频闭环 + 账号增长外环。
metadata:
  author: xiaoqi427
status: draft
layer: "01-value-loops"
---

<!-- @author: xiaoqi427 -->

# B站专业运营 Cycle（bili-ops-cycle）

面向 B站横屏知识型视频的专业运营系统：一条视频 = 一个可追踪工作项，从账号体检、爆款扫描、选题、成稿、包装、制作、验片、合规、发布授权、投稿配套走到复盘；账号层再用「体检—策略—日历—社区—数据—策略更新」外环持续校准方向。默认执行器为花生AI 官方 CLI（hs）：成稿包 → AI 配音 + 素材混剪 + MG 成片 → 导出 → 投稿 → 审核复查 → 置顶评论/合集 → 数据复盘。Owner 只出现在两处：**发布授权（必须）** 与 **超预算确认（报价高于预算时）**。

## 任务与记忆标签（Tags First）

- 建任务/开工前先在描述首行写标签：`tags: project=<项目>; type=内容创作; flow=bili-ops-cycle; route=auto; env=none`。
- 路由与分派先命中标签（project/type/flow/route/env），再读正文；缺标签按本技能默认值补齐并回写任务卡。
- 检索历史先按 `#tag` 命中记忆，未命中再关键词/全文；写回记忆必须带标签，无标签不入库。
- 完整口径：`ai-spec/skills/_shared/tagging.md`。

## 定位

- 本技能是 B站账号运营的独立 cycle，采用「分层知识 + 双环执行」：
  - 内环（单条视频）：`positioning → trend-scan → topic → draft → packaging → produce → qa → compliance → publish-gate → publish → retro`。
  - 外环（账号增长）：`account-audit → strategy → calendar → publish → community → data-review → strategy-update`。
  - 支线（可选）：`live-plan → live-run → live-retro`；视频引擎稳定前不默认开播。
- 全自动链路：爆款扫描 → 选题 → 成稿包 → 配音分段稿 → hs 建项目/报价/制作/导出 → 验片 → Owner 授权 → hs 投稿 → 审核复查 → 置顶评论/合集 → 数据复盘。除 Owner 授权与超预算外，中间无人工操作。
- 降级路径：hs 不可用或无登录态时，停在成稿包交付（ready-for-publish），写明缺什么，不声称已生成成片。
- 上游可参考 `personal-content-growth` 的选题与平台适配方法，但本技能流程独立，不写改上游任何文件。

## 架构分层（L0–L9）

| 层 | 文件 | 解决什么问题 | 主要阶段 |
|---|---|---|---|
| L0 平台认知 | `references/00-platform.md` | 推荐链路、互动权重、平台文化、分区、会员等级、投稿类型 | 全程，尤其 trend-scan |
| L1 账号战略 | `references/01-account.md` | 人设三问、用户名、定位卡、生命周期、团队与矩阵、全职判断 | positioning、外环 |
| L2 选题内容 | `references/02-content.md` | 两大需求、核心观点、分享理由、热点、前 10 秒、爆款痛点 | trend-scan、topic、draft |
| L3 包装投稿 | `references/03-packaging.md` | 封面、标题、分区、标签、简介、定时发布、二创设置 | packaging |
| L4 制作剪辑 | `references/04-production.md` | 设备、录音、灯光、稳定、必剪/剪映、AI 制作栈、质量门 | produce、qa |
| L5 发布运营 | `references/05-operations.md` | 视频跳转、合集、分P、5 类弹幕、一键三连、联合投稿、跨平台 | qa、publish、retro |
| L6 直播 | `references/06-live.md` | 开通、设备、设置、分区、技巧、玩法 | 直播支线（可选） |
| L7 增长商业化 | `references/07-growth.md` | 生命周期、分发、团队、矩阵、竖版、黄金时间、商业化 | 外环、retro |
| L8 数据复盘 | `references/08-data.md` | 创作中心、数据中心、粉丝/互动/收益、漏斗诊断 | retro、外环 |
| L9 AI 自动化 | `references/09-ai-automation.md` | 提示词契约、工具栈、自动化、风控、发布授权 | 全程 |

- 知识主题到各层的映射见 `references/knowledge-map.md`；不在正文复刻外部原文与案例。
- 每轮至少读 L0、L2、L9；账号外环加 L1、L7、L8；直播支线加 L6。
- 分层是「知识入口」，不是新阶段；十一阶段顺序保持不变，阶段出口引用对应层的检查点。

## 爆款方法论（每轮前置）

- 每轮先跑 `scripts/hot_scan.py` 拉公开实时热门，按 `templates/hot-scan.md` 拆解 5–10 条同赛道爆款；扫描卡未通过不进选题。
- 基线方法与增量规则见 `references/viral-playbook.md`：同一手法需在 ≥3 条不同 UP 主的爆款中重复出现，才记为「新方法论」，并追加到增量日志。
- 扫描只读公开榜单，不登录、不带 Cookie；样本不足 5 条时补扫同分区与对标 UP 主近期稿件。
- 候选选题用 `scripts/topic_score.py` 做结构化评分；分数只排序，最终由人判断，不把评分当爆款保证。
- 深度拆解、成功逻辑模型组合与画题调用共享模块 `../../core/viral-lab/SKILL.md`：`teardown.py`（单条 B 站公开数据 / 本地视频 / 批量短视频 + 关键帧）→ `viral_lab.py learn / combine / forge` → 题材库 `library`；本模块的 `hot_scan.py`、`templates/hot-scan.md`、`viral-playbook.md` 继续作为平台侧入口，扫描卡与拆解记录可互相引用。

## 账号增长外环

| 步骤 | 产出 | 频率 | 负责角色 | 门禁 |
|---|---|---|---|---|
| account-audit 账号体检 | 账号体检卡（人设三问/用户名/内容支柱/生命周期/产能） | 每月/方向变化时 | content-planner | format |
| strategy 策略 | 本阶段唯一重点、内容支柱调整、产能与商业化边界 | 每月 | content-planner + owner | format |
| calendar 内容日历 | 4 周选题池、发布时段、系列/合集、热点配比 | 每周 | content-planner | format |
| publish 发布 | 单条视频按十一阶段执行 | 每条 | publisher | publish（manual/owner） |
| community 社区运营 | 置顶评论、5 类弹幕、三连、合集、联合投稿、跨平台 | 每条/每周 | publisher | format |
| data-review 数据复盘 | 漏斗、单条/系列/账号、生命周期判断 | 24 小时/7 天/每月 | content-planner | format |
| strategy-update 策略更新 | 下一轮 1–2 个假设、内容日历更新 | 每月 | content-planner + owner | format |

- 外环不替代单条视频十一阶段；它负责「做对的事」，内环负责「把事做对」。
- 账号体检卡、内容日历、复盘卡分别用 `templates/account-audit.md`、`templates/content-plan.md`、`templates/retro.md`。
- 直播支线用 `templates/live-plan.md`；开播前必须单独合规检查与 Owner 授权。

## 方法要点的 AI 化原则

1. 先提取可迁移规则：人设、选题、结构、包装、运营、数据，而不是复刻具体案例。
2. 每条规则落到一个层文件，并给出触发条件、输入、输出、检查点与失败降级。
3. 能自动化的做成脚本/模板/门禁；需要判断的保留人工，例如观点、事实、合规、发布。
4. AI 只做草稿与检查：不伪造经历/数据/案例，不替 Owner 做发布决定，不把单个案例当平台规律。
5. 新规律仍需 ≥3 条不同 UP 主重复；外部案例只作方法参照，不作为本账号数据。

## 红线（任何阶段不得违反）

- 不保存账号、口令、Cookie、Token；hs 凭据由 hs 自管（~/.hs），技能不复制、不落盘、不进工作项。
- 发布必须先拿到 Owner 明确授权（聊天一句话即可）；未授权不执行 `hs publish --submit`，也不代点任何发布按钮。
- 报价超过预算（默认 600 花生米/条）必须先问 Owner；预算内自动确认。预算写在 `config/gates.yaml` 的 spend 门。
- 只操作 Owner 自己的账号；互动仅限发布配套（置顶评论、合集），不做刷量、互赞、群发、私信。
- 数据只来自公开只读接口或 Owner 导出；不绕过鉴权抓取私有数据。
- 不伪造经历、身份、案例结果与数据；无法核验的标注 missing 并降级。
- 每轮选题前必须先做爆款扫描并落扫描卡；不得凭记忆套用旧方法论，也不得跳过同赛道爆款拆解。
- 授权前工作项最高状态为 ready-for-publish；未拿到 bvid 不得记为已发布。
- 成片角标/水印按实际如实描述，不把带角标说成无水印。
- 不做数字人矩阵、不批量铺号、不做纯 AI 拼接；AI 生成内容与商业合作如实标注。

## 十一阶段流水线

| # | 阶段 | 负责角色 | 输入 | 输出 | 门禁 | 失败降级 |
|---|---|---|---|---|---|---|
| 1 | positioning 定位/账号校验 | content-planner | 账号定位卡、目标读者、内容支柱、生命周期 | 定位卡、账号体检卡 | format（auto/block） | 定位缺失 → 停住列缺口，不进入选题 |
| 2 | trend-scan 爆款扫描与方法论更新 | content-planner | 定位卡、公开热门榜、对标 UP 主近期爆款 | hot-scan.md（≥5 条拆解、共性规律、方法论增量、3–5 候选） | format（auto/block） | 榜单不可用 → 用手动样本补齐并记录；不足 5 条 → 补扫后再选题 |
| 3 | topic 选题 | content-planner | 爆款扫描卡、定位卡、素材与证据、历史工作项 | 选题卡（两大需求/核心观点/分享触发点/证据/扫描依据） | format（auto/block） | 重复、无观点或证据不足 → 回炉换题并记录 |
| 4 | draft 成稿包 | script-writer | 选题卡、事实来源 | 定稿标题、逐字稿、分镜表、前 10 秒钩子、简介、置顶评论文案、合集规划、配音分段稿 | format（auto/block） | 事实无法核验 → 改写或标 missing，不虚构 |
| 5 | packaging 包装 | packager | 成稿包、视觉素材与授权说明 | 封面文案与版式、标题/分区/标签终稿、简介、定时发布计划、打码清单、素材清单 | format（auto/block） | 素材无授权或规格不符 → 替换/重排 |
| 6 | produce 制作 | producer | 成稿包、hs 登录态 | hs 项目号、报价、成片文件、账单、AI 制作栈记录 | spend（auto/block，≤预算自动） | 超预算 → 停住问 Owner；制作失败 → 重试一次后报错 |
| 7 | qa 验片 | qa-inspector | 成片文件、成稿包、L5 运营层 | 规格/音量/抽帧/字幕/成本核对、5 类弹幕触发点、一键三连与互动点 | format（auto/block） | 规格或音量不合格 → 退回 produce 重导 |
| 8 | compliance 合规终检 | compliance-checker | 成片、发布字段、检查单 | 合规结论（含第三方打码、极限词、AI/商业声明、直播/带货/抽奖/联合投稿/跨平台） | compliance（auto/block） | 命中 → 退回 draft/packaging 修正后重跑 |
| 9 | publish-gate 发布授权门 | owner | 合规通过的内容包、预览字段 | Owner 授权记录（时间与一句话） | publish（manual/block） | 未授权 → 保持 ready-for-publish |
| 10 | publish 投稿与配套 | publisher | Owner 授权、hs 导出、L5 运营层 | bvid、审核状态、置顶评论、合集、分P、联合投稿、跨平台、发布回执 | format（auto/block） | 审核驳回 → 记录原因并回报 Owner；配套失败 → 保留待办 |
| 11 | retro 数据回收与复盘 | content-planner | bvid、公开只读数据或 Owner 导出、L8 数据层 | 数据卡、复盘卡、迭代卡（漏斗/生命周期/分发/矩阵/黄金时间/下一轮假设） | format（auto/block） | 数据缺失 → 标 missing，只做定性复盘 |

### 阶段分层检查点

| 阶段 | 必查分层检查点 |
|---|---|
| positioning | L1：人设三问、用户名、定位卡、生命周期、产能 |
| trend-scan | L0：平台文化/分区/互动权重；L2：爆款规律与候选选题 |
| topic | L2：两大需求、核心观点、分享理由、避免内容；L9：选题评分 |
| draft | L2：前 10 秒、钩子、拍摄要点、剪辑节奏；L4：可执行性 |
| packaging | L3：封面/标题/分区/标签/简介/定时发布；L9：包装变体 |
| produce | L4：录音/灯光/稳定/剪辑/AI 制作栈；成本与授权 |
| qa | L4：质量门；L5：5 类弹幕、一键三连、互动点 |
| compliance | L9：风控；L5/L7：直播、带货、抽奖、联合投稿、跨平台 |
| publish-gate | 红线：Owner 授权、预算、只操作自己的账号 |
| publish | L5：合集、分P、联合投稿、跨平台、置顶评论 |
| retro | L8：漏斗；L7：生命周期、分发、矩阵、黄金时间；L9：复盘归因 |

阶段定义以 `config/flow-template.json` 为单一真值；角色与交接契约见 `config/roles.yaml`，门禁策略见 `config/gates.yaml`。

## 角色

| 角色 | 可指派类型 | 职责摘要 |
|---|---|---|
| content-planner | role:bot / worker | 账号体检/生命周期、爆款扫描、选题评分、内容日历、数据回收、复盘与迭代 |
| script-writer | role:bot / worker | 两大需求、核心观点、前 10 秒、钩子、逐字稿、分镜、配音分段稿 |
| packager | role:bot / worker | 封面、标题/分区/标签、简介、定时发布、置顶评论与合集规划 |
| producer | role:bot / worker | 设备/录音/灯光/剪辑、hs 建项目、报价、制作、导出、账单 |
| qa-inspector | role:bot / worker | 规格、音量、抽帧、字幕、成本核对、弹幕触发与三连/互动点 |
| compliance-checker | role:bot / worker | 极限词、版权、打码、AI/商业声明、直播/带货/抽奖/联合投稿/跨平台合规 |
| publisher | role:bot / worker | 投稿执行、审核复查、置顶评论、合集、分P、联合投稿、跨平台配置 |
| owner | human:owner | 发布授权、超预算裁决、账号方向与复盘方向裁决 |

## 工作项约定

一条视频 = 一个 workitem，字段固定为 `id / title / platform / stage / status / owner_role / inputs / outputs / gates / account / content / packaging / production / publish / ops / trend_scan / handoffs / updated_at`，模板见 `templates/content-item.json`。

- `id` 形如 `bili-<yyyymmdd>-<slug>`；`stage` 取十一阶段 id；`status` 取 `draft / in-progress / producing / exported / ready-for-publish / published / measured / archived`。
- `account` 记录生命周期阶段、人设、用户名、内容支柱、产能；`content` 记录两大需求、核心观点、钩子、分享触发点；`packaging` 记录标题、封面、分区、标签、定时发布时间。
- `production` 记录 pid、run_id、报价与实扣、成片文件、AI 制作栈；`publish` 记录 bvid、授权时间、投稿时间、审核状态；`ops` 记录置顶评论、合集、弹幕触发、三连、联合投稿、跨平台与复查时间。
- 工作项持久化在内容工作区 `content-studio/`（目录见 `references/content-studio-contract.md`）；成片 MP4 落 Owner 素材目录，不进工作区。
- 每次阶段流转更新 `stage`、`status`、`outputs`、`handoffs` 与 `updated_at`；交接写 from/to/artifact/time。

## 制作执行契约（花生AI）

命令细节、状态机、成本模型与坑位见 `references/production-contract.md`。主链路：

```bash
hs project create --script @成稿包.txt --aspect 16:9
hs use <pid>
hs plan confirm --estimate          # 报价，只读
hs plan confirm                     # 花积分、不可撤；≤预算自动，超预算先问 Owner
hs wait --pid <pid> --deadline 3600
hs export --pid <pid> --out <素材目录>/NN-成片-<slug>.mp4
hs account bill --pid <pid> --run latest
```

投稿：先 `hs publish`（不带 --submit，核对字段），Owner 授权后同一组参数加 `--submit`。

## 发布与配套

- 审核复查：投稿后用一次性定时任务检查公开只读接口（code=0 为已上线；-404 且创作中心 is_pubing 为审核中），出审即回报 Owner。
- 置顶评论：按成稿包文案在视频页发布并置顶；合集：在创作中心稿件编辑页添加/新建「AI工具实测」。
- 合集、分P、联合投稿、跨平台按 `templates/community-ops.md` 执行；入口不可用时保留待办并告知 Owner。
- 发布回执写 bvid 与时间；未出审不得说「已上线」，只说「审核中」。

## 平台规格与模板

- B站视频规格、投稿字段与合规重点见 `references/platform-spec.md`；包装字段的完整方法见 `references/03-packaging.md`。
- `templates/account-audit.md`：账号体检卡（人设三问/用户名/内容支柱/生命周期/产能）。
- `templates/content-plan.md`：内容日历（两大需求/核心观点/分享触发点/发布时段/状态）。
- `templates/community-ops.md`：发布后社区运营卡（置顶评论/弹幕/三连/合集/联合投稿/跨平台）。
- `templates/live-plan.md`：直播计划卡（目标/分区/设备/流程/合规/复盘，可选）。
- `templates/retro.md`：数据复盘卡（漏斗/完播/互动/生命周期/下一轮）。
- `templates/topic-candidates.json`：选题评分输入示例。
- `templates/hot-scan.md`：爆款扫描卡（每轮选题前必做）。
- `templates/script.md`：成稿包模板（爆款依据/标题/封面/逐字稿/分镜/简介/置顶/合集/合规）。
- `templates/voice-segments.md`：配音分段稿模板（TTS 友好切分与注音）。
- `templates/checklist.md`：全流程检查单（账号/内容/制作/验片/合规/授权/配套/数据）。
- `templates/content-item.json`：工作项模板。

## 可复用脚本与自我进化（tools/）

- `tools/` 存放每次真实运营动作沉淀下来的可复用脚本；清单与规则见 `tools/README.md`。
- 现有脚本：
  - `bili_public_audit.py`：账号/单条视频公开体检，只读公开接口，不登录、不带 Cookie；支持 `--bvid`、`--mid`、`--out`、`--json-out`。
  - `bili_package_check.py`：投稿包装检查（标题、标签、简介、封面、定时、AI/商业声明），有 FAIL 时退出码非 0。
  - `bili_make_assets.py`：本机生成头像、封面（16:9 与 4:3）、主页横幅；不下载字体、不上传。
  - `bili_script_to_srt.py`：分段配音稿转 SRT，按实际成片时长等比缩放。
- **自我进化规则：每次执行都要沉淀。** 每完成一轮体检、包装、发布配套或数据复盘，先判断当次动作能否抽象成脚本或检查项：能复用的放 `tools/`，只对本次有效的写成模板或参考层规则。
- 沉淀不是只加文件：新脚本必须登记到 `tools/README.md`，并在 `scripts/selftest.py` 补结构与关键串检查；不允许“只加脚本不加检查”。
- 收尾固定顺序：回读公开接口复核 → 跑 selftest → 跑中立性门禁 → 更新记忆 → 记录工作项。

## 自检

```bash
python3 skills/01-value-loops/media/bili-ops-cycle/scripts/selftest.py
python3 skills/_shared/gates/cycle-neutrality/check.py --root skills/01-value-loops/media/bili-ops-cycle --json
python3 skills/01-value-loops/media/bili-ops-cycle/scripts/topic_score.py --in skills/01-value-loops/media/bili-ops-cycle/templates/topic-candidates.json
```

- selftest 覆盖结构、frontmatter、八角色、四门禁、十一阶段、L0–L9 知识层、知识映射、模板、评分脚本、tools 脚本与违规串。
- 新增层或模板必须同步更新 selftest 的期望；不允许“只加文档不加检查”。

## 看板注册（可选）

`config/flow-template.json` 携带 `board_match`（workTypes / patterns）、`layers`（L0–L9）与 `subflows`（账号外环/直播支线），可由 Owner 映射为 master-control-board 的 `phases` 后登记；本技能不修改看板配置，也不改动任何既有技能文件。

## 边界与反模式

- 不把「已授权发布」与「已发布」混为一谈；bvid 到手才算发布。
- 不把旧导出任务复用出来的文件当成新渲染（导出可能命中缓存，字节相同即未重渲染）。
- 不把报价当最终账单；以 `hs account bill --run latest` 为准。
- 不把 AI 角标/平台水印说成可以去掉；导出参数无效时如实告知，必要时后期遮盖。
- 不在技能目录写运行状态；工作项与成品只落内容工作区与素材目录。
- 不把外部案例当本账号数据；不复刻或照搬他人原文、不伪造「百万 UP 主同款」结果。
- 不把 AI 草稿直接发布；观点、事实、合规、发布必须人工确认。
- 不把直播、矩阵、数字人当默认增长手段；视频引擎稳定前先做单账号闭环。
- 不把 5 类弹幕当固定公式；按账号受众调整，争议话题优先降温。
- 不跳过账号体检与月度复盘；只做单条视频容易在错误方向上努力。

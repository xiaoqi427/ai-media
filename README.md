# ai-media

AI 媒体运营技能库（脱敏版）：B站 / 抖音 / 小红书 / 微信视频号 / 微信公众号 / 快手。

## 近期视频

| 日期 | 视频 | 观看 |
|---|---|---|
| 2026-12-16 | 九个领域一块屏，AI 把事做对靠什么？ | [B站](https://www.bilibili.com/video/BV14Fm2z1Eh9) · [抖音](https://www.douyin.com/video/7719866265615093001) |
| 2026-12-15 | GPT-6.3 Astra刷屏！GPT在各行各业能干啥？ | [B站](https://www.bilibili.com/video/BV1SmUPziE2Q) · [抖音](https://www.douyin.com/video/7719443503385759026) · [视频号](https://weixin.qq.com/sph/AaclJXCjA) |
| 2026-12-14 | 2026 AI工具红黑榜：5个真省时间，3类只是假忙 | [B站](https://www.bilibili.com/video/BV1a1CDzdECp) · [抖音](https://www.douyin.com/video/7719024877948177673) · [视频号](https://weixin.qq.com/sph/A0XppTFtR) |

## 目录

- media-ops-cycle/ — 全平台媒体运营统一技能
  - SKILL.md：总入口、十一阶段内环、发布前硬门槛（P0）
  - platforms/：bilibili / douyin / xiaohongshu / weixin / kuaishou 五个平台模块（方法、模板、工具、自检）
  - core/compliance/：合规规则库（rulebook.json + lint）
  - core/viral-lab/：爆款拆解 → 成功模型库 → 画题 → 题材库 → 复盘诊断（scripts/diagnose.py）
  - scripts/selftest.py：统一自检（根结构 + 合规 + viral-lab + ai-director + 五平台）
  - tools/audit_leakage.py：防泄漏安全审计
- ai-director/ — AI 导演与成片自审模块（导演协议、动作喜剧、配音表演、评分卡、director_review.py、自检）
- evolution/ — 进化台账（README 协议、TEMPLATE、LOG 索引、records/ EVO 记录、selftest.py）
- CONTRIBUTING.md — 贡献指南（issue 表单、领取评论、分支与自检、PR 模板与检查）

## 快速开始

    cd media-ops-cycle
    python3 scripts/selftest.py       # 统一自检（含 ai-director、五平台）
    python3 tools/audit_leakage.py    # 敏感信息静态扫描

    cd ..
    python3 evolution/selftest.py     # 进化台账自检

## 脱敏说明

- 账号名、品牌名、签名、栏目名等替换为占位（你的账号名 / 你的品牌名 / 示例账号 等）；按自己的账号在 templates/.media-ops-cycle/config.example.yaml 里改。
- 自有作品 ID（BV 号 / 作品 ID）与自有作品数据、个人复盘数据已移除；仅本 README「近期视频」保留官方公开链接。
- core/viral-lab/library/topics.json 为示例种子题材库（performance / lessons 留空），拿到后按自己后台数据回填。
- 第三方公开爆款拆解的模型证据（core/viral-lab/models/success-models.json）属于方法论文库，保留原样。
- evolution/ 只带协议、模板、自检与本仓库自己的 EVO 记录；私有源库的个人历史记录不随库同步。

## 维护

- 每次 PR / push main 由 GitHub Actions（`.github/workflows/ci.yml`）自动跑三条自检：`media-ops-cycle/scripts/selftest.py`、`audit_leakage.py --target ..` 整库扫描、`evolution/selftest.py`；PR 另由 `.github/workflows/pr-body.yml` 检查正文的「问题 / 性能影响」必需段落；等 checks 绿再等 Owner 合并。
- 修改任务走 issue：用 `.github/ISSUE_TEMPLATE/` 的 Bug report / Feature request / Other 表单建单（Bug/Feature 自带 `流程:已计划`，选「涉及模块」自动补 `分类:xx` 标签），按 `AGENTS.md` 与 `CONTRIBUTING.md` 的流程领取、修改、开 PR；Owner 验收合并。标签定义见 `.github/labels.json`（类型 9 + 流程 6 + 分类 13）；流程标签词表对齐 Orca 的 item 状态（已计划 / 进行中 / 等待中 / 需要你 / 已完成 / 已取消）。
- 方法 / 流程 / 工具 / 模板层面的改动，按 evolution/README.md 记 EVO 记录并更新 evolution/LOG.md。
- 合规规则库改动按 media-ops-cycle/core/compliance/UPDATE-PROTOCOL.md 走，并更新 CHANGELOG.md。
- 整包更新走本地 sync/sync-ai-media.py（复制 → 脱敏 → 校验 → 推送）；重跑会整体覆盖 media-ops-cycle/、ai-director/、evolution/。
- 本地个人 skill / 草稿放 local-skills/（已 .gitignore），不进仓库。

## 许可

未声明开源许可证，默认保留所有权利。

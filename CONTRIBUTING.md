# 贡献指南（CONTRIBUTING）

感谢愿意改进 ai-media。这个仓库是脱敏版媒体运营技能库（media-ops-cycle / ai-director / evolution）。为了让 issue、PR 和验收都清楚，请按下面的流程来。

## 开始之前

- 先搜已有 issue（open 和最近 closed）：

      gh issue list -R xiaoqi427/ai-media --state all --search "<关键词>" --limit 20

  重复问题请直接在原 issue 补充线索，不要另开重复 PR。
- 新建 issue 用仓库的 issue 表单（`.github/ISSUE_TEMPLATE/`）：
  - **Bug report**：问题、复现、环境；自动带 `bug` 与 `流程:已计划`。
  - **Feature request**：使用场景、建议方案；自动带 `enhancement` 与 `流程:已计划`。
  - **Other**：其他问题或疑问；默认不带流程标签，需要 AI 处理时由 Owner 手动加 `流程:已计划`。
- 表单里的「涉及模块」会自动加上对应的 `分类:xx` 标签（见 `.github/workflows/issue-area-labeler.yml`）。
- **安全与敏感信息**：不要公开贴 token、cookie、密钥、真实账号数据或个人私有资料；涉及安全或敏感信息的问题不要开公开 issue / PR，先私下联系 Owner。

## 领取 issue

开始写代码前先在 issue 留一条领取评论，写清你的判断和计划，避免和别人撞车：

```text
已领取（I'd like to take this one.）

根因 / 现状：
...

Scope（范围）：
- ...

Planned verification（验证计划）：
- ...
```

- 还没确认根因时，写清目前的定位线索和下一步怎么查；如果某一步（例如某平台实测）你没法做，直接说明，不要含糊。
- 确认是重复 issue 时，评论最匹配的 issue 链接与原因，加 `duplicate` 标签，由 Owner 决定是否关闭。
- 流程标签用 `流程:*`（状态机）：`已计划 → 进行中 → 等待中 / 需要你 → 已完成 / 已取消`；`流程:进行中` 表示已领取，`流程:等待中` 等外部条件，`流程:需要你` 等 Owner 验收或拍板。详细说明见 `AGENTS.md`。

## 分支与改动

- 从 `main` 拉分支，名字写清改动，例如 `fix/selftest-python-path`、`feat/note-template`、`docs/contributing`、`chore/ci-cleanup`；避免 `test`、`misc`、`changes` 这类看不出内容的模糊名字。由 issue 流程自动领取时也可沿用 `issue/<n>-<短名>`。
- 保持改动小而聚焦：一个 PR 只解决一个用户可见的改进、一个 bug 或一个小重构；不要顺手格式化无关文件。
- 遵守仓库的脱敏红线（见 `AGENTS.md`）：不写入真实品牌名 / 账号名 / 自有作品 ID / 自有后台数据 / 本机绝对路径 / 第三方出版物元数据；第三方公开方法论证据保持原样。
- 如果改的是技能规则、工具、模板、自检或流程，按 `evolution/README.md` 在 `evolution/records/` 记一条 EVO 记录并更新 `evolution/LOG.md`；合规规则改动按 `media-ops-cycle/core/compliance/UPDATE-PROTOCOL.md` 同时更新 `CHANGELOG.md`。
- 修 bug 或加防护时，尽量补上能在修改前失败、修改后通过的测试；没有现成测试框架时，至少给出可复现命令并说明验证结果。只为容易悄悄回归、代价高的行为补测试，不要为简单 UI / 接线硬加脆测试。

## 本地自检

需要 Python 3.12；不需要额外第三方依赖。提交前在仓库根目录依次运行（三条都必须通过）：

```sh
python3 media-ops-cycle/scripts/selftest.py
python3 media-ops-cycle/tools/audit_leakage.py --target ..
python3 evolution/selftest.py
```

## 提交 PR

按仓库的 `.github/PULL_REQUEST_TEMPLATE.md` 逐段填完整，不要删标题；PR 检查（`.github/scripts/check_pr_sections.py`）会验证必需段落：

- `## 问题（Problem）`：哪里不对、影响谁，必须写实际内容（不能留空或只写 N/A / TODO）。
- `## 性能影响（Performance）`：说明对运行时间、CI 或使用成本的影响；没有影响也写成 `None, because <原因>`，只写 `None, because` 会被自动检查拒绝。
- `## 关联 issue（Linked Issue）`：外部贡献者必须关联真实 issue（写 `Closes #n` 或 `Fixes #n`，只写 `Refs #n` 不够）；没有实际 issue 的 PR 可能被直接忽略。
- `## 视觉证明（Visual Proof）`：界面、行为、文档渲染等可见变化要附前后对比（截图、录屏或对比文本）；确实没有视觉变化时写 `N/A` 并简述原因。
- `## 测试（Testing）`：写清手动与自动化验证；勾选并填写上面三条自检结果；新增测试要说明它在修改前会失败、修改后通过。
- `## 风险（Risk）`：标 `**Level:** Low / Medium / High`，写清可能坏什么、影响谁、如何回滚。
- `## AI 披露（AI Disclosure）` 与 `## Review`：如实写明用到的 AI 工具或模型，以及提交前的自查（脱敏、跨平台、安全、性能等）。
- 保持 PR 小而聚焦；版本号与发布由维护者统一管理，不要在功能 PR 里顺手改。

AI 协助的贡献也请按 `AGENTS.md` 的流程，在自动评论末尾加隐藏标记 `<!-- ai-media-bot -->`，方便区分自动跟进与人工回复。

## Community PRs

维护者欢迎并感谢每一份贡献。如果某个 PR 的方向很好但需要较大调整，维护者可能会基于你的想法或修复另外开一个干净的小 PR 来改编 / 重写；会保留原 PR 的署名和链接，不会抹掉贡献者的工作。也欢迎先开 issue 对齐方案再写代码，减少来回返工。

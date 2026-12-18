# EVO-20261218-02 · 学习 Orca 的 GitHub 流程并更新 ai-media 协作与 CI

| 字段 | 值 |
|---|---|
| ID | EVO-20261218-02 |
| 开始日期 | 2026-12-18 |
| 最后更新 | 2026-12-18 |
| 状态 | 进行中 |
| 对象 | ai-media 仓库：`.github/`、`AGENTS.md`、`CONTRIBUTING.md`、`README.md`、`sync/README.md`、`setup-ai-media-labels.py`、Orca 自动化提示词 |
| 触发 | Owner 指令「我说的orca流程是GitHub上的流程，你学习看了？https://github.com/stablyai/orca/issues，学习下，更新下」 |
| Owner 决策 | 学习公开仓库 stablyai/orca 的 issue / PR 流程，把 ai-media 现有流程更新到一致风格（保留本仓库的流程标签状态机与私有脱敏边界） |
| 验证结论 | 本地待验证 |

## 方案

### 背景与问题
- ai-media 现有 13 个按分类拆分的 issue 模板，缺少 Bug / Feature 结构化字段、查重约定、领取时的根因 / 范围 / 验证计划、PR 正文必需段落与自动检查。
- GitHub 默认英文类型标签此前未纳入管理（同步脚本会删除），无法用 `bug` / `enhancement` / `duplicate` 等类型标签分诊。
- 已有 webhook 自动化提示词仍按旧领取评论与旧 PR 正文（仅 `Closes #<n>`）工作，需要同步更新。

### 目标
- 按 stablyai/orca 做法落地 3 个结构化 issue 表单（Bug report / Feature request / Other）并禁用空白 issue。
- 合并标签体系为 3 组 28 个：类型 9 + 流程 6（继续对齐 Orca item 六状态）+ 分类 13；表单「涉及模块」自动补 `分类:xx`。
- 新增 `CONTRIBUTING.md`，补齐查重、领取评论、分支命名、本地自检、测试取舍、社区 PR 约定。
- PR 模板扩展为完整段落，新增 `pr-body` 工作流校验「问题」「性能影响」两段；`AGENTS.md` 与自动化提示词同步。

### 非目标 / 边界
- 不改任何平台发布动作、不做对外评论；仓库仍为私有，不做 branch protection / auto-merge。
- 不改 `media-ops-cycle` / `ai-director` / `evolution` 的技能内容与自检标准；不触碰开放中的 PR #3 分支。
- 保持脱敏红线：不写私有品牌 / 作品 ID / 后台数据 / 本机绝对路径 / token；仅保留第三方公开仓库链接与根 README 既有官方公开视频入口例外。

### 改动清单
- [x] `.github/ISSUE_TEMPLATE/`：删除 13 个旧分类模板；新增 `bug_report.yml`、`feature_request.yml`、`other.yml`、`config.yml`
- [x] `.github/workflows/issue-area-labeler.yml`：按「涉及模块」自动补 `分类:xx`（只补不删）
- [x] `.github/workflows/pr-body.yml` + `.github/scripts/check_pr_sections.py`：校验 PR 正文必需段落
- [x] `.github/PULL_REQUEST_TEMPLATE.md`：ELI5 / 问题 / 改了什么 / 为什么 / 关联 issue / 视觉证明 / 测试 / 性能影响 / 风险 / AI 披露 / Review / 清单
- [x] `.github/labels.json`（28 个标签）与 `sync/setup-ai-media-labels.py`（不再删除 GitHub 默认英文标签）
- [x] `CONTRIBUTING.md`（新增）、`AGENTS.md`、`README.md`、`sync/README.md`
- [x] 本地 skill `ai-media-issue-flow/SKILL.md` 与 Orca 自动化提示词同步新流程
- [x] 本 EVO 记录与双份 `evolution/LOG.md`

### 风险 / 需 Owner 确认
- 新 `pr-body` 检查上线后，旧流程开的开放 PR 若触发 synchronize / edit，正文缺「问题」「性能影响」会失败；需要按新模板补正文或由 Owner 决定处理。
- 免费私有仓库不支持 branch protection / auto-merge，维持不做。

## 执行日志

- `2026-12-18` 阅读 stablyai/orca 的 issue 表单、`issue-os-labeler` 工作流、`check-pr-sections` 脚本、PR 模板与 CONTRIBUTING 做法，映射到 ai-media 的流程标签与脱敏边界。
- `2026-12-18` 重写 issue 模板、标签、PR 模板与贡献指南，新增 area labeler 与 pr-body 检查；同步 `AGENTS.md`、`README.md`、`sync/README.md` 与标签同步脚本。
- `2026-12-18` 本地验证：提交的 JSON / YAML 全部可解析；`check_pr_sections.py` 正反样例（通过 / 缺段 / 空段 / 占位 / TODO）结果符合预期；媒体自检 TOTAL 210 FAIL 0；audit_leakage 267 文件 0 风险；evolution 自检待新增记录后复跑。

## 验证证据

| 检查 | 命令 / 方法 | 结果 |
|---|---|---|
| JSON / YAML 解析 | `python3` + `yaml.safe_load` | labels.json 28 条；3 个 workflow、3 个表单 + config 全部可解析 |
| PR 正文检查器 | `python3 .github/scripts/check_pr_sections.py` 5 个样例 | 完整正文 exit 0；缺段 / 空段 / 占位 / TODO 全部 exit 1 |
| 媒体统一自检 | `python3 media-ops-cycle/scripts/selftest.py` | TOTAL 210 FAIL 0 |
| 泄漏审计 | `python3 media-ops-cycle/tools/audit_leakage.py --target ..` | 267 文件，0 风险 |
| 进化自检 | `python3 evolution/selftest.py` | 待复跑 |
| 远端标签 | `gh label list` | 待同步（28 个） |
| GitHub Actions CI | `gh run list / view` | 待推送后验证 |

## 结果与后续

- 结果：本地文件与脚本已更新，待标签同步、提交推送与 CI 验证。
- 遗留 / 下一步：同步 28 个标签；更新 Orca 自动化提示词（保留原 webhook 事件规则）；推送后确认 ci / pr-body / issue-area-labeler 工作流状态；提示 PR #3 正文旧段落风险。
- 关联文件：`.github/ISSUE_TEMPLATE/*`、`.github/workflows/{pr-body,issue-area-labeler}.yml`、`.github/scripts/check_pr_sections.py`、`.github/PULL_REQUEST_TEMPLATE.md`、`.github/labels.json`、`CONTRIBUTING.md`、`AGENTS.md`、`README.md`、`sync/README.md`、`sync/setup-ai-media-labels.py`。

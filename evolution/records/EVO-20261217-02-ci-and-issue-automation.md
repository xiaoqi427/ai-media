# EVO-20261217-02 · AI 媒体库 CI 与多事件 issue 自动跟进

| 字段 | 值 |
|---|---|
| ID | EVO-20261217-02 |
| 开始日期 | 2026-12-17 |
| 最后更新 | 2026-12-17 |
| 状态 | 完成 |
| 对象 | `ai-media` 仓库：`.github/workflows/ci.yml`、`AGENTS.md`、`README.md`、GitHub webhook、Orca 自动化「ai-media issue 流程自动跟进」、本地 skill `ai-media-issue-flow` |
| 触发 | Owner 指令「加，优化」：相对 Orca GitHub 原生管理补齐 CI 与更多唤醒事件 |
| Owner 决策 | 加 CI 与多事件自动跟进；branch protection / auto-merge / 合并后删分支不做（Owner：「这个不高」） |
| 验证结论 | 完成：本地三条自检 FAIL 0；GitHub Actions run 50084017477、50085035824、50085570957 success；issue_comment 新评论唤醒（run 2/7）均静默无副作用，删评论被过滤不唤醒；收紧规则后 workflow_run in_progress/requested 被过滤、completed(success) 空跑 run 8 静默 |

## 方案

### 背景与问题
- 仓库没有 `.github/workflows`：三条自检（media-ops-cycle selftest、audit_leakage 整库扫描、evolution selftest）只能靠 AI 本地跑，PR 上没有 checks，也无法接 CI 事件。
- 只有一个唤醒事件（issue 挂 `流程:已计划`）：Owner 在 issue 评论回复、PR 被合并、CI 失败都不会唤醒 AI，要等 AI 下次主动查。
- 仓库没有 description / topics。

### 目标
- 加 GitHub Actions CI：`pull_request` 与 `push main` 跑三条自检。
- GitHub webhook 扩到 `issues` / `issue_comment` / `pull_request` / `workflow_run`，Orca 自动化处理下面三类事件（最终实现是一条宽 webhook 规则 + 提示词按事件字段分流，见执行日志）：
  - issue 新评论：Owner 回复（不带 `<!-- ai-media-bot -->` 标记）唤醒继续；自己的自动评论带标记，不重复动作（防循环）。
  - PR 合并：关联 issue 自动改 `流程:已完成` 并评论。
  - CI 失败：在 PR 原分支修到自检全过再 push；同一 PR 自动修 2 次仍失败改 `流程:需要你`。
- `AGENTS.md` / `README.md` / 本地 skill 同步评论标记、CI、自动跟进约定；仓库补 description 与 topics。

### 非目标 / 边界
- 不做 branch protection / ruleset（私有免费仓库不可用）、不开启 auto-merge 与合并后删分支（Owner：「这个不高」）。
- 不改标签词表与 `AGENTS.md` 的 1–9 步流程；不新建 GitHub Projects 板。
- 发布与对外动作仍等 Owner 确认。

### 改动清单
- [x] `.github/workflows/ci.yml`：ubuntu + Python 3.12，依次跑 media-ops-cycle selftest、audit_leakage `--target ..`、evolution selftest
- [x] `AGENTS.md`：评论标记约定、CI 说明、新增「自动跟进（webhook）」一节
- [x] `README.md`：维护一节补 CI 说明
- [x] `evolution/records/EVO-20261217-02-ci-and-issue-automation.md` + `evolution/LOG.md`（本记录）
- [x] GitHub 仓库 webhook：订阅事件扩为 issues / issue_comment / pull_request / workflow_run
- [x] Orca 自动化：改名「ai-media issue 流程自动跟进」，1 条 webhook 规则（`headers.x-github-event in issues,issue_comment,pull_request,workflow_run`、`body.action in labeled,opened,created,closed,completed`、`body.repository.full_name = xiaoqi427/ai-media`）+ 12 字段 pick + 分发提示词
- [x] 仓库 description / topics；本地 skill `ai-media-issue-flow` 同步

### 风险 / 需 Owner 确认
- webhook 以仓库账号身份推送事件，无法区分「Owner 回复」与「AI 自动评论」，靠隐藏标记 `<!-- ai-media-bot -->` 识别自己；提示词里写清了带标记的最新评论不做任何动作。
- AI 自己带标记的评论也会唤醒一次空跑（提示词回 `NO_REPLY` 静默）；workflow_run completed success 同理；issue 量小可接受。
- CI 失败自动修最多 2 次，避免死循环。

## 执行日志

- `2026-12-17` 加 `.github/workflows/ci.yml`；改 `AGENTS.md`（评论标记、CI、自动跟进）、`README.md`、`sync/README.md`、本地 skill、本记录与 LOG。
- `2026-12-17` 本地三条自检全过；commit `06523be` 推 main；GitHub Actions workflow `ci`（id 458080227）run `50084017477` 成功；仓库 description / topics 已设；webhook 726333328 events 扩为 issues / issue_comment / pull_request / workflow_run。
- `2026-12-17` 坑：`orca automations edit` 实测一次传多个 `--on` 只保存最后一条（4 条剩 1 条）；一条 webhook 规则最多 8 个 `where` / 12 个 `pick`。改法：保留同一自动化与 webhook（不重新生成 URL），存 1 条宽规则 `webhook.call where="body.repository.full_name = xiaoqi427/ai-media"` + 12 个 pick 字段（含 `headers.x-github-event`），提示词按 `x-github-event` + `action` 判别事件并分流；无需处理的分支回 `NO_REPLY` 保持安静，避免空跑消息打扰。
- `2026-12-17` 实测：issue #1（已关闭）发无标记测试评论 → webhook 收到并 completed → run 2，已关闭不动作、无输出；删掉测试评论 → run 3，不动作、无输出；issue #1 状态 / 标签 / 评论回读无变化。
- `2026-12-17` 收紧规则：`headers.x-github-event in issues,issue_comment,pull_request,workflow_run`、`body.action in labeled,opened,created,closed,completed`、`body.repository.full_name = xiaoqi427/ai-media`（`opened` 兜底模板建 issue 自带标签的场景，分支 1 用 `gh issue list --label 流程:已计划` 复核）；12 字段 pick 不变；无需处理的分支回 `NO_REPLY`。
- `2026-12-17` 完成记录并二次同步：commit `1090088` 推 main；CI run `50085035824` success；期间 workflow_run requested / in_progress / completed(success) 各触发一次（run 4–6）均无输出、无 GitHub 操作；收紧后再发无标记测试评论 → run 7 completed 无输出；删除该评论 → call ignored（`body.action in ...` 不匹配）、不产生 run；issue #1 回读状态 / 标签 / 评论数不变（2 条）。
- `2026-12-17` 文档对齐（LOG / README / 本地 skill / AGENTS 补 `opened` 兜底说明）三次同步：commit `9d04631` 推 main；CI run `50085570957` success；收紧规则后该次 CI 的 workflow_run in_progress / requested 两次 call ignored（`body.action in ...` 不匹配），completed(success) → run 8 completed 无输出、无 GitHub 操作。

## 验证证据

| 检查 | 命令 / 方法 | 结果 |
|---|---|---|
| 本地三条自检 | media-ops-cycle selftest / audit_leakage --target .. / evolution selftest | 统一 210 FAIL 0；263 文件 0 风险；evolution 64 FAIL 0 |
| GitHub Actions CI | `gh run view 50084017477` / `50085035824` / `50085570957 -R xiaoqi427/ai-media` | 三次 push main 均 success（workflow `ci`，commit 06523be / 1090088 / 9d04631） |
| webhook 订阅 | `gh api repos/xiaoqi427/ai-media/hooks/726333328` | events = issues, issue_comment, pull_request, workflow_run；active，content_type=json |
| issue_comment 唤醒 | issue #1 发无标记测试评论 → `orca webhooks calls --hook wh_jvZsEG4CmhCjcNUx --json` | call 匹配 → run 2 completed；已关闭 issue 不动作、无输出（NO_REPLY） |
| 删评论事件 | 删掉测试评论 → 同上 | run 3 completed 不动作无输出（宽规则时）；收紧规则后删评论 → call ignored（`body.action in ...` 不匹配）、不产生 run；issue #1 标签 / 状态 / 评论数不变 |
| CI 事件空跑 | workflow_run requested / in_progress / completed(success) | run 4–6 completed、无输出、无 GitHub 操作 |
| 收紧后评论唤醒 | issue #1 再发无标记测试评论 → 再删除 | 评论 run 7 completed 无输出；删评论 ignored；issue #1 不变 |
| 收紧后 CI 事件过滤 | `orca webhooks calls --hook wh_jvZsEG4CmhCjcNUx --json` + `orca automations runs --id d32c8569-... --limit 3 --json` | workflow_run in_progress / requested 两次 call ignored；completed(success) → run 8 completed、outputSnapshot null；issue #1 仍 CLOSED / 2 条评论 |
| 自动化规则回读 | `orca automations show d32c8569-... --json` | 1 条规则：event `in` 四类 + action `in` 五值 + 仓库匹配 + 12 字段 pick；名「ai-media issue 流程自动跟进」；runsIn new / resultsTo chat |

## 结果与后续

- 结果：CI 与多事件自动跟进上线；领活 / issue 评论 / PR 合并 / CI 失败由 webhook 唤醒，其它事件安静忽略。
- 遗留 / 下一步：Orca 当前只保留一条 webhook 规则，改用宽规则 + 提示词分流（未来若支持多条规则可再拆细）；PR 合并、CI 失败两个分支尚未被真实事件触发，等首次真实 PR 验证；AI 自己的评论会触发一次空跑，提示词回 NO_REPLY 静默。
- 关联文件：`.github/workflows/ci.yml`、`AGENTS.md`、`README.md`、GitHub webhook 726333328、Orca 自动化 d32c8569-b939-4769-a293-a07f8f2d61ac、本地 skill `ai-media-issue-flow`。

# AGENTS.md — 给 AI 的 issue 协作说明

本仓库是 media-ops-cycle 技能（B站 / 抖音 / 小红书 / 微信视频号 / 微信公众号 运营）的脱敏发布版，并带 `ai-director/`（AI 导演与成片自审）与 `evolution/`（进化台账）。
Owner 用 GitHub issue 派活：凡是带 `流程:已计划` 标签的 open issue，AI 可以直接领取并按本文件流程动手，不用再问。

本仓库的 GitHub 流程参考公开仓库 `stablyai/orca` 的 issue / PR 实践：结构化 issue 表单（Bug / Feature / Other）+ 先声明再动手的领取评论 + 完整 PR 模板与 PR 正文检查。

> 标签词表对齐 Orca 的 item 状态：`planned` 已计划 / `in-progress` 进行中 / `waiting` 等待中 / `needs-you` 需要你 / `done` 已完成 / `canceled` 已取消（中文界面同名）。
> 注意：Orca 原生的 `github.labeled` 触发不会因自己账号（Owner）的标签操作而唤醒，所以本仓库用 GitHub webhook → Orca 自动化把 issue 事件转进来（见下面「自动跟进（webhook）」）；找活仍用下面的 `gh issue list`。

## Issue 表单（`.github/ISSUE_TEMPLATE/`）

- `bug_report.yml`（Bug report）：标题前缀 `[Bug]: `，自动带 `bug` + `流程:已计划`；必填「涉及模块」「运行环境」「问题详情」。
- `feature_request.yml`（Feature request）：标题前缀 `[Feature]: `，自动带 `enhancement` + `流程:已计划`；必填「涉及模块」「问题或使用场景」「建议方案」。
- `other.yml`（Other）：标题前缀 `[Other]: `，默认不带标签，只必填「详情」；需要 AI 处理时由 Owner 手动加 `流程:已计划`。
- `config.yml`：`blank_issues_enabled: false`，不允许空白 issue。
- Bug / Feature 的「涉及模块」下拉由 `.github/workflows/issue-area-labeler.yml` 自动同步 `分类:xx` 标签（只补不删，手动补的其它分类保留）。

## 标签（`.github/labels.json`）

标签分三组：类型标签（问题性质）、流程标签（状态机）、分类标签（涉及模块）。

### 类型标签（问题性质，可多选）

| 标签 | 含义 | 谁设置 |
| --- | --- | --- |
| `bug` | 某处不工作或不符合预期 | Bug report 表单自带；Owner / AI 分诊时可补 |
| `enhancement` | 新功能或改进建议 | Feature request 表单自带；Owner / AI 分诊时可补 |
| `documentation` | 文档补充或修正 | Owner / AI 分诊时 |
| `question` | 需要进一步信息或疑问 | Owner / AI 分诊时 |
| `duplicate` | 重复 issue / PR | 评论说明最匹配的 issue 后设置 |
| `invalid` | 不成立或信息不足 | Owner / AI 说明原因后设置 |
| `wontfix` | 不会处理 | Owner |
| `good first issue` | 适合首次贡献者的入门任务 | Owner |
| `help wanted` | 需要额外协助 | Owner |

### 流程标签（状态机，一个 issue 同时只挂一个）

| 标签 | Orca 状态 | 含义 | 谁设置 |
| --- | --- | --- | --- |
| `流程:已计划` | `planned` 已计划 | 已就绪，AI 可领取 | Bug / Feature 表单自带；Other 需 Owner 手动加 |
| `流程:进行中` | `in-progress` 进行中 | AI 已领取，正在改 | AI 领取时 |
| `流程:等待中` | `waiting` 等待中 | 等外部条件（CI、上游依赖、回复）——评论写清等什么、什么会唤醒 | AI 被卡住时 |
| `流程:需要你` | `needs-you` 需要你 | 已推送 PR 等 Owner 验收，或有选择题要 Owner 拍板——评论写清问题、选项与推荐 | AI 改完 / 要 Owner 决定时 |
| `流程:已完成` | `done` 已完成 | Owner 验收通过 | Owner（通常同时关 issue） |
| `流程:已取消` | `canceled` 已取消 | 放弃、不合并——评论写原因 | AI 或 Owner |

「等待中」和「需要你」别混：等的是机器 / 外部事实 → 等待中；等的是 Owner 拿主意 → 需要你。

### 分类标签（改哪一块，可多选）

| 标签 | 范围 |
| --- | --- |
| `分类:核心框架` | media-ops-cycle/SKILL.md、core/workflow、core/compliance、core/platform-matrix |
| `分类:viral-lab` | media-ops-cycle/core/viral-lab |
| `分类:AI导演` | ai-director（AI 导演、动作喜剧、配音表演、成片自审评分卡、director_review.py） |
| `分类:进化台账` | evolution（EVO 记录、LOG 索引、台账协议与自检） |
| `分类:平台-B站` | media-ops-cycle/platforms/bilibili |
| `分类:平台-抖音` | media-ops-cycle/platforms/douyin |
| `分类:平台-小红书` | media-ops-cycle/platforms/xiaohongshu |
| `分类:平台-微信` | media-ops-cycle/platforms/weixin（视频号 + 公众号） |
| `分类:脚本工具` | media-ops-cycle/tools 与各平台 tools/ |
| `分类:模板` | media-ops-cycle/templates 与各平台 templates/ |
| `分类:脱敏` | 脱敏 / 敏感信息相关（见下「脱敏红线」） |
| `分类:仓库文档` | 仓库根 README.md、AGENTS.md、CONTRIBUTING.md、.github/ |
| `分类:新增技能` | 往仓库加新的技能 / 模块 |

## 按问题类型套技能

动手前先看这次 issue 是什么问题；若当前环境里有对应技能，先读它的 SKILL.md 再动手（没有就按本文件流程直接做）：

| 问题 | 技能 |
| --- | --- |
| 本仓库的技能内容与运营规则（发布门槛、viral-lab、平台模块等） | `media-ops-cycle`（本仓库就是它的脱敏发布版） |
| 成片自审、配音表演、导演评分卡 | `ai-director`（本仓库 `ai-director/SKILL.md`） |
| 修 bug / 排查异常 | `bug-fix-cycle`（或 `systematic-debugging`） |
| 新功能、需求从提出到上线 | `dev-cycle` |
| 通用研发小步迭代 | `code-cycle` |
| 测试设计与回归 | `testing-cycle` |
| 架构 / 技术方案设计 | `req-to-design`、`tech-design` |
| 文档治理 / 文档核对 | `docs-governance` |
| 代码审查 | `code-review` |

## AI 工作流程

1. **找活 + 查重**：`gh issue list -R xiaoqi427/ai-media --state open --label '流程:已计划'`。领取前先搜 open 与最近 closed 的同类 issue：`gh issue list -R xiaoqi427/ai-media --state all --search '<关键词>' --limit 20`。若确认重复：评论最匹配的 issue 链接与原因，加 `duplicate`，去掉 `流程:已计划` 改 `流程:需要你` 请 Owner 决定是否关闭；不要重复开 PR。
2. **领取**：读完整 issue（含评论、截图、日志）；信息不够就在一条评论里具体列出缺什么（只问一次）并把标签改为 `流程:等待中`。能做的：`gh issue edit <n> -R xiaoqi427/ai-media --remove-label '流程:已计划' --add-label '流程:进行中'`，并评论：
   - `已领取，准备这么改：`
   - `根因 / 现状：...`
   - `Scope（范围）：...`
   - `Planned verification（验证计划）：...`
   - 没法复现或没法执行某项验证时直接写明。评论末尾加 `<!-- ai-media-bot -->`。
3. **动手**：从 main 拉分支 `issue/<n>-<短名>`（也可用 `fix/feat/docs/chore/<短名>` 这类描述性名字；不要用 `test` / `misc` / `changes`），只改 issue 涉及的文件；不改无关文件、不顺手格式化。先按上表套技能；合规规则 / 进化记录按下面两节的要求做。
4. **自检（必跑，三条都要过）**：
   - `python3 media-ops-cycle/scripts/selftest.py` → 必须 FAIL 0（根自检会依次跑合规、viral-lab、ai-director 与五个平台模块）
   - `python3 media-ops-cycle/tools/audit_leakage.py --target ..` → 必须 0 风险（整库扫描）
   - `python3 evolution/selftest.py` → 必须 FAIL 0
5. **提交 PR**：commit 写清改了什么（`fix|feat|docs: ... (issue #<n>)`），push 分支、开 PR。PR 正文按 `.github/PULL_REQUEST_TEMPLATE.md` 填完整（不要删标题）：`Closes #<n>` 放「关联 issue」；「问题」「性能影响」必须写实际内容（没有性能影响写 `None, because <原因>`）；有 UI / 行为 / 文档渲染变化附前后证明，否则 Visual Proof 写 `N/A` 并说明原因；测试段写清三条自检结果、风险标 Level、AI 披露与自查。`.github/workflows/pr-body.yml` 会自动检查「问题 / 性能影响」两段。不要直推 main，等 Owner 合并。
6. **交回**：`gh issue edit <n> -R xiaoqi427/ai-media --remove-label '流程:进行中' --add-label '流程:需要你'`，并在 issue 评论：改了哪些文件 + PR 链接 + 自检结果 + 要 Owner 决定的事（问题、选项、推荐）。
7. **等待中**（卡在外部条件：缺依赖、等 CI、等上游回复）：去掉 `流程:进行中`、加 `流程:等待中`，评论写清在等什么、满足什么条件后继续。
8. **要 Owner 拿主意**：去掉 `流程:进行中`、加 `流程:需要你`，评论写清问题 + 选项 + 推荐；不要猜。
9. **放弃**：去掉 `流程:进行中`、加 `流程:已取消`，评论写原因。

> **评论标记**：AI 用 gh 发的每条 issue / PR 评论，末尾都加一行隐藏标记 `<!-- ai-media-bot -->`（自动评论用来识别「自己发的」，避免自己评论触发自己）。
> **CI**：PR 与 push main 由 GitHub Actions（`.github/workflows/ci.yml`）自动跑第 4 步同样的三条自检；PR 另由 `.github/workflows/pr-body.yml` 检查正文必需段落。PR 上等 checks 绿再交回「流程:需要你」。
> **外部贡献**：人工贡献按 `CONTRIBUTING.md` 的领取评论、分支命名与 PR 模板来；维护者可能基于贡献者的想法另开干净 PR，会保留署名和链接。

## 自动跟进（webhook）

仓库 webhook 订阅 `issues`、`issue_comment`、`pull_request`、`workflow_run` 四类事件，转给 Orca 自动化处理：

| 事件 | AI 自动动作 |
| --- | --- |
| issue 被挂上 `流程:已计划`（Bug / Feature 模板建单自带标签的 `opened` 也算，用 `gh issue list --label '流程:已计划'` 复核） | 按上面 1–9 步查重、领取、修改、开 PR；没有可领取的就安静结束（只回 `NO_REPLY`） |
| issue 收到新评论（仅 created；PR 下的评论不算） | 最新评论带 `<!-- ai-media-bot -->` 标记（自己发的）→ 不做任何 GitHub 操作；不带标记（Owner 新回复）→ 按 issue 当前流程标签与回复内容继续或回应；issue 已关闭不动作 |
| PR 合并（closed 且 merged） | 把关联 issue（PR 正文 `Closes #<n>`）的流程标签改成 `流程:已完成` 并评论；未合并关闭则不动 |
| CI 或 PR 检查失败（`workflow_run` 完成、结论 failure） | 若是 `pr-body` 正文检查失败：按 PR 模板补齐正文必需段落（缺关键信息则改 `流程:需要你` 问 Owner），不改代码；若是三条自检失败：在 PR 原分支修到全过并 push，同一 PR 自动修过 2 次仍失败 → 改 `流程:需要你` 并评论失败要点；main 上 push 失败则拉 `fix/ci-<run_id>` 分支修好开 PR，不直推 main |

- 已关闭的 issue 不要动标签或代码（除非 Owner 明确让重开）。
- 同一 PR 已有自动修复提交时不要重复开 PR，push 到原分支即可。
- 其它/无需处理的 webhook 事件（别的标签、其它 PR 动作、CI 成功、编辑或删除评论等）不做任何 GitHub 操作，安静结束（只回 `NO_REPLY`）。

## 改合规规则（core/compliance）

改 `media-ops-cycle/core/compliance/rulebook.json` 或 `lint.py` 等合规规则时：

- 先读 `media-ops-cycle/core/compliance/UPDATE-PROTOCOL.md`，按它的流程走（触发信号、改规则步骤、复核日）；
- 同步更新 `media-ops-cycle/core/compliance/CHANGELOG.md`（版本、日期、规则 ID、依据）；只改 rulebook 不更新 CHANGELOG 不算完成；
- `media-ops-cycle/scripts/selftest.py` 会跑合规自检，先过再提 PR。

## 记一次进化（evolution）

只要这次改动是方法 / 流程 / 规则 / 工具 / 模板 / 自检层面的（不是纯错别字、不是一次性小修补），就在 `evolution/records/` 按 `evolution/TEMPLATE.md` 记一条，并更新 `evolution/LOG.md`（最新在上）：

- 文件名 `EVO-YYYYMMDD-NN-<kebab-slug>.md`；日期 = 开始当天（东八区），`NN` 当天从 `01` 递增，编号不复用；
- 开工先写「元数据 + 方案」，执行中往「执行日志」追加（只追加、不改旧条目），收尾补「验证证据」与「结果与后续」，状态改为 `完成 / 放弃 / 被取代`；
- 记录里不能出现脱敏红线里的任何内容，也不写以用户主目录开头的绝对路径；
- 收尾必跑 `python3 evolution/selftest.py`，FAIL 0 才算完。

## 脱敏红线（本仓库是脱敏版，写入的任何内容都不能含）

- 真实品牌名、账号名、签名、作者 ID → 用「你的品牌名 / 你的账号名 / 示例账号 / 主讲人」这类占位。
- 自己的作品 ID（B站 BV 号、抖音作品 ID 等）与自己的后台数据（播放、点击率、完播率等真实数字）→ 示例数字并标「示例」。例外：根 `README.md` 的「近期视频」表格保留官方公开链接用于引流，其余文件不写。
- 本机绝对路径（用户主目录下的路径）、真实复盘报告路径、任何 token / cookie / 密钥。
- 私有来源仓库里的旧品牌名、旧栏目名、系列名。
- 不收录任何第三方出版物的书籍元数据、原样篇目或试读转述；平台方法论只保留独立整理的知识地图与主题深读。
- 第三方公开方法论证据（`core/viral-lab/models/success-models.json` 里的公开创作者与公开作品）保留原样，不要改成编造数据。

## 其它约定

- 改动保持小而单一：一个 issue 一个目的；涉及多块就让 Owner 补 分类 标签或另开 issue。
- 不要改 `.github/labels.json` 的标签语义和本文件的流程；Owner 要改会另开 issue。
- `media-ops-cycle/`、`ai-director/`、`evolution/` 由私有源目录脱敏同步覆盖（整包重跑会重建这三处）：PR 合并后 Owner 会把改动回流到源目录再同步；不要在这三处放只在仓库里改的临时文件。`README.md`、`AGENTS.md`、`CONTRIBUTING.md`、`.github/` 不会被同步覆盖。本地个人 skill / 草稿放 `local-skills/`（已 .gitignore，不进仓库）。
- 改完必须保证第 4 步三条自检全过；PR 正文必须保留并填好模板必需段落；改不动就如实写「流程:等待中」或「流程:需要你」，不要交半成品。

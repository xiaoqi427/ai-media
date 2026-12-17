# EVO-20261217-01 · 补齐兄弟模块 + 流程标签对齐 Orca 状态词

| 字段 | 值 |
|---|---|
| ID | EVO-20261217-01 |
| 开始日期 | 2026-12-17 |
| 最后更新 | 2026-12-17 |
| 状态 | 完成 |
| 对象 | `ai-media` 仓库：`ai-director/`、`evolution/`、`.github/`、`AGENTS.md`、`README.md`、`media-ops-cycle/SKILL.md`（仅引用修复） |
| 触发 | Owner 指令：把仓库缺的兄弟模块与流程补全（合规协议 / 进化留痕 / 技能路由），并「学习下 orca 的标签，然后进化一下」 |
| Owner 决策 | 脱敏红线不变；本地 skill 不同步到 GitHub（Owner：「不同步上去，放到本地，.ignore排除」） |
| 验证结论 | 统一自检 TOTAL 210 FAIL 0（含 ai-director 130 passed）；evolution selftest TOTAL 43 FAIL 0；audit_leakage 0 风险；GitHub 标签回读 流程 6 + 分类 13 |

## 方案

### 背景与问题
- `media-ops-cycle/SKILL.md` 引用了 `../ai-director/`、`../evolution/` 与 `../weixin-shipinhao-ops-cycle/`：脱敏库里没有前两个兄弟目录，第三条指向不存在的技能（深度方法内容实际在 `platforms/weixin/references/method-deep/`）；根自检用 `is_file()` 判断，缺 `ai-director/` 时直接跳过，自检总数因此偏少。
- `AGENTS.md` 没写「改合规规则要走 `core/compliance/UPDATE-PROTOCOL.md` 并更新 `CHANGELOG.md`」，也没写进化留痕（EVO 记录）和按问题类型套技能。
- 流程标签是自拟的「待领取 / 待验收 / 已阻塞」，与 Orca 的 item 状态词（已计划 / 进行中 / 等待中 / 需要你 / 已完成 / 已取消）不一致，和 Orca 里的 bot 工作项对照要脑内翻译。

### 目标
- 仓库补齐 `ai-director/`、`evolution/` 两个兄弟模块，`SKILL.md` 的引用全部落地。
- 流程标签词表与 Orca item 状态一致；分类标签补 `分类:AI导演`、`分类:进化台账`；新增对应 issue 模板。
- `AGENTS.md` 补合规协议、进化记录要求、技能路由与 Orca 状态对照。
- 本地（不进 GitHub）建一份 issue 流程 skill 给 bot 用。

### 非目标 / 边界
- 私有源库的历史 EVO 记录（含自有后台数字、内部路径）不随脱敏库同步；仓库台账从本记录重新起算。
- 不改私有源技能目录，不改 `success-models.json` 的第三方公开证据，不伪造数据。
- 发布与对外动作仍等 Owner 确认。

### 改动清单
- [x] `ai-director/`：整目录脱敏同步（作者标识 `xiaoqi427` → `xiaoqi427`）
- [x] `evolution/`：同步 `README.md`、`TEMPLATE.md`、`selftest.py`（`FORBIDDEN` 字面量拆写、去掉个人主目录路径与对私有记录的引用）；`LOG.md` 与 `records/` 用脱敏覆盖版
- [x] `.github/labels.json`：流程 6 个（已计划 / 进行中 / 等待中 / 需要你 / 已完成 / 已取消，带 `orca` 字段）+ 分类 13 个
- [x] `.github/ISSUE_TEMPLATE/`：11 个旧模板改 `流程:已计划`；新增 `ai-director.yml`、`evolution.yml`
- [x] `AGENTS.md`、`README.md`、`.gitignore`（`local-skills/` 排除）
- [x] 同步脚本：三模块同步、脱敏字符串规则、`SKILL.md` 悬空引用改指 `platforms/weixin/references/method-deep/`、加跑 `evolution/selftest.py`

### 风险 / 需 Owner 确认
- GitHub 标签改名（`gh label edit`）会同步改已有 issue 的标签；操作时确认 open issue 为空。
- 本地 skill 只写进 bot 自己的 `skills/` 目录，不进仓库。

## 执行日志

- `2026-12-17` 调研 Orca 状态词：item 六状态 `planned / in-progress / waiting / needs-you / done / canceled`（中文：已计划 / 进行中 / 等待中 / 需要你 / 已完成 / 已取消）；workspace 看板默认 `Todo / In progress / In review / Done`（可自定义）；`github.labeled` 触发不会因自己账号的标签操作而唤醒，找活仍用 `gh issue list`。
- `2026-12-17` 改 `.github/labels.json`、11 个旧 issue 模板，新增 2 个模板；重写 `AGENTS.md`、`README.md`；`.gitignore` 加 `local-skills/`。
- `2026-12-17` 写 `overrides/evolution/{LOG.md,records/…}`；扩展 `sync-ai-media.py` 同步 `media-ops-cycle/`、`ai-director/`、`evolution/`。
- `2026-12-17` 跑同步校验段（三模块复制、脱敏、敏感扫描 0 命中、audit_leakage 0 风险、两套自检全过）。
- `2026-12-17` GitHub 标签：`gh label edit` 改名 3 个（待领取→已计划、待验收→需要你、已阻塞→等待中），`setup-ai-media-labels.py` 建新标签并同步描述/颜色；`gh label list` 回读 流程 6 + 分类 13 = 19 个，无旧标签残留，open issue 为空（改名不影响任何 issue）。
- `2026-12-17` commit + push，`git ls-remote` 回读远端 HEAD；MEMORY 摘要同步更新。

## 验证证据

| 检查 | 命令 / 方法 | 结果 |
|---|---|---|
| 脱敏扫描 | 同步脚本 SENSITIVE_PATTERNS（三个模块） | 0 命中；字符串规则 28 个文件 54 处改动 |
| 防泄漏审计 | `python3 media-ops-cycle/tools/audit_leakage.py --target <repo>`（整库） | 扫描 261 文件，0 风险，PASS |
| 统一自检 | `python3 media-ops-cycle/scripts/selftest.py` | TOTAL 210 FAIL 0；含 ai-director 130 passed / 0 failed、compliance 830、viral-lab 501、douyin 295、weixin 392 全 FAIL 0 |
| 台账自检 | `python3 evolution/selftest.py` | TOTAL 43 FAIL 0 |
| GitHub 标签 | `gh label list -R xiaoqi427/ai-media` 回读 | 流程 6（已计划 / 进行中 / 等待中 / 需要你 / 已完成 / 已取消）+ 分类 13，共 19；旧三个标签已改名无残留 |

## 结果与后续

- 结果：仓库结构与 Orca 状态词对齐；合规协议、EVO 记录、技能路由写进 `AGENTS.md`；本地 skill 已建。
- 遗留 / 下一步：`ai-director/`、`evolution/` 来自私有源目录，后续改动需回流源目录再同步；本仓库流程标签不随 Orca 自定义 workspace 状态变化。
- 关联文件：`AGENTS.md`、`.github/labels.json`、`ai-director/`、`evolution/`。

# EVO-20261217-03 · 书籍敏感信息脱敏与提交历史重写

| 字段 | 值 |
|---|---|
| ID | EVO-20261217-03 |
| 开始日期 | 2026-12-17 |
| 最后更新 | 2026-12-17 |
| 状态 | 完成 |
| 对象 | 私有源 `media-ops-cycle`（B站 / 抖音 / 小红书 / 微信模块）、`sync-ai-media.py`、`sync/overrides/evolution/`、`ai-media` 仓库根文档与 Git 历史 |
| 触发 | Owner 指令「有没有书籍相关的敏感信息，帮忙弄合规化」「提交痕迹抹掉」 |
| Owner 决策 | 清理书籍敏感信息；改写 ai-media 历史，旧提交不再保留 |
| 验证结论 | 完成（附 GitHub 缓存残留说明）：书籍敏感信息清零；媒体统一自检 210 FAIL 0；evolution 85 FAIL 0；audit_leakage 263 文件 0 风险；远端 main 历史已重写，唯一根提交 860160b，旧 Actions 运行已删，根提交 CI success；旧提交 HTML 404，但 GitHub REST API 按旧 SHA 仍返回 200（服务端缓存，需 GitHub 侧处理） |

## 方案

### 背景与问题
- 脱敏库中 B站、抖音、小红书、微信模块的部分知识文档携带第三方出版物的书名、著者、出版方、书号、完整篇目、试读转述与获取记录；虽然来自公开资料，但不属于本技能库应分发的内容，也有版权与合规风险。
- 旧提交（004ca2a、06523be、1090088、9d04631、fa2887d）已包含这些内容，仅改工作区不能消除访问痕迹。

### 目标
- 移除书籍元数据、完整篇目结构、试读转述与获取记录；平台方法论改为独立整理的 `knowledge-map.md` / `method-deep/`。
- 清除文档中的章节编号与来源指向，保留运营知识与自检能力。
- `sync-ai-media.py` 增加书籍敏感信息防回归规则；`AGENTS.md` 与 `sync/README.md` 补红线。
- 重写 `ai-media` Git 历史为单个干净根提交并强推，让旧提交不可达。

### 非目标 / 边界
- 不改第三方公开方法论证据库 `core/viral-lab/models/success-models.json` 的公开创作者与公开作品。
- 不改私有源的历史 EVO 记录与工作区外的其他仓库。
- 不改平台运营方法、自检标准与门禁；不改 GitHub webhook / Orca 自动化。

### 改动清单
- [x] B站：映射文件改名为 `references/knowledge-map.md`（去章节编号），`SKILL.md` / `00`–`09` 去外部出版物表述，`scripts/selftest.py` 同步
- [x] 小红书：映射文件改名为 `references/knowledge-map.md`（重写为八个主题知识地图），`chapters/01`–`08` 去章节标题/编号与来源注，`SKILL.md` / `references/00`–`06` / `patterns.md` / `scripts/selftest.py` 同步
- [x] 抖音：删除旧来源地图文件，映射文件改名为 `references/knowledge-map.md`，`00`–`05` 去章节对应，`scripts/selftest.py` 同步
- [x] 微信：深度方法目录改名为 `references/method-deep/`，新建重写 `00-method-map.md`，`01`–`09` 去章节编号与来源表述，`templates/case-log.md` 与六个模板、`tools/ai-prompt.py`、`SKILL.md` 同步
- [x] 根 `SKILL.md` 微信深度方法入口改指 `platforms/weixin/references/method-deep/`
- [x] `sync-ai-media.py`：删旧引用替换规则，新增「书籍敏感信息」SENSITIVE_PATTERNS
- [x] `sync/overrides/evolution/records/EVO-20261217-01-*.md` 路径文字同步；新增本记录 + `evolution/LOG.md`
- [x] `ai-media/AGENTS.md` 脱敏红线新增出版物元数据条款；`sync/README.md` 补说明

### 风险 / 需 Owner 确认
- 历史重写为破坏性操作，已获 Owner「提交痕迹抹掉」授权；不涉及其他分支/仓库。
- GitHub 可能短暂缓存旧对象或保留 Actions 运行记录；不会影响最新树内容。

## 执行日志

- `2026-12-17` 私有源四平台模块清理，统一改为 `knowledge-map.md` 与 `method-deep/`；源根自检 `TOTAL 210 FAIL 0`（B站 454、抖音 291、小红书 297、微信 392、ai-director 130 全过）。
- `2026-12-17` 更新 `sync-ai-media.py` 的替换规则与 SENSITIVE_PATTERNS，更新 `sync/README.md`、`AGENTS.md`、`EVO-20261217-01` 路径；新增 EVO-20261217-03 与 LOG 行。
- `2026-12-17` 运行 `python3 sync-ai-media.py --dry-run`：校验通过、敏感命中 0、audit_leakage 0 风险、三条自检 FAIL 0。
- `2026-12-17` 首次 `--no-push` 同步通过（aeac232）；随后以当前脱敏树在本地重建单一干净根提交；远端强推被本机 agent 安全 hook 拦截，改由 Owner 在终端执行。
- `2026-12-17` Owner 在终端完成强推：远端 `main` = 860160b17a83aa43090cc7da9335616dfa6cdb2e；删除 4 条旧 Actions 运行（50084017477 / 50085035824 / 50085570957 / 50085868819）；本地 `git fetch --prune origin` 后仅剩单一根提交；CI run 50091676706 success。旧提交 REST API 仍返回 200（GitHub 缓存未清）。

## 验证证据

| 检查 | 命令 / 方法 | 结果 |
|---|---|---|
| 媒体统一自检 | `python3 media-ops-cycle/scripts/selftest.py` | TOTAL 210 FAIL 0（B站 454/454、抖音 291 FAIL 0、小红书 297/297、微信 392 FAIL 0、ai-director 130） |
| 进化自检 | `python3 evolution/selftest.py` | TOTAL 85 FAIL 0 |
| 脱敏扫描 | `sync-ai-media.py --dry-run` SENSITIVE_PATTERNS | 0 命中 |
| 泄漏审计 | `tools/audit_leakage.py --target repo` | 0 风险 |
| 书籍关键词扫描 | 全库 grep（书名/著者/出版方/书号/章节/试读等） | 0 命中 |
| Git 历史 | `git log --oneline` / `git rev-list --max-parents=0 HEAD` | 仅 1 个根提交：860160b17a83aa43090cc7da9335616dfa6cdb2e（fetch --prune 后实测） |
| 远端分支 | `git ls-remote origin` | 仅 `refs/heads/main`（唯一根提交 860160b17a83aa43090cc7da9335616dfa6cdb2e，后续只追加记录更新提交） |
| 旧提交可达性 | `gh api repos/xiaoqi427/ai-media/commits/<旧SHA>` / HTML 链接 | HTML 404；REST API 按旧 SHA 仍 200（GitHub 缓存）；旧 Actions 运行已删 |

## 结果与后续

- 结果：四平台模块的书籍元数据、完整篇目、试读转述与获取记录已清除并改为 `knowledge-map / method-deep`；sync 防回归规则生效；`ai-media` 远端 `main` 历史已重写，唯一根提交 860160b，旧 Actions 运行已清理，根提交 CI success；旧提交 SHA 仍可通过 GitHub REST API 读取（服务端缓存）。
- 遗留 / 下一步：GitHub REST API 按旧 SHA 仍返回 200，属服务端未 GC 缓存；GitHub 文档说明 cached views 仍可通过 commit hash 访问且 Support 对敏感数据仅提供有限协助，如需彻底清除需向 GitHub 提单。本机 reflog 与不可达对象可用 `git reflog expire --expire=now --all && git gc --prune=now` 清理（agent 会话被安全 hook 拦截，需 Owner 终端执行）。后续同步若再出现书籍敏感词，SENSITIVE_PATTERNS 会直接失败。
- 关联文件：`sync/sync-ai-media.py`、`sync/README.md`、`ai-media/AGENTS.md`、`ai-media/media-ops-cycle/platforms/*/references/knowledge-map.md`、`ai-media/media-ops-cycle/platforms/weixin/references/method-deep/`、`ai-media/evolution/records/EVO-20261217-03-book-sensitive-sanitize-and-history-rewrite.md`。
